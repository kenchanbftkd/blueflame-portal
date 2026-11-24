from django.contrib import admin
from django.contrib import admin

from .models import (
    PlacementAssessment,
    SkillObservation,
    StudentRevisionAssignment,
    StudentCurriculumProgress,
    ProgressionMilestone,
    StudentMilestoneRecord,
    StudentRevisionCarryover,
)

@admin.register(PlacementAssessment)
class PlacementAssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "entry_rank",
        "assessed_by",
        "status",
        "started_at",
        "completed_at",
    )

    list_filter = ("status", "entry_rank")

    search_fields = (
        "student__user__username",
        "entry_rank__name",
        "assessed_by__username",
    )

    ordering = ("-started_at",)

@admin.register(SkillObservation)
class SkillObservationAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "requirement",
        "result",
        "observed_by",
        "observed_at",
    )
    list_filter = ("result", "observed_at")
    search_fields = (
        "student__user__username",
        "requirement__name",
        "observed_by__username",
    )
    readonly_fields = ("observed_at",)


@admin.register(StudentRevisionAssignment)
class StudentRevisionAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "requirement",
        "status",
        "assigned_by",
        "assigned_at",
        "target_date",
    )
    list_filter = ("status", "assigned_at")
    search_fields = (
        "student__user__username",
        "requirement__name",
        "reason",
    )
    readonly_fields = ("assigned_at", "completed_at")


@admin.register(StudentCurriculumProgress)
class StudentCurriculumProgressAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "requirement",
        "status",
        "started_at",
        "last_updated_at",
    )
    list_filter = ("status", "requirement__rank")
    search_fields = (
        "student__user__username",
        "requirement__name",
    )
    readonly_fields = ("created_at", "last_updated_at")


@admin.register(ProgressionMilestone)
class ProgressionMilestoneAdmin(admin.ModelAdmin):
    list_display = (
        "rank",
        "name",
        "milestone_type",
        "display_order",
        "is_mandatory",
        "is_active",
    )
    list_filter = ("rank", "milestone_type", "is_active")
    search_fields = ("name", "rank__name")
    ordering = ("rank__level", "display_order")

@admin.register(StudentMilestoneRecord)
class StudentMilestoneRecordAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "milestone",
        "result",
        "assessed_by",
        "assessed_at",
    )
    list_filter = ("result", "milestone__rank")
    search_fields = (
        "student__user__username",
        "milestone__name",
        "assessed_by__username",
    )
    readonly_fields = ("assessed_at",)

@admin.register(StudentRevisionCarryover)
class StudentRevisionCarryoverAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "revision",
        "from_rank",
        "to_rank",
        "authorised_by",
        "carried_at",
    )

    list_filter = (
        "from_rank",
        "to_rank",
        "carried_at",
    )

    search_fields = (
        "student__user__username",
        "revision__requirement__name",
        "reason",
        "authorised_by__username",
    )

    readonly_fields = ("carried_at",)

    ordering = ("-carried_at",)