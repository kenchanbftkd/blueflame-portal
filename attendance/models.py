from django.db import models
from django.core.exceptions import ValidationError

from profiles.models import StudentProfile, InstructorProfile
from training.models import TrainingGroup
from curriculum.models import RankCurriculum


class TrainingSession(models.Model):

    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    group = models.ForeignKey(
        TrainingGroup,
        on_delete=models.PROTECT,
        related_name="training_sessions"
    )

    lesson = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="training_sessions"
    )

    instructor = models.ForeignKey(
        InstructorProfile,
        on_delete=models.PROTECT,
        related_name="training_sessions"
    )

    training_date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default="scheduled"
    )

    completed_by = models.ForeignKey(
    "accounts.User",
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name="completed_training_sessions"
    )

    completed_at = models.DateTimeField(
    null=True,
    blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    "Session end time must be after start time."
                )

        if self.lesson_id and self.lesson.requirement_type != "core":
            raise ValidationError(
                "Training sessions must cover core curriculum lessons."
            )

    def __str__(self):
        return f"{self.group.name} - {self.lesson.name} - {self.training_date}"


class StudentAttendance(models.Model):

    ATTENDANCE_CHOICES = [
        ("present", "Present"),
        ("absent", "Absent"),
        ("excused", "Excused"),
    ]

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="attendance_records"
    )

    session = models.ForeignKey(
        TrainingSession,
        on_delete=models.PROTECT,
        related_name="attendance_records"
    )

    status = models.CharField(
        max_length=10,
        choices=ATTENDANCE_CHOICES
    )

    recorded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="recorded_attendance"
    )

    recorded_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "session"],
                name="unique_student_session_attendance"
            )
        ]

    def __str__(self):
        return (
            f"{self.student.user.username} - "
            f"{self.session.lesson.name} - "
            f"{self.get_status_display()}"
        )


class LessonCompletion(models.Model):

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="lesson_completions"
    )

    lesson = models.ForeignKey(
        RankCurriculum,
        on_delete=models.PROTECT,
        related_name="student_completions"
    )

    qualifying_attendance = models.OneToOneField(
        StudentAttendance,
        on_delete=models.PROTECT,
        related_name="lesson_completion"
    )

    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "lesson"],
                name="unique_student_lesson_completion"
            )
        ]

    def clean(self):
        super().clean()

        if self.qualifying_attendance_id:

            attendance = self.qualifying_attendance

            if attendance.student_id != self.student_id:
                raise ValidationError(
                    "Attendance must belong to this student."
                )

            if attendance.session.lesson_id != self.lesson_id:
                raise ValidationError(
                    "Attendance must be for this lesson."
                )

            if attendance.status != "present":
                raise ValidationError(
                    "Only confirmed attendance can complete a lesson."
                )

            if attendance.session.status != "completed":
                raise ValidationError(
                    "The training session must be completed first."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.user.username} - {self.lesson.name}"


class AttendanceCorrection(models.Model):

    attendance = models.ForeignKey(
        StudentAttendance,
        on_delete=models.PROTECT,
        related_name="corrections"
    )

    previous_status = models.CharField(
        max_length=10,
        choices=StudentAttendance.ATTENDANCE_CHOICES
    )

    corrected_status = models.CharField(
        max_length=10,
        choices=StudentAttendance.ATTENDANCE_CHOICES
    )

    corrected_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="attendance_corrections"
    )

    reason = models.TextField()

    corrected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.attendance.student.user.username} - "
            f"{self.previous_status} to {self.corrected_status}"
        )