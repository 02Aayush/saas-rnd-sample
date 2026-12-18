from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, get_object_or_404
from django.http import Http404

from django.contrib.auth import get_user_model
User = get_user_model()


@login_required
@permission_required("auth.view_user", raise_exception=True)
def profile_list_view(request):
    # Only staff/admins with the "view user" permission may list accounts.
    context = {
        "object_list": User.objects.filter(is_active=True)
    }
    return render(request, "profiles/list.html", context)


@login_required
def profile_detail_view(request, username=None, *args, **kwargs):
    user = request.user
    profile_user_obj = get_object_or_404(User, username=username)
    is_me = profile_user_obj == user
    # Users may only see their own profile unless they can view all users.
    # 404 (not 403) so the page does not reveal which usernames exist.
    if not is_me and not user.has_perm("auth.view_user"):
        raise Http404
    context = {
        "object": profile_user_obj,
        "instance": profile_user_obj,
        "owner": is_me,
    }
    return render(request, "profiles/detail.html", context)
