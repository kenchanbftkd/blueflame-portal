from django.contrib import admin
from .models import Skill, RankCurriculum


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):

    list_display = (
        "english_name",
        "korean_name",
        "category",
        "is_active",
    )

    list_filter = (
        "category",
        "is_active",
    )

    search_fields = (
        "english_name",
        "korean_name",
        "hangul",
    )


@admin.register(RankCurriculum)
class RankCurriculumAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "rank",
        "skill",
        "requirement_type",
        "is_milestone",
        "category",
        "assessment_type",
        "is_mandatory",
        "is_active",
    )

    list_filter = (
        "rank",
        "requirement_type",
        "is_milestone",
        "category",
        "assessment_type",
        "is_mandatory",
        "is_active",
    )

    search_fields = (
        "name",
        "description",
        "rank__name",
        "skill__english_name",
    )

    ordering = (
        "rank__level",
        "display_order",
    )