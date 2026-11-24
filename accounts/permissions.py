from functools import wraps

from django.http import HttpResponseForbidden

from accounts.models import UserRoleAssignment


def user_has_permission(user, permission_codename):

    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return UserRoleAssignment.objects.filter(
        user=user,
        is_active=True,
        role__role_permissions__permission__codename=permission_codename
    ).exists()


def permission_required(permission_codename):

    def decorator(view_function):

        @wraps(view_function)
        def wrapper(request, *args, **kwargs):

            if not user_has_permission(
                request.user,
                permission_codename
            ):
                return HttpResponseForbidden(
                    "You do not have permission to access this page."
                )

            return view_function(request, *args, **kwargs)

        return wrapper

    return decorator