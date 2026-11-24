from django.contrib import admin

from .models import Rank, StudentRankHistory


@admin.register(Rank)
class RankAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "level",
        "belt_colour",
        "stage_type",
        "requires_formal_grading",
        "is_active"
    )

    list_filter = (
        "stage_type",
        "requires_formal_grading",
        "is_active"
    )

    search_fields = (
        "name",
        "belt_colour"
    )

    ordering = ("level",)


@admin.register(StudentRankHistory)
class StudentRankHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "rank",
        "date_awarded",
        "awarded_by",
        "is_current"
    )

    list_filter = (
        "rank",
        "is_current",
        "date_awarded"
    )

    search_fields = (
        "student__user__username",
        "rank__name"
    )

    ordering = ("-date_awarded",)