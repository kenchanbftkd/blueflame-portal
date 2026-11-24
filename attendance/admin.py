from django.contrib import admin
from .models import (
    TrainingSession,
    StudentAttendance,
    LessonCompletion,
    AttendanceCorrection,
)


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
    list_display = (
        "group",
        "lesson",
        "instructor",
        "training_date",
        "start_time",
        "end_time",
        "status",
    )
    list_filter = ("status", "training_date", "group")
    search_fields = (
        "group__name",
        "lesson__name",
        "instructor__user__username",
    )
    ordering = ("-training_date",)


@admin.register(StudentAttendance)
class StudentAttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "session",
        "status",
        "recorded_by",
        "recorded_at",
    )
    list_filter = ("status", "recorded_at")
    search_fields = (
        "student__user__username",
        "session__lesson__name",
        "recorded_by__username",
    )
    readonly_fields = ("recorded_at",)


@admin.register(LessonCompletion)
class LessonCompletionAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "lesson",
        "qualifying_attendance",
        "completed_at",
    )
    search_fields = (
        "student__user__username",
        "lesson__name",
    )
    readonly_fields = ("completed_at",)


@admin.register(AttendanceCorrection)
class AttendanceCorrectionAdmin(admin.ModelAdmin):
    list_display = (
        "attendance",
        "previous_status",
        "corrected_status",
        "corrected_by",
        "corrected_at",
    )
    list_filter = ("previous_status", "corrected_status")
    search_fields = (
        "attendance__student__user__username",
        "corrected_by__username",
    )
    readonly_fields = ("corrected_at",)