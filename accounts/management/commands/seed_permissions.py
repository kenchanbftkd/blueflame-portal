from django.core.management.base import BaseCommand
from accounts.models import Permission


PERMISSIONS = [
    # ACCOUNTS
    ("Accounts", "users.view_user", "View Users"),
    ("Accounts", "users.create_user", "Create Users"),
    ("Accounts", "users.edit_user", "Edit Users"),
    ("Accounts", "users.deactivate_user", "Deactivate Users"),

    # ROLES AND PERMISSIONS
    ("Roles", "roles.view_role", "View Roles"),
    ("Roles", "roles.create_role", "Create Roles"),
    ("Roles", "roles.edit_role", "Edit Roles"),
    ("Roles", "roles.assign_role", "Assign Roles"),
    ("Roles", "roles.manage_permissions", "Manage Permissions"),

    # STUDENTS
    ("Students", "students.view_student", "View Students"),
    ("Students", "students.create_student", "Register Students"),
    ("Students", "students.edit_student", "Edit Student Profiles"),

    # INSTRUCTORS
    ("Instructors", "instructors.view_instructor", "View Instructors"),
    ("Instructors", "instructors.manage_instructor", "Manage Instructors"),

    # TRAINING GROUPS
    ("Training Groups", "groups.view_group", "View Training Groups"),
    ("Training Groups", "groups.create_group", "Create Training Groups"),
    ("Training Groups", "groups.edit_group", "Edit Training Groups"),
    ("Training Groups", "groups.assign_student", "Assign Students to Groups"),

    # CURRICULUM
    ("Curriculum", "curriculum.view_lesson", "View Lessons"),
    ("Curriculum", "curriculum.create_lesson", "Create Lessons"),
    ("Curriculum", "curriculum.edit_lesson", "Edit Lessons"),
    ("Curriculum", "curriculum.publish_lesson", "Publish Lessons"),

    # ATTENDANCE
    ("Attendance", "attendance.view_attendance", "View Attendance"),
    ("Attendance", "attendance.record_attendance", "Record Attendance"),
    ("Attendance", "attendance.correct_attendance", "Correct Attendance"),
    ("Attendance", "attendance.view_reports", "View Attendance Reports"),

    # ASSESSMENTS
    ("Assessments", "assessments.view_assessment", "View Assessments"),
    ("Assessments", "assessments.create_assessment", "Create Assessments"),
    ("Assessments", "assessments.assess_student", "Assess Students"),
    ("Assessments", "assessments.review_practice", "Review Practice Submissions"),

    # GRADING
    ("Grading", "grading.view_grading", "View Grading Records"),
    ("Grading", "grading.schedule_exam", "Schedule Examinations"),
    ("Grading", "grading.appoint_examiner", "Appoint Grading Examiners"),
    ("Grading", "grading.record_result", "Record Examination Results"),
    ("Grading", "grading.approve_promotion", "Approve Belt Promotions"),
  
    # CERTIFICATES
    ("Certificates", "certificates.view_certificate", "View Certificates"),
    ("Certificates", "certificates.issue_certificate", "Issue Certificates"),

    # MEMBERSHIPS
    ("Membership", "membership.view_membership", "View Memberships"),
    ("Membership", "membership.manage_membership", "Manage Memberships"),

    # PAYMENTS
    ("Payments", "payments.view_payment", "View Payments"),
    ("Payments", "payments.record_payment", "Record Payments"),
    ("Payments", "payments.verify_payment", "Verify Payments"),
    ("Payments", "payments.issue_receipt", "Issue Payment Receipts"),

    # ANNOUNCEMENTS
    ("Announcements", "announcements.view_announcement", "View Announcements"),
    ("Announcements", "announcements.create_announcement", "Create Announcements"),
    ("Announcements", "announcements.publish_announcement", "Publish Announcements"),

    # REPORTS
    ("Reports", "reports.view_reports", "View Academy Reports"),

    # SYSTEM
    ("System", "system.view_activity_logs", "View Activity Logs"),
    ("System", "system.manage_settings", "Manage System Settings"),
]


class Command(BaseCommand):
    help = "Populate the Blueflame permission catalogue"

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for module, codename, name in PERMISSIONS:
            permission, created = Permission.objects.update_or_create(
                codename=codename,
                defaults={
                    "name": name,
                    "module": module,
                    "description": f"Allows authorised users to: {name.lower()}.",
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Permission catalogue completed. "
                f"Created: {created_count}, Updated: {updated_count}"
            )
        )