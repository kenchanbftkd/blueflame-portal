from django.core.exceptions import ValidationError
from django.utils import timezone
from ranks.models import Rank
from django.db import models
from django.conf import settings

from profiles.models import StudentProfile
from curriculum.models import RankCurriculum

class PlacementAssessment(models.Model):

    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="placement_assessments"
    )

    entry_rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="placement_assessments"
    )

    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="conducted_placement_assessments"
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default="in_progress"
    )

    started_at = models.DateTimeField(auto_now_add=True)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return (
            f"Placement Assessment - "
            f"{self.student.user.username} - "
            f"{self.entry_rank.name}"
        )

class SkillObservation(models.Model):

    RESULTS = [
        ("competent", "Competent"),
        ("not_yet_competent", "Not Yet Competent"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="skill_observations"
    )
    placement_assessment = models.ForeignKey(
        PlacementAssessment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="observations"
    )

    requirement = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="student_observations"
    )
    requirement = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="student_observations"
    )

    observed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="conducted_skill_observations"
    )

    result = models.CharField(
        max_length=25,
        choices=RESULTS
    )

    strengths = models.TextField(blank=True)

    weaknesses = models.TextField(blank=True)

    feedback = models.TextField(blank=True)

    observed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.requirement.name} - "
            f"{self.get_result_display()}"
        )

    class Meta:
        ordering = ["-observed_at"]

class StudentRevisionAssignment(models.Model):

    STATUS_CHOICES = [
        ("assigned", "Assigned"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="revision_assignments"
    )

    requirement = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="student_revision_assignments"
    )

    source_observation = models.ForeignKey(
        SkillObservation,
        on_delete=models.PROTECT,
        related_name="revision_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_revision_assignments"
    )

    reason = models.TextField(
        help_text="Explain why the student needs additional practice."
    )

    practice_guidance = models.TextField(
        blank=True,
        help_text="Instructions or exercises recommended by the instructor."
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default="assigned"
    )

    assigned_at = models.DateTimeField(
        auto_now_add=True
    )

    target_date = models.DateField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    resolution_observation = models.ForeignKey(
        SkillObservation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="resolved_revision_assignments"
    )

    def clean(self):

        super().clean()

        if not self.source_observation_id:
            return

        source = self.source_observation

        if source.student_id != self.student_id:
            raise ValidationError(
                "The source observation must belong to this student."
            )

        if source.requirement_id != self.requirement_id:
            raise ValidationError(
                "The source observation must concern this requirement."
            )

        if source.result != "not_yet_competent":
            raise ValidationError(
                "Revision can only be assigned after an unsuccessful observation."
            )

        if self.resolution_observation_id:

            resolution = self.resolution_observation

            if resolution.student_id != self.student_id:
                raise ValidationError(
                    "The resolution observation must belong to this student."
                )

            if resolution.requirement_id != self.requirement_id:
                raise ValidationError(
                    "The resolution observation must concern this requirement."
                )

            if resolution.result != "competent":
                raise ValidationError(
                    "A revision assignment can only be resolved by a competent observation."
                )

            if resolution.observed_at <= source.observed_at:
                raise ValidationError(
                    "The resolution observation must occur after the original observation."
                )

            if self.assigned_at and resolution.observed_at <= self.assigned_at:
                raise ValidationError(
                    "The resolution observation must occur after the revision was assigned."
                )

        if self.status == "completed" and not self.resolution_observation_id:
            raise ValidationError(
                "A competent instructor observation is required before completing revision."
            )

        if self.status != "completed" and self.resolution_observation_id:
            raise ValidationError(
                "A resolution observation can only be attached to a completed assignment."
            )

    def save(self, *args, **kwargs):

        if self.status == "completed" and not self.completed_at:
            self.completed_at = timezone.now()

        self.full_clean()

        super().save(*args, **kwargs)

    class Meta:
        ordering = ["-assigned_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["student", "requirement"],
                condition=models.Q(
                    status__in=["assigned", "in_progress"]
                ),
                name="one_open_revision_per_requirement"
            )
        ]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.requirement.name} - "
            f"{self.get_status_display()}"
        )

