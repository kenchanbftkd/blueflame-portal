from django.contrib import admin
from .models import (
    GradingExam,
    GradingExaminer,
    GradingComponent,
    GradingComponentResult,
    PoomsaePerformance,
    GradingExamOutcome,
    GradingComponentAssignment,
)

@admin.register(GradingExam)
class GradingExamAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "from_rank",
        "target_rank",
        "scheduled_for",
        "status",
        "scheduled_by",
    )

    list_filter = (
        "status",
        "scheduled_for",
        "from_rank",
        "target_rank",
    )

    search_fields = (
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
        "venue",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "completed_at",
    )

    ordering = ("-scheduled_for",)

@admin.register(GradingExaminer)
class GradingExaminerAdmin(admin.ModelAdmin):

    list_display = (
        "exam",
        "examiner",
        "position",
        "appointed_by",
        "appointed_at",
    )

    list_filter = (
        "position",
        "appointed_at",
    )

    search_fields = (
        "exam__student__user__username",
        "examiner__username",
        "appointed_by__username",
    )

    readonly_fields = (
        "appointed_at",
    )

@admin.register(GradingComponent)
class GradingComponentAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "display_order",
        "is_mandatory",
        "is_active",
    )

    list_filter = (
        "is_mandatory",
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("display_order", "name")

@admin.register(GradingComponentResult)
class GradingComponentResultAdmin(admin.ModelAdmin):

    list_display = (
        "exam",
        "component",
        "examiner",
        "result",
        "assessed_at",
    )

    list_filter = (
        "result",
        "component",
        "assessed_at",
    )

    search_fields = (
        "exam__student__user__username",
        "component__name",
        "examiner__examiner__username",
        "feedback",
    )

    readonly_fields = (
        "assessed_at",
    )

@admin.register(PoomsaePerformance)
class PoomsaePerformanceAdmin(admin.ModelAdmin):

    list_display = (
        "exam",
        "requirement",
        "examiner",
        "result",
        "assessed_at",
    )

    list_filter = (
        "result",
        "assessed_at",
    )

    search_fields = (
        "exam__student__user__username",
        "requirement__name",
        "examiner__examiner__username",
        "feedback",
    )

    readonly_fields = (
        "assessed_at",
    )

@admin.register(GradingExamOutcome)
class GradingExamOutcomeAdmin(admin.ModelAdmin):

    list_display = (
        "exam",
        "result",
        "decided_by",
        "decided_at",
    )

    list_filter = (
        "result",
        "decided_at",
    )

    search_fields = (
        "exam__student__user__username",
        "decided_by__username",
        "feedback",
    )

    readonly_fields = (
        "decided_at",
    )

admin.site.register(GradingComponentAssignment)