from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

from profiles.models import StudentProfile
from ranks.models import Rank


class GradingExam(models.Model):

    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="grading_exams"
    )

    from_rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="grading_exams_from"
    )

    target_rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="grading_exams_to"
    )

    scheduled_for = models.DateTimeField()

    venue = models.CharField(max_length=200, blank=True)

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default="scheduled"
    )

    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="scheduled_grading_exams"
    )

    notes = models.TextField(blank=True)

    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()

        if self.from_rank_id and self.target_rank_id:
            if self.target_rank.level <= self.from_rank.level:
                raise ValidationError(
                    "The target rank must be higher than the current rank."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["-scheduled_for"]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.from_rank.name} to {self.target_rank.name}"
        )

class GradingExaminer(models.Model):

    POSITION_CHOICES = [
        ("chairperson", "Chairperson"),
        ("examiner", "Examiner"),
        ("assistant", "Assistant Examiner"),
    ]

    exam = models.ForeignKey(
        GradingExam,
        on_delete=models.PROTECT,
        related_name="examiners"
    )

    examiner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="grading_appointments"
    )

    position = models.CharField(
        max_length=20,
        choices=POSITION_CHOICES,
        default="examiner"
    )

    appointed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="appointed_grading_examiners"
    )

    appointed_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["exam", "examiner"],
                name="unique_examiner_per_grading_exam"
            )
        ]

    def __str__(self):
        return (
            f"{self.examiner.username} - "
            f"{self.exam.student.user.username} - "
            f"{self.get_position_display()}"
        )

class GradingComponent(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True
    )

    description = models.TextField(blank=True)

    display_order = models.PositiveIntegerField(default=0)

    is_mandatory = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

class GradingComponentResult(models.Model):

    RESULT_CHOICES = [
        ("passed", "Passed"),
        ("not_passed", "Not Passed"),
        ("deferred", "Deferred"),
    ]

    exam = models.ForeignKey(
        GradingExam,
        on_delete=models.PROTECT,
        related_name="component_results"
    )

    component = models.ForeignKey(
        GradingComponent,
        on_delete=models.PROTECT,
        related_name="exam_results"
    )

    examiner = models.ForeignKey(
        GradingExaminer,
        on_delete=models.PROTECT,
        related_name="component_assessments"
    )

    result = models.CharField(
        max_length=15,
        choices=RESULT_CHOICES
    )

    feedback = models.TextField(blank=True)

    assessed_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.exam_id and self.examiner_id:
            if self.examiner.exam_id != self.exam_id:
                raise ValidationError(
                    "The examiner must be appointed to this examination."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["exam", "component", "examiner"],
                name="unique_component_assessment_per_examiner"
            )
        ]

        ordering = ["component__display_order", "assessed_at"]

    def __str__(self):
        return (
            f"{self.exam.student.user.username} - "
            f"{self.component.name} - "
            f"{self.get_result_display()}"
        )

class PoomsaePerformance(models.Model):

    RESULT_CHOICES = [
        ("passed", "Passed"),
        ("not_passed", "Not Passed"),
        ("deferred", "Deferred"),
    ]

    exam = models.ForeignKey(
        GradingExam,
        on_delete=models.PROTECT,
        related_name="poomsae_performances"
    )

    requirement = models.ForeignKey(
        "curriculum.RankCurriculum",
        on_delete=models.PROTECT,
        related_name="poomsae_performances"
    )

    examiner = models.ForeignKey(
        GradingExaminer,
        on_delete=models.PROTECT,
        related_name="poomsae_assessments"
    )

    result = models.CharField(
        max_length=15,
        choices=RESULT_CHOICES
    )

    feedback = models.TextField(blank=True)

    assessed_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.exam_id and self.requirement_id:
            if self.requirement.rank_id != self.exam.from_rank_id:
                raise ValidationError(
                    "The Poomsae must belong to the student's current rank."
                )

        if self.exam_id and self.examiner_id:
            if self.examiner.exam_id != self.exam_id:
                raise ValidationError(
                    "The examiner must be appointed to this examination."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["exam", "examiner"],
                name="unique_poomsae_assessment_per_examiner"
            )
        ]

    def __str__(self):
        return (
            f"{self.exam.student.user.username} - "
            f"{self.requirement.name} - "
            f"{self.get_result_display()}"
        )

class GradingExamOutcome(models.Model):

    RESULT_CHOICES = [
        ("passed", "Passed"),
        ("not_passed", "Not Passed"),
        ("deferred", "Deferred"),
    ]

    exam = models.OneToOneField(
        GradingExam,
        on_delete=models.PROTECT,
        related_name="outcome"
    )

    result = models.CharField(
        max_length=15,
        choices=RESULT_CHOICES
    )

    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="grading_exam_decisions"
    )

    feedback = models.TextField(blank=True)

    decided_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.exam.student.user.username} - "
            f"{self.get_result_display()}"
        )

class GradingComponentAssignment(models.Model):
    exam = models.ForeignKey(
        GradingExam,
        on_delete=models.PROTECT,
        related_name="component_assignments"
    )

    component = models.ForeignKey(
        GradingComponent,
        on_delete=models.PROTECT,
        related_name="exam_assignments"
    )

    examiner = models.ForeignKey(
        GradingExaminer,
        on_delete=models.PROTECT,
        related_name="component_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="grading_component_assignments"
    )

    assigned_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["exam", "component"],
                name="unique_exam_component_assignment"
            )
        ]

    def clean(self):
        super().clean()

        if self.exam_id and self.examiner_id:
            if self.examiner.exam_id != self.exam_id:
                raise ValidationError(
                    "The examiner must be appointed to this examination."
                )

        if self.exam_id and self.assigned_by_id:
            chairperson_exists = GradingExaminer.objects.filter(
                exam=self.exam,
                examiner=self.assigned_by,
                position="chairperson"
            ).exists()

            if not chairperson_exists:
                raise ValidationError(
                    "Only the appointed chairperson can assign grading components."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.component.name} - "
            f"{self.examiner.examiner.username}"
        )