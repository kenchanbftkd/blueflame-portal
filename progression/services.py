from progression.models import (
    PlacementAssessment,
    StudentCurriculumProgress,
    SkillObservation,
    StudentRevisionAssignment,
    StudentRevisionCarryover,
)
from ranks.models import Rank, StudentRankHistory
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

@transaction.atomic
def authorize_revision_carryover(
    revision,
    authorized_by,
    reason
):
    # 1. Confirm the authorising user is authenticated.
    if not authorized_by.is_authenticated:
        raise PermissionDenied(
            "You must be logged in to authorize revision carryover."
        )

    # 2. Check administrator authority.
    is_administrator = (
        authorized_by.is_superuser
        or UserRoleAssignment.objects.filter(
            user=authorized_by,
            role__name="Administrator",
            is_active=True
        ).exists()
    )

    if not is_administrator:
        raise PermissionDenied(
            "Only an Administrator can authorize revision carryover."
        )

    # 3. Require an explanation.
    if not reason or not reason.strip():
        raise ValueError(
            "A reason is required to authorize revision carryover."
        )

    # 4. Lock and retrieve the revision.
    revision = StudentRevisionAssignment.objects.select_for_update().select_related(
        "student",
        "requirement",
        "requirement__rank"
    ).get(pk=revision.pk)

    if revision.status not in ["assigned", "in_progress"]:
        raise ValueError(
            "Only outstanding revisions can be carried over."
        )

    # 5. Retrieve the student's current rank.
    current_rank_record = StudentRankHistory.objects.filter(
        student=revision.student,
        is_current=True
    ).select_for_update().select_related("rank").first()

    if not current_rank_record:
        raise ValueError(
            "This student does not have a current rank."
        )

    current_rank = current_rank_record.rank

    # 6. Ensure the revision is not from a future rank.
    if revision.requirement.rank.level > current_rank.level:
        raise ValueError(
            "This revision cannot be carried over because "
            "it belongs to a higher rank than the student's current rank."
        )

    # 7. Find the immediate next active rank.
    next_rank = Rank.objects.filter(
        is_active=True,
        level__gt=current_rank.level
    ).order_by("level").first()

    if not next_rank:
        raise ValueError(
            "There is no higher active rank available."
        )

    # Prevent duplicate carryovers to the same rank.
    if StudentRevisionCarryover.objects.filter(
        revision=revision,
        to_rank=next_rank
    ).exists():
        raise ValueError(
            "This revision has already been carried over to this rank."
        )

    # 8. Create the carryover record.
    carryover = StudentRevisionCarryover.objects.create(
        student=revision.student,
        revision=revision,
        from_rank=current_rank,
        to_rank=next_rank,
        authorised_by=authorized_by,
        reason=reason.strip()
    )

    return carryover

def check_grading_eligibility(student):
    """
    Check whether a student has satisfied the requirements
    for formal grading.
    """

    # 1. Find the student's current rank.
    current_rank_record = StudentRankHistory.objects.filter(
        student=student,
        is_current=True
    ).select_related("rank").first()

    if not current_rank_record:
        return {
            "eligible": False,
            "current_rank": None,
            "missing_core_requirements": [],
            "outstanding_revisions": [],
            "blocking_reasons": [
                "The student has no assigned current rank."
            ]
        }

    current_rank = current_rank_record.rank

    # 2. Retrieve mandatory core requirements for that rank.
    requirements = RankCurriculum.objects.filter(
        rank=current_rank,
        requirement_type="core",
        is_mandatory=True,
        is_active=True
    ).order_by("display_order", "id")

    # 3. Retrieve the student's progress records.
    progress_records = {
        progress.requirement_id: progress
        for progress in StudentCurriculumProgress.objects.filter(
            student=student,
            requirement__in=requirements
        )
    }

    # 4. Identify requirements not yet confirmed competent.
    missing_requirements = []

    for requirement in requirements:
        progress = progress_records.get(requirement.id)

        if (
            not progress
            or progress.status != "competent"
            or not progress.competent_observation_id
        ):
            missing_requirements.append(requirement)

    # 5. Find all outstanding revisions, including older ranks.
    outstanding_revisions = list(
        StudentRevisionAssignment.objects.filter(
            student=student,
            status__in=["assigned", "in_progress"]
        ).select_related(
            "requirement",
            "requirement__rank"
        ).order_by("assigned_at")
    )

    # 6. Explain what is preventing grading.
    blocking_reasons = []

    if not requirements.exists():
        blocking_reasons.append(
            "No active mandatory core curriculum is configured for this rank."
        )

    if missing_requirements:
        blocking_reasons.append(
            "Some mandatory core requirements have not been confirmed competent."
        )


    # 7. Return the eligibility result.
    return {
        "eligible": not blocking_reasons,
        "current_rank": current_rank,
        "missing_core_requirements": missing_requirements,
        "outstanding_revisions": outstanding_revisions,
        "blocking_reasons": blocking_reasons
    }