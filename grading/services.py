from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.permissions import user_has_permission
from profiles.models import StudentProfile, InstructorProfile
from ranks.models import StudentRankHistory, Rank
from curriculum.models import RankCurriculum
from progression.services import check_grading_eligibility

from .models import (
    GradingExam,
    GradingExaminer,
    GradingComponent,
    GradingComponentAssignment,
    GradingComponentResult,
    PoomsaePerformance,
    GradingExamOutcome,
)


@transaction.atomic
def schedule_grading_exam(
    student,
    scheduled_for,
    scheduled_by,
    venue="",
    notes=""
):
    """
    Schedule an examination for the student's immediate next milestone.
    """

    # 1. Verify permission.
    if not user_has_permission(scheduled_by, "grading.schedule_exam"):
        raise PermissionDenied(
            "You do not have permission to schedule grading examinations."
        )

    # 2. Validate the student.
    if not student.is_active:
        raise ValidationError(
            "An inactive student cannot be scheduled for grading."
        )

    # 3. Ensure the examination date is in the future.
    if scheduled_for <= timezone.now():
        raise ValidationError(
            "The examination date must be in the future."
        )

    # 4. Check the student's current rank.
    current_rank_record = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank_record:
        raise ValidationError(
            "The student has no assigned current rank."
        )

    current_rank = current_rank_record.rank

    # 5. Identify the immediate next milestone.
    target_rank = Rank.objects.filter(
        level=current_rank.level + 1,
        is_active=True
    ).first()

    if not target_rank:
        raise ValidationError(
            "The next active rank milestone has not been configured."
        )

    # 6. Check examination eligibility.
    eligibility = check_grading_eligibility(student)

    if not eligibility["eligible"]:
        raise ValidationError({
            "eligibility": eligibility["blocking_reasons"]
        })

    # 7. Prevent duplicate active examinations.
    existing_exam = GradingExam.objects.filter(
        student=student,
        status__in=["scheduled", "in_progress"]
    ).exists()

    if existing_exam:
        raise ValidationError(
            "The student already has an active grading examination."
        )

    # 8. Create the examination.
    exam = GradingExam.objects.create(
        student=student,
        from_rank=current_rank,
        target_rank=target_rank,
        scheduled_for=scheduled_for,
        venue=venue,
        scheduled_by=scheduled_by,
        notes=notes
    )

    return exam


@transaction.atomic
def appoint_grading_examiner(
    exam,
    examiner,
    appointed_by,
    position="examiner",
    notes=""
):
    """
    Appoint an internal or external examiner to a grading panel.
    """

    # 1. Verify appointment permission.
    if not user_has_permission(
        appointed_by,
        "grading.appoint_examiner"
    ):
        raise PermissionDenied(
            "You do not have permission to appoint grading examiners."
        )

    # 2. Check the examination status.
    if exam.status not in ["scheduled", "in_progress"]:
        raise ValidationError(
            "Examiners can only be appointed to active examinations."
        )

    # 3. Ensure the examiner has an active account.
    if not examiner.is_active:
        raise ValidationError(
            "An inactive user cannot be appointed as an examiner."
        )

    is_active_instructor = InstructorProfile.objects.filter(
        user=examiner,
        is_active=True
    ).exists()

    student_profile = StudentProfile.objects.filter(
        user=examiner
    ).first()

    if student_profile and not is_active_instructor:

        if not student_profile.is_active:
            raise ValidationError(
                "An inactive student cannot serve as an examiner."
            )

        current_rank_record = StudentRankHistory.objects.filter(
            student=student_profile,
            is_current=True
        ).select_related("rank").first()

        if (
            not current_rank_record
            or current_rank_record.rank.level != 11
            or current_rank_record.rank.name != "1st Dan"
        ):
            raise ValidationError(
                "A student must hold the 1st Dan Black Belt to serve as an examiner."
            )

    # 4. Validate the appointment position.
    valid_positions = dict(GradingExaminer.POSITION_CHOICES)

    if position not in valid_positions:
        raise ValidationError(
            "Invalid examiner position."
        )

    # 5. Prevent duplicate appointments.
    if GradingExaminer.objects.filter(
        exam=exam,
        examiner=examiner
    ).exists():
        raise ValidationError(
            "This user has already been appointed to this examination."
        )

    # 6. Allow only one chairperson per examination.
    if (
        position == "chairperson"
        and GradingExaminer.objects.filter(
            exam=exam,
            position="chairperson"
        ).exists()
    ):
        raise ValidationError(
            "This examination already has a chairperson."
        )

    # 7. Create the appointment.
    appointment = GradingExaminer.objects.create(
        exam=exam,
        examiner=examiner,
        position=position,
        appointed_by=appointed_by,
        notes=notes
    )

    return appointment


