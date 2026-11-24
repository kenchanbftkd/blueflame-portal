from functools import wraps
from django.http import HttpResponseForbidden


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