from progression.models import (
    PlacementAssessment,
    StudentCurriculumProgress,
    SkillObservation,
    StudentRevisionAssignment,
)
from ranks.models import StudentRankHistory
from curriculum.models import RankCurriculum
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from accounts.permissions import user_has_permission
from accounts.models import UserRoleAssignment
from training.models import InstructorGroupAssignment


def initialize_student_curriculum_progress(student):

    current_rank = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank:
        raise ValueError(
            "This student does not have a current rank."
        )

    requirements = RankCurriculum.objects.filter(
        rank=current_rank.rank,
        requirement_type="core",
        is_active=True
    )

    created_count = 0

    for requirement in requirements:

        progress, created = StudentCurriculumProgress.objects.get_or_create(
            student=student,
            requirement=requirement
        )

        if created:
            created_count += 1

    return created_count

@transaction.atomic
def start_placement_assessment(
    student,
    entry_rank,
    assessed_by,
    notes=""
):

    # 1. Confirm the student's current assigned rank.
    current_rank = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank:
        raise ValueError(
            "This student does not have an assigned rank."
        )

    # 2. Confirm the selected entry rank matches the assigned rank.
    if current_rank.rank_id != entry_rank.id:
        raise ValueError(
            "The entry rank must match the student's current rank."
        )

    # 3. Create the placement assessment.
    assessment = PlacementAssessment.objects.create(
        student=student,
        entry_rank=entry_rank,
        assessed_by=assessed_by,
        notes=notes
    )

    return assessment

def get_placement_assessment_requirements(assessment):

    # Retrieve all active ranks below the student's entry rank.
    lower_ranks = RankCurriculum.objects.filter(
        rank__level__lt=assessment.entry_rank.level,
        rank__is_active=True,
        requirement_type="core",
        is_active=True
    ).select_related("rank", "skill").order_by(
        "rank__level",
        "display_order",
        "id"
    )

    return lower_ranks

@transaction.atomic
def complete_placement_assessment(assessment):

    # 1. Confirm the assessment is still in progress.
    if assessment.status != "in_progress":
        raise ValueError(
            "This placement assessment has already been completed."
        )

    # 2. Retrieve all required lower-rank curriculum items.
    requirements = get_placement_assessment_requirements(assessment)

    if not requirements.exists():
        raise ValueError(
            "There are no lower-rank curriculum requirements to assess."
        )

    # 3. Retrieve curriculum items already assessed.
    assessed_requirement_ids = set(
        SkillObservation.objects.filter(
            student=assessment.student,
            placement_assessment=assessment
        ).values_list("requirement_id", flat=True).distinct()
    )

    # 4. Identify any outstanding assessments.
    missing_requirements = [
        requirement.name
        for requirement in requirements
        if requirement.id not in assessed_requirement_ids
    ]

    if missing_requirements:
        raise ValueError(
            "The placement assessment cannot be completed. "
            "These requirements are still outstanding: "
            + ", ".join(missing_requirements)
        )

    # 5. Complete the placement assessment.
    assessment.status = "completed"
    assessment.completed_at = timezone.now()
    assessment.save(update_fields=["status", "completed_at"])

    return assessment

def can_assess_student(user, student):

    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    if not user_has_permission(user, "assessments.assess_student"):
        return False

    global_roles = UserRoleAssignment.objects.filter(
        user=user,
        is_active=True,
        role__name__in=["Administrator", "Head Instructor"]
    ).exists()

    if global_roles:
        return True

    return InstructorGroupAssignment.objects.filter(
        instructor__user=user,
        group__student_memberships__student=student,
        group__student_memberships__is_active=True,
        is_active=True
    ).exists()

@transaction.atomic
def record_skill_observation(
    student,
    requirement,
    observed_by,
    result,
    strengths="",
    weaknesses="",
    feedback="",
    placement_assessment=None
):
    # Check instructor authorisation.
    if not can_assess_student(observed_by, student):
        raise PermissionDenied(
            "You are not authorised to assess this student."
        )

        # 0. Validate the placement assessment, if provided.
    if placement_assessment:

        if placement_assessment.student_id != student.id:
            raise ValueError(
                "This placement assessment belongs to another student."
            )

        if placement_assessment.status != "in_progress":
            raise ValueError(
                "This placement assessment is not currently active."
            )

        eligible_requirement = get_placement_assessment_requirements(
            placement_assessment
        ).filter(
            id=requirement.id
        ).exists()

        if not eligible_requirement:
            raise ValueError(
                "This requirement is not part of the eligible "
                "lower-rank core curriculum for this placement assessment."
            )

    else:
        current_rank_record = StudentRankHistory.objects.filter(
            student=student,
            is_current=True
        ).select_related("rank").first()

        if not current_rank_record:
            raise ValueError(
                "This student does not have an assigned current rank."
            )

        is_current_rank_requirement = (
            requirement.rank_id == current_rank_record.rank_id
            and requirement.requirement_type == "core"
            and requirement.is_active
        )

        has_open_revision = StudentRevisionAssignment.objects.filter(
            student=student,
            requirement=requirement,
            status__in=["assigned", "in_progress"]
        ).exists()

        if not is_current_rank_requirement and not has_open_revision:
            raise ValueError(
                "Only current-rank core requirements and "
                "previously assigned revision requirements "
                "can be assessed during ordinary training."
            )

    # 1. Record the instructor's observation.
    observation = SkillObservation.objects.create(
        student=student,
        placement_assessment=placement_assessment,
        requirement=requirement,
        observed_by=observed_by,
        result=result,
        strengths=strengths,
        weaknesses=weaknesses,
        feedback=feedback
    )

    # 2. Find or initialize the student's progress record.
    progress, created = StudentCurriculumProgress.objects.get_or_create(
        student=student,
        requirement=requirement
    )

    revision = None

    # 3. Handle a successful observation.
    if result == "competent":

        revision = StudentRevisionAssignment.objects.filter(
            student=student,
            requirement=requirement,
            status__in=["assigned", "in_progress"]
        ).first()

        if revision:
            revision.status = "completed"
            revision.resolution_observation = observation
            revision.save()

        progress.status = "competent"
        progress.competent_observation = observation
        progress.save()

    # 4. Handle an unsuccessful observation.
    elif result == "not_yet_competent":

        progress.status = "revision_required"
        progress.competent_observation = None
        progress.save()

        revision = StudentRevisionAssignment.objects.filter(
            student=student,
            requirement=requirement,
            status__in=["assigned", "in_progress"]
        ).first()

        if not revision:
            revision = StudentRevisionAssignment.objects.create(
                student=student,
                requirement=requirement,
                source_observation=observation,
                assigned_by=observed_by,
                reason=weaknesses,
                practice_guidance=feedback
            )

    else:
        raise ValueError("Invalid observation result.")

    return observation, progress, revision