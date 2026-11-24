from django.contrib import admin

from .models import (
    TrainingGroup,
    StudentGroupMembership,
    InstructorGroupAssignment,
    AttendanceOfficerGroupAssignment
)


@admin.register(TrainingGroup)
class TrainingGroupAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "code",
        "location",
        "max_students",
        "is_active"
    )

    list_filter = (
        "is_active",
        "location"
    )

    search_fields = (
        "name",
        "code"
    )


@admin.register(StudentGroupMembership)
class StudentGroupMembershipAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "group",
        "start_date",
        "end_date",
        "is_active"
    )

    list_filter = (
        "group",
        "is_active",
        "start_date"
    )

    search_fields = (
        "student__user__username",
        "group__name"
    )


@admin.register(InstructorGroupAssignment)
class InstructorGroupAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        "instructor",
        "group",
        "start_date",
        "end_date",
        "is_active"
    )

    list_filter = (
        "group",
        "is_active",
        "start_date"
    )

    search_fields = (
        "instructor__user__username",
        "group__name"
    )

@admin.register(AttendanceOfficerGroupAssignment)
class AttendanceOfficerGroupAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        "officer",
        "group",
        "start_date",
        "end_date",
        "is_active"
    )

    list_filter = (
        "group",
        "is_active",
        "start_date"
    )

    search_fields = (
        "officer__username",
        "group__name"
    )