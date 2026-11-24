from django.contrib import admin

from .models import (
    StudentProfile,
    InstructorProfile,
    GuardianStudentRelationship
)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "joined_at",
        "is_active"
    )

    list_filter = (
        "is_active",
        "joined_at"
    )

    search_fields = (
        "user__username",
        "user__email"
    )


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "specialisation",
        "date_joined",
        "is_active"
    )

    list_filter = (
        "is_active",
        "date_joined"
    )

    search_fields = (
        "user__username",
        "user__email",
        "specialisation"
    )


@admin.register(GuardianStudentRelationship)
class GuardianStudentRelationshipAdmin(admin.ModelAdmin):

    list_display = (
        "guardian",
        "student",
        "relationship_type",
        "is_primary_contact",
        "is_active"
    )

    list_filter = (
        "relationship_type",
        "is_primary_contact",
        "is_active"
    )

    search_fields = (
        "guardian__username",
        "student__user__username"
    )