from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.permissions import user_has_permission
from accounts.models import UserRoleAssignment

from training.models import (
    StudentGroupMembership,
    InstructorGroupAssignment,
    AttendanceOfficerGroupAssignment,
)

from .models import (
    StudentAttendance,
    LessonCompletion,
    TrainingSession,
)

from ranks.models import StudentRankHistory
from progression.models import StudentRevisionAssignment
from curriculum.models import RankCurriculum

def is_lesson_unlocked(student, lesson):
    """
    Determine whether a student can access a curriculum lesson.

    The first lesson of the student's current rank is unlocked
    automatically. Every subsequent lesson requires completion
    of the preceding lesson.
    """

    current_rank_record = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank_record:
        return False

    current_rank = current_rank_record.rank

    # Students cannot access lessons belonging to another rank.
    if lesson.rank_id != current_rank.id:
        return False

    lessons = list(
        RankCurriculum.objects.filter(
            rank=current_rank,
            requirement_type="core",
            is_active=True
        ).order_by("display_order", "id")
    )

    lesson_ids = [item.id for item in lessons]

    if lesson.id not in lesson_ids:
        return False

    lesson_position = lesson_ids.index(lesson.id)

    # The first lesson is unlocked automatically.
    if lesson_position == 0:
        return True

    # Every subsequent lesson requires completion of the previous one.
    previous_lesson = lessons[lesson_position - 1]

    return LessonCompletion.objects.filter(
        student=student,
        lesson=previous_lesson
    ).exists()

def can_access_lesson(requester, student, lesson):
    """
    Determine whether a requester can access a student's lesson content.

    Superusers can preview any lesson without changing student progress.
    Students can access unlocked lessons from their current and lower ranks.
    Assigned revision lessons remain accessible regardless of rank.
    Advanced-rank lessons remain locked.
    """

    # The lesson must be active.
    if not lesson.is_active:
        return False

    # Superusers can preview lessons without changing student progress.
    if requester.is_superuser:
        return True

    # Students can only access their own learning materials.
    if not requester.is_authenticated:
        return False

    if requester.id != student.user_id:
        return False

    # Find the student's current rank.
    current_rank_record = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank_record:
        return False

    current_rank = current_rank_record.rank

    # Check whether this lesson has an outstanding revision assignment.
    has_revision = StudentRevisionAssignment.objects.filter(
        student=student,
        requirement=lesson,
        status__in=["assigned", "in_progress"]
    ).exists()

    if has_revision:
        return True

    # Advanced-rank lessons remain locked.
    if lesson.rank.level > current_rank.level:
        return False

    # Current-rank lessons follow sequential unlocking.
    if lesson.rank_id == current_rank.id:
        return is_lesson_unlocked(student, lesson)

    # Previously unlocked lower-rank lessons remain accessible.
    previous_lessons = RankCurriculum.objects.filter(
        rank=lesson.rank,
        requirement_type="core",
        is_active=True,
        display_order__lt=lesson.display_order
    )

    for previous_lesson in previous_lessons:
        if not LessonCompletion.objects.filter(
            student=student,
            lesson=previous_lesson
        ).exists():
            return False

    return True

def can_manage_group(user, group):
    """
    Check whether a user is authorised to manage attendance
    for a particular training group.
    """

    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    if not user_has_permission(user, "attendance.record_attendance"):
        return False

    global_roles = UserRoleAssignment.objects.filter(
        user=user,
        is_active=True,
        role__name__in=["Administrator", "Head Instructor"]
    ).exists()

    if global_roles:
        return True

    instructor_assignment = InstructorGroupAssignment.objects.filter(
        instructor__user=user,
        group=group,
        is_active=True
    ).exists()

    attendance_officer_assignment = AttendanceOfficerGroupAssignment.objects.filter(
        officer=user,
        group=group,
        is_active=True
    ).exists()

    return instructor_assignment or attendance_officer_assignment


@transaction.atomic
def record_student_attendance(
    student,
    session,
    status,
    recorded_by,
    notes=""
):
    """
    Record a student's attendance at a training session.
    """

    if not can_manage_group(recorded_by, session.group):
        raise PermissionDenied(
            "You are not authorised to record attendance for this group."
        )

    if session.status == "cancelled":
        raise ValidationError(
            "Attendance cannot be recorded for a cancelled session."
        )

    valid_statuses = [
        choice[0] for choice in StudentAttendance.ATTENDANCE_CHOICES
    ]

    if status not in valid_statuses:
        raise ValidationError("Invalid attendance status.")

    membership_exists = StudentGroupMembership.objects.filter(
        student=student,
        group=session.group,
        start_date__lte=session.training_date
    ).filter(
        end_date__isnull=True
    ).union(
        StudentGroupMembership.objects.filter(
            student=student,
            group=session.group,
            start_date__lte=session.training_date,
            end_date__gte=session.training_date
        )
    ).exists()

    if not membership_exists:
        raise ValidationError(
            "This student was not a member of this training group "
            "on the session date."
        )

    attendance_exists = StudentAttendance.objects.filter(
        student=student,
        session=session
    ).exists()

    if attendance_exists:
        raise ValidationError(
            "Attendance has already been recorded for this student and session."
        )

    attendance = StudentAttendance.objects.create(
        student=student,
        session=session,
        status=status,
        recorded_by=recorded_by,
        notes=notes
    )

    return attendance

@transaction.atomic
def process_session_lesson_completions(session):
    """
    Create lesson completion records for students who attended
    a completed training session.
    """

    if session.status != "completed":
        raise ValidationError(
            "The training session must be completed first."
        )

    if session.lesson.requirement_type != "core":
        raise ValidationError(
            "Only core curriculum lessons can be completed through attendance."
        )

    if not session.lesson.is_active:
        raise ValidationError(
            "This curriculum lesson is no longer active."
        )

    attendance_records = StudentAttendance.objects.filter(
        session=session,
        status="present"
    ).select_related("student")

    created_completions = []

    for attendance in attendance_records:

        student = attendance.student

        # Retrieve the student's current rank.
        current_rank_record = StudentRankHistory.objects.filter(
            student=student,
            is_current=True
        ).first()

        if not current_rank_record:
            continue

        # The lesson must belong to the student's current rank.
        if current_rank_record.rank_id != session.lesson.rank_id:
            continue

        # Check whether the lesson is unlocked.
        if not is_lesson_unlocked(student, session.lesson):
            continue

        # Create a completion only if one does not already exist.
        completion, created = LessonCompletion.objects.get_or_create(
            student=student,
            lesson=session.lesson,
            defaults={
                "qualifying_attendance": attendance
            }
        )

        if created:
            created_completions.append(completion)

    return created_completions

@transaction.atomic
def complete_training_session(session, completed_by):
    """
    Officially complete a training session and process
    eligible student lesson completions.
    """

    if not can_manage_group(completed_by, session.group):
        raise PermissionDenied(
            "You are not authorised to complete sessions for this group."
        )

    # Lock and refresh the session to prevent conflicting updates.
    session = TrainingSession.objects.select_for_update().get(
        pk=session.pk
    )

    if session.status == "cancelled":
        raise ValidationError(
            "A cancelled training session cannot be completed."
        )

    if session.status == "completed":
        raise ValidationError(
            "This training session has already been completed."
        )

    # Officially complete the session.
    session.status = "completed"
    session.completed_by = completed_by
    session.completed_at = timezone.now()

    session.save(
        update_fields=[
            "status",
            "completed_by",
            "completed_at"
        ]
    )

    # Automatically process eligible student lesson completions.
    completions = process_session_lesson_completions(session)

    return session, completions