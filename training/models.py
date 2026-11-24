from django.db import models
from django.conf import settings
from django.db.models import Q

from profiles.models import StudentProfile, InstructorProfile


class TrainingGroup(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True
    )

    code = models.CharField(
        max_length=20,
        unique=True
    )

    description = models.TextField(
        blank=True
    )

    location = models.CharField(
        max_length=150,
        blank=True
    )

    max_students = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.name} ({self.code})"


class StudentGroupMembership(models.Model):

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="group_memberships"
    )

    group = models.ForeignKey(
        TrainingGroup,
        on_delete=models.PROTECT,
        related_name="student_memberships"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_group_assignments"
    )

    start_date = models.DateField(
        auto_now_add=True
    )

    end_date = models.DateField(
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    notes = models.TextField(
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student"],
                condition=Q(is_active=True),
                name="one_active_group_per_student"
            )
        ]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.group.name}"
        )


class InstructorGroupAssignment(models.Model):

    instructor = models.ForeignKey(
        InstructorProfile,
        on_delete=models.PROTECT,
        related_name="group_assignments"
    )

    group = models.ForeignKey(
        TrainingGroup,
        on_delete=models.PROTECT,
        related_name="instructor_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="instructor_group_assignments"
    )

    start_date = models.DateField(
        auto_now_add=True
    )

    end_date = models.DateField(
        null=True,
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["instructor", "group"],
                condition=Q(is_active=True),
                name="unique_active_instructor_group"
            )
        ]

    def __str__(self):
        return (
            f"{self.instructor.user.username} - "
            f"{self.group.name}"
        )

class AttendanceOfficerGroupAssignment(models.Model):

    officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="attendance_group_assignments"
    )

    group = models.ForeignKey(
        TrainingGroup,
        on_delete=models.PROTECT,
        related_name="attendance_officer_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_attendance_groups"
    )

    start_date = models.DateField(auto_now_add=True)

    end_date = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["officer", "group"],
                condition=Q(is_active=True),
                name="unique_active_attendance_officer_group"
            )
        ]

    def __str__(self):
        return f"{self.officer.username} - {self.group.name}"