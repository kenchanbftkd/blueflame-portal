from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Role, Permission, RolePermission


ROLE_PERMISSIONS = {

    # HEAD INSTRUCTOR
    "Head Instructor": [
        "users.view_user",
        "students.view_student",
        "students.edit_student",
        "instructors.view_instructor",
        "instructors.manage_instructor",
        "groups.view_group",
        "groups.create_group",
        "groups.edit_group",
        "groups.assign_student",
        "curriculum.view_lesson",
        "curriculum.create_lesson",
        "curriculum.edit_lesson",
        "curriculum.publish_lesson",
        "attendance.view_attendance",
        "attendance.record_attendance",
        "attendance.view_reports",
        "assessments.view_assessment",
        "assessments.create_assessment",
        "assessments.assess_student",
        "assessments.review_practice",
        "grading.view_grading",
        "grading.appoint_examiner",
        "grading.approve_promotion",
        "reports.view_reports",
    ],

    # GRADING OFFICER
    "Grading Officer": [
        "students.view_student",
        "groups.view_group",
        "grading.view_grading",
        "grading.schedule_exam",
        "grading.view_grading",
        "grading.schedule_exam",
        "grading.appoint_examiner",
        "grading.record_result",
        "grading.approve_promotion",
        "grading.record_result",
        "grading.approve_promotion",
        "certificates.view_certificate",
        "certificates.issue_certificate",
        "payments.view_payment",
    ],

    # INSTRUCTOR
    "Instructor": [
        "students.view_student",
        "instructors.view_instructor",
        "groups.view_group",
        "curriculum.view_lesson",
        "attendance.view_attendance",
        "attendance.record_attendance",
        "assessments.view_assessment",
        "assessments.create_assessment",
        "assessments.assess_student",
        "assessments.review_practice",
        "grading.view_grading",
    ],

    # SECRETARY
    "Secretary": [
        "users.view_user",
        "users.create_user",
        "users.edit_user",
        "students.view_student",
        "students.create_student",
        "students.edit_student",
        "groups.view_group",
        "groups.assign_student",
        "announcements.view_announcement",
        "announcements.create_announcement",
        "announcements.publish_announcement",
    ],

    # ATTENDANCE OFFICER
    "Attendance Officer": [
        "students.view_student",
        "groups.view_group",
        "attendance.view_attendance",
        "attendance.record_attendance",
        "attendance.correct_attendance",
        "attendance.view_reports",
    ],

    # FINANCIAL SECRETARY
    "Financial Secretary": [
        "students.view_student",
        "membership.view_membership",
        "membership.manage_membership",
        "payments.view_payment",
        "payments.record_payment",
        "payments.verify_payment",
        "payments.issue_receipt",
    ],

    # CLASS REPRESENTATIVE
    "Class Representative": [
        "students.view_student",
        "groups.view_group",
        "attendance.view_attendance",
        "announcements.view_announcement",
    ],

    # STUDENT
    "Student": [
        "students.view_student",
        "curriculum.view_lesson",
        "attendance.view_attendance",
        "assessments.view_assessment",
        "grading.view_grading",
        "certificates.view_certificate",
        "membership.view_membership",
        "payments.view_payment",
        "announcements.view_announcement",
    ],

    # PARENT/GUARDIAN
    "Parent/Guardian": [
        "students.view_student",
        "curriculum.view_lesson",
        "attendance.view_attendance",
        "assessments.view_assessment",
        "grading.view_grading",
        "certificates.view_certificate",
        "membership.view_membership",
        "payments.view_payment",
        "announcements.view_announcement",
    ],
}


class Command(BaseCommand):

    help = "Assign permissions to Blueflame system roles"

    @transaction.atomic
    def handle(self, *args, **options):

        created_count = 0
        existing_count = 0

        # Give Administrator every available permission.
        administrator = Role.objects.filter(
            name="Administrator"
        ).first()

        if not administrator:
            raise CommandError(
                "Administrator role was not found."
            )

        all_permissions = Permission.objects.all()

        for permission in all_permissions:
            _, created = RolePermission.objects.get_or_create(
                role=administrator,
                permission=permission,
            )

            if created:
                created_count += 1
            else:
                existing_count += 1

        # Assign permissions to the other roles.
        for role_name, permission_codes in ROLE_PERMISSIONS.items():

            role = Role.objects.filter(
                name=role_name
            ).first()

            if not role:
                raise CommandError(
                    f"Role not found: {role_name}"
                )

            for codename in permission_codes:

                permission = Permission.objects.filter(
                    codename=codename
                ).first()

                if not permission:
                    raise CommandError(
                        f"Permission not found: {codename}"
                    )

                _, created = RolePermission.objects.get_or_create(
                    role=role,
                    permission=permission,
                )

                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Role permissions assigned successfully!"
            )
        )

        self.stdout.write(
            f"New assignments: {created_count}"
        )

        self.stdout.write(
            f"Existing assignments: {existing_count}"
        )