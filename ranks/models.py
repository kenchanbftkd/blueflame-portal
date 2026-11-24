from django.db import models
from django.conf import settings
from django.db.models import Q

from profiles.models import StudentProfile


class Rank(models.Model):

    STAGE_TYPES = [
        ("belt", "Full Belt"),
        ("stripe", "Stripe Stage"),
    ]

    name = models.CharField(
        max_length=100,
        unique=True
    )

    level = models.PositiveIntegerField(
        unique=True
    )

    belt_colour = models.CharField(
        max_length=50
    )

    stage_type = models.CharField(
        max_length=10,
        choices=STAGE_TYPES,
        default="belt"
    )

    requires_formal_grading = models.BooleanField(
        default=False
    )

    description = models.TextField(
        blank=True
    )

    requirements = models.TextField(
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.name} - Level {self.level}"


class StudentRankHistory(models.Model):

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="rank_history"
    )

    rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="student_records"
    )

    awarded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_student_ranks"
    )

    date_awarded = models.DateField()

    is_current = models.BooleanField(
        default=True
    )

    notes = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student"],
                condition=Q(is_current=True),
                name="one_current_rank_per_student"
            )
        ]

        ordering = ["-date_awarded"]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.rank.name}"
        )