@transaction.atomic
def assign_grading_component(
    exam,
    component,
    examiner,
    assigned_by,
    notes=""
):
    if exam.status not in ["scheduled", "in_progress"]:
        raise ValidationError(
            "Components can only be assigned to active examinations."
        )

    chairperson = GradingExaminer.objects.filter(
        exam=exam,
        examiner=assigned_by,
        position="chairperson"
    ).exists()

    if not chairperson:
        raise PermissionDenied(
            "Only the appointed chairperson can assign grading components."
        )

    if not component.is_active:
        raise ValidationError(
            "An inactive grading component cannot be assigned."
        )

    appointed_examiner = GradingExaminer.objects.filter(
        exam=exam,
        pk=examiner.pk
    ).exists()

    if not appointed_examiner:
        raise ValidationError(
            "The examiner must be appointed to this examination first."
        )

    if GradingComponentAssignment.objects.filter(
        exam=exam,
        component=component
    ).exists():
        raise ValidationError(
            "This grading component has already been assigned."
        )

    assignment = GradingComponentAssignment.objects.create(
        exam=exam,
        component=component,
        examiner=examiner,
        assigned_by=assigned_by,
        notes=notes
    )

    return assignment


@transaction.atomic
def record_grading_component_result(
    exam,
    component,
    examiner,
    result,
    feedback=""
):
    if exam.status != "in_progress":
        raise ValidationError(
            "Component results can only be recorded while the examination is in progress."
        )

    if not examiner.is_active:
        raise ValidationError(
            "An inactive user cannot submit grading assessments."
        )

    valid_results = dict(GradingComponentResult.RESULT_CHOICES)

    if result not in valid_results:
        raise ValidationError("Invalid grading result.")

    examiner_appointment = GradingExaminer.objects.filter(
        exam=exam,
        examiner=examiner
    ).first()

    if not examiner_appointment:
        raise PermissionDenied(
            "You are not appointed to this examination."
        )

    assignment = GradingComponentAssignment.objects.filter(
        exam=exam,
        component=component,
        examiner=examiner_appointment
    ).first()

    if not assignment:
        raise PermissionDenied(
            "This component has not been assigned to you."
        )

    if GradingComponentResult.objects.filter(
        exam=exam,
        component=component,
        examiner=examiner_appointment
    ).exists():
        raise ValidationError(
            "You have already submitted an assessment for this component."
        )

    assessment = GradingComponentResult.objects.create(
        exam=exam,
        component=component,
        examiner=examiner_appointment,
        result=result,
        feedback=feedback
    )

    return assessment