class StudentCurriculumProgress(models.Model):

    STATUS_CHOICES = [
        ("not_started", "Not Started"),
        ("in_progress", "In Progress"),
        ("awaiting_observation", "Awaiting Observation"),
        ("revision_required", "Revision Required"),
        ("competent", "Competent"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="curriculum_progress"
    )

    requirement = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="student_progress"
    )

    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default="not_started"
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    competent_observation = models.ForeignKey(
        SkillObservation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="competency_progress_records"
    )
    def clean(self):

        super().clean()

        if self.competent_observation_id:

            observation = self.competent_observation

            if observation.student_id != self.student_id:
                raise ValidationError(
                    "The observation must belong to this student."
                )

            if observation.requirement_id != self.requirement_id:
                raise ValidationError(
                    "The observation must concern this curriculum requirement."
                )

            if observation.result != "competent":
                raise ValidationError(
                    "Only a competent observation can confirm mastery."
                )

        if self.status == "competent" and not self.competent_observation_id:
            raise ValidationError(
                "Instructor confirmation is required before marking a requirement competent."
            )

        if self.status != "competent" and self.competent_observation_id:
            raise ValidationError(
                "A competency observation can only be attached to a competent progress record."
            )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)

    created_at = models.DateTimeField(auto_now_add=True)

    last_updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["requirement__display_order"]

        constraints = [
            models.UniqueConstraint(
                fields=["student", "requirement"],
                name="unique_student_curriculum_progress"
            )
        ]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.requirement.name} - "
            f"{self.get_status_display()}"
        )

class ProgressionMilestone(models.Model):

    MILESTONE_TYPES = [
        ("foundational", "Foundational Observation"),
        ("poomsae", "Poomsae Milestone"),
        ("formal_grading", "Formal Grading"),
    ]

    rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="progression_milestones"
    )

    name = models.CharField(
        max_length=200
    )

    milestone_type = models.CharField(
        max_length=20,
        choices=MILESTONE_TYPES
    )

    description = models.TextField(blank=True)

    display_order = models.PositiveIntegerField(default=1)

    is_mandatory = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["rank__level", "display_order"]

        constraints = [
            models.UniqueConstraint(
                fields=["rank", "name"],
                name="unique_milestone_per_rank"
            )
        ]

    def __str__(self):
        return f"{self.rank.name} - {self.name}"

class StudentMilestoneRecord(models.Model):

    RESULTS = [
        ("passed", "Passed"),
        ("not_passed", "Not Passed"),
        ("deferred", "Deferred"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="milestone_records"
    )

    milestone = models.ForeignKey(
        ProgressionMilestone,
        on_delete=models.PROTECT,
        related_name="student_records"
    )

    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="assessed_milestones"
    )

    result = models.CharField(
        max_length=15,
        choices=RESULTS
    )

    feedback = models.TextField(blank=True)

    assessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assessed_at"]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.milestone.name} - "
            f"{self.get_result_display()}"
        )

class StudentRevisionCarryover(models.Model):

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="revision_carryovers"
    )

    revision = models.ForeignKey(
        "progression.StudentRevisionAssignment",
        on_delete=models.PROTECT,
        related_name="carryovers"
    )

    from_rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="revision_carryovers_from"
    )

    to_rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="revision_carryovers_to"
    )

    authorised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="authorised_revision_carryovers"
    )

    reason = models.TextField(
        help_text="Explain why progression was authorised despite the outstanding revision."
    )

    carried_at = models.DateTimeField(
        auto_now_add=True
    )

    def clean(self):

        super().clean()

        if self.revision_id:

            if self.revision.student_id != self.student_id:
                raise ValidationError(
                    "The revision must belong to this student."
                )

            if self.revision.status not in ["assigned", "in_progress"]:
                raise ValidationError(
                    "Only outstanding revisions can be carried over."
                )

        if self.from_rank_id and self.to_rank_id:

            if self.to_rank.level <= self.from_rank.level:
                raise ValidationError(
                    "A revision can only be carried into a higher rank."
                )

        if self.reason and not self.reason.strip():
            raise ValidationError(
                "An explanation is required for the progression bypass."
            )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=["revision", "to_rank"],
                name="unique_revision_carryover_per_rank"
            )
        ]

        ordering = ["-carried_at"]

    def __str__(self):

        return (
            f"{self.student.user.username} - "
            f"{self.revision.requirement.name} - "
            f"{self.to_rank.name}"
        )