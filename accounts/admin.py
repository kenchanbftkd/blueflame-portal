from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User,
    Role,
    Permission,
    RolePermission,
    UserRoleAssignment
)


admin.site.register(User, UserAdmin)
admin.site.register(Role)
admin.site.register(Permission)
admin.site.register(RolePermission)
admin.site.register(UserRoleAssignment)