@transaction.atomic
def record_poomsae_performance(
    exam,
    requirement,
    examiner,
    result,
    feedback=""
):
    if exam.status != "in_progress":
        raise ValidationError(
            "Poomsae assessments can only be recorded while the examination is in progress."
        )

    if not examiner.is_active:
        raise ValidationError(
            "An inactive user cannot submit grading assessments."
        )

    valid_results = dict(PoomsaePerformance.RESULT_CHOICES)

    if result not in valid_results:
        raise ValidationError("Invalid Poomsae result.")

    examiner_appointment = GradingExaminer.objects.filter(
        exam=exam,
        examiner=examiner
    ).first()

    if not examiner_appointment:
        raise PermissionDenied(
            "You are not appointed to this examination."
        )

    poomsae_component = GradingComponent.objects.filter(
        name="Poomsae",
        is_active=True
    ).first()

    if not poomsae_component:
        raise ValidationError(
            "The Poomsae grading component has not been configured."
        )

    assignment = GradingComponentAssignment.objects.filter(
        exam=exam,
        component=poomsae_component,
        examiner=examiner_appointment
    ).exists()

    if not assignment:
        raise PermissionDenied(
            "Poomsae has not been assigned to you."
        )

    if not requirement.is_active:
        raise ValidationError(
            "This Poomsae curriculum requirement is inactive."
        )

    if requirement.category.lower() != "forms":
        raise ValidationError(
            "The selected curriculum requirement is not a Poomsae form."
        )

    if requirement.rank_id != exam.from_rank_id:
        raise ValidationError(
            "Only the Poomsae assigned to the student's current examination rank can be assessed."
        )

    current_rank_record = StudentRankHistory.objects.filter(
        student=exam.student,
        is_current=True
    ).first()

    if (
        not current_rank_record
        or current_rank_record.rank_id != exam.from_rank_id
    ):
        raise ValidationError(
            "The student's current rank no longer matches this examination."
        )

    if PoomsaePerformance.objects.filter(
        exam=exam
    ).exists():
        raise ValidationError(
            "The Poomsae assessment has already been submitted."
        )

    performance = PoomsaePerformance.objects.create(
        exam=exam,
        requirement=requirement,
        examiner=examiner_appointment,
        result=result,
        feedback=feedback
    )

    return performance


@transaction.atomic
def record_grading_exam_outcome(
    exam,
    chairperson,
    result,
    feedback=""
):
    # Lock the examination before processing the decision.
    exam = GradingExam.objects.select_for_update().get(
        pk=exam.pk
    )

    if exam.status != "in_progress":
        raise ValidationError(
            "The examination must be in progress before an outcome can be recorded."
        )

    # Only the appointed Chairperson can record the final outcome.
    is_chairperson = GradingExaminer.objects.filter(
        exam=exam,
        examiner=chairperson,
        position="chairperson"
    ).exists()

    if not is_chairperson:
        raise PermissionDenied(
            "Only the appointed Chairperson can record the final examination outcome."
        )

    if not chairperson.is_active:
        raise PermissionDenied(
            "An inactive user cannot record the final examination outcome."
        )

    # Validate the submitted outcome.
    valid_results = dict(GradingExamOutcome.RESULT_CHOICES)

    if result not in valid_results:
        raise ValidationError("Invalid examination outcome.")

    # Prevent duplicate outcomes.
    if GradingExamOutcome.objects.filter(exam=exam).exists():
        raise ValidationError(
            "A final outcome has already been recorded for this examination."
        )

    # Check every active mandatory grading component.
    mandatory_components = GradingComponent.objects.filter(
        is_active=True,
        is_mandatory=True
    )

    for component in mandatory_components:

        # Poomsae has its own assessment model.
        if component.name.lower() == "poomsae":

            poomsae_requirement_exists = RankCurriculum.objects.filter(
                rank=exam.from_rank,
                category__iexact="forms",
                requirement_type="core",
                is_mandatory=True,
                is_active=True
            ).exists()

            if not poomsae_requirement_exists:
                continue

            assignment_exists = GradingComponentAssignment.objects.filter(
                exam=exam,
                component=component
            ).exists()

            if not assignment_exists:
                raise ValidationError(
                    "The Poomsae component has not been assigned."
                )

            if not PoomsaePerformance.objects.filter(
                exam=exam
            ).exists():
                raise ValidationError(
                    "The Poomsae assessment has not been submitted."
                )

            continue

        assignment_exists = GradingComponentAssignment.objects.filter(
            exam=exam,
            component=component
        ).exists()

        if not assignment_exists:
            raise ValidationError(
                f"The mandatory component '{component.name}' has not been assigned."
            )

        result_exists = GradingComponentResult.objects.filter(
            exam=exam,
            component=component
        ).exists()

        if not result_exists:
            raise ValidationError(
                f"The assessment for '{component.name}' has not been submitted."
            )

    outcome = GradingExamOutcome.objects.create(
        exam=exam,
        result=result,
        decided_by=chairperson,
        feedback=feedback
    )

    exam.status = "completed"
    exam.completed_at = timezone.now()
    exam.save()

    return outcome
