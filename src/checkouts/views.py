import logging

from django.contrib import messages

import helpers.billing
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required

from django.contrib.auth import get_user_model
from django.conf import settings
from django.http import HttpResponseBadRequest

from subscriptions.models import SubscriptionPrice, Subscription, UserSubscription

User = get_user_model()
logger = logging.getLogger(__name__)

BASE_URL = settings.BASE_URL
# Create your views here.
def product_price_redirect_view(request, price_id=None, *args, **kwargs):
    request.session['checkout_subscription_price_id'] = price_id
    return redirect("stripe-checkout-start")

@login_required
def checkout_redirect_view(request):
    checkout_subscription_price_id = request.session.get('checkout_subscription_price_id')
    try:
        obj = SubscriptionPrice.objects.get(id=checkout_subscription_price_id)
    except:
        obj = None
    if checkout_subscription_price_id is None or obj is None:
        return redirect("pricing")
    customer_stripe_id = request.user.customer.stripe_id
    success_url_path = reverse("stripe-checkout-end") 
    pricing_url_path = reverse("pricing") 
    success_url = f"{BASE_URL}{success_url_path}"
    cancel_url = f"{BASE_URL}{pricing_url_path}"
    price_stripe_id = obj.stripe_id
    url = helpers.billing.start_checkout_session(
        customer_stripe_id,
        success_url=success_url,
        cancel_url=cancel_url,
        price_stripe_id=price_stripe_id,
        raw=False,
    )
    return redirect(url)

@login_required
def checkout_finalize_view(request):
    session_id = request.GET.get('session_id')
    if not session_id:
        return HttpResponseBadRequest("Missing checkout session.")
    try:
        checkout_data = helpers.billing.get_checkout_customer_plan(session_id)
    except helpers.billing.StripeError:
        logger.exception("Could not load Stripe checkout session %s", session_id)
        return HttpResponseBadRequest("Invalid checkout session.")
    checkout_status = checkout_data.pop('checkout_status')
    plan_id = checkout_data.pop('plan_id')
    customer_id = checkout_data.pop('customer_id')
    sub_stripe_id = checkout_data.pop('sub_stripe_id')
    subscription_data = {**checkout_data}

    # The checkout must be paid and belong to the logged-in user's Stripe customer.
    customer_obj = getattr(request.user, "customer", None)
    if (checkout_status != "complete" or customer_obj is None
            or not customer_obj.stripe_id or customer_obj.stripe_id != customer_id):
        logger.warning("Checkout %s rejected for user %s", session_id, request.user.pk)
        return HttpResponseBadRequest("Error with your account. Please contact support.")
    user_obj = request.user

    try:
        sub_obj = Subscription.objects.get(subscriptionprice__stripe_id=plan_id)
    except (Subscription.DoesNotExist, Subscription.MultipleObjectsReturned):
        sub_obj = None

    _user_sub_exists = False
    updated_sub_options = {
        "subscription": sub_obj,
        "stripe_id": sub_stripe_id,
        "user_cancel": False,
        **subscription_data
    }
    try:
        _user_sub_obj = UserSubscription.objects.get(user=user_obj)
        _user_sub_exists = True
    except UserSubscription.DoesNotExist:
        _user_sub_obj = UserSubscription.objects.create(
            user=user_obj,
            **updated_sub_options
        )
    if None in [sub_obj, user_obj, _user_sub_obj]:
        return HttpResponseBadRequest("Error with your account. Please contact support.")

    if _user_sub_exists:
        # cancel old sub
        old_stripe_id = _user_sub_obj.stripe_id
        same_stripe_id = sub_stripe_id == old_stripe_id 
        if old_stripe_id is not None and not same_stripe_id:
            try:
                helpers.billing.cancel_subscription(old_stripe_id, reason="Auto ended, new membership", feedback="other")
            except helpers.billing.StripeError:
                logger.exception("Could not cancel old subscription %s", old_stripe_id)
        # assign new sub
        for k, v in updated_sub_options.items():
            setattr(_user_sub_obj, k, v)
        _user_sub_obj.save()
        messages.success(request, "Success! Thank you for joining us.")
        return redirect(_user_sub_obj.get_absolute_url())
        
    context = {}
    return render(request, "checkouts/success.html", context)