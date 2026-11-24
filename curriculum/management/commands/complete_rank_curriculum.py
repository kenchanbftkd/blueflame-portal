from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Max

from curriculum.models import Skill, RankCurriculum
from ranks.models import Rank


class Command(BaseCommand):

    help = "Complete the 10th and 9th Keup curriculum requirements"

    CURRICULUM = {
        "10th Keup": [
            "Charyeot Seogi",
            "Junbi Seogi",
            "Naranhi Seogi",
            "Moa Seogi",
            "Ap Seogi",
            "Juchum Seogi",
            "Ap Kubi",
            "Arae Makgi",
            "Momtong Jireugi",
            "Ap Ditgi",
            "Dwi Ditgi",
            "Dwiro Dora",
            "Bal Bakkwo",
            "Kibon Il Jang",
        ],

        "9th Keup": [
            "Charyeot Seogi",
            "Junbi Seogi",
            "Naranhi Seogi",
            "Moa Seogi",
            "Ap Seogi",
            "Juchum Seogi",
            "Ap Kubi",
            "Arae Makgi",
            "Momtong Jireugi",
            "Ap Ditgi",
            "Dwi Ditgi",
            "Dwiro Dora",
            "Bal Bakkwo",
            "Kibon Il Jang",
            "Mureup Chigi",
            "Ap Chagi",
            "Dollyeo Chagi",
            "Momtong Bakkat Makgi",
            "Kibon Ee Jang",
        ],
    }

    CATEGORY_MAPPING = {
        "stance": "technique",
        "technique": "technique",
        "blocking": "technique",
        "punching": "technique",
        "striking": "technique",
        "kicking": "kicking",
        "movement": "technique",
        "forms": "forms",
        "theory": "theory",
        "discipline": "discipline",
        "sparring": "sparring",
        "fitness": "fitness",
        "self_defence": "self_defence",
    }

    @transaction.atomic
    def handle(self, *args, **options):

        created_count = 0
        existing_count = 0

        for rank_name, skill_names in self.CURRICULUM.items():

            rank = Rank.objects.get(name=rank_name)

            self.stdout.write(f"\nChecking {rank_name}...")

            for korean_name in skill_names:

                skill = Skill.objects.get(
                    korean_name=korean_name
                )

                existing = RankCurriculum.objects.filter(
                    rank=rank,
                    skill=skill,
                    is_active=True
                ).first()

                if existing:
                    existing_count += 1
                    continue

                assessment_type = "practical"

                if skill.category == "theory":
                    assessment_type = "theoretical"

                elif skill.category == "discipline":
                    assessment_type = "observation"

                last_order = (
                    RankCurriculum.objects
                    .filter(rank=rank)
                    .aggregate(Max("display_order"))
                    ["display_order__max"] or 0
                )

                RankCurriculum.objects.create(
                    rank=rank,
                    skill=skill,
                    name=str(skill),
                    category=self.CATEGORY_MAPPING[skill.category],
                    description=(
                        f"Student must learn and demonstrate "
                        f"{skill.english_name}."
                    ),
                    assessment_criteria=(
                        f"Student must demonstrate "
                        f"{skill.english_name} correctly, "
                        f"with appropriate technique, control "
                        f"and understanding."
                    ),
                    assessment_type=assessment_type,
                    is_mandatory=True,
                    display_order=last_order + 1,
                    is_active=True,
                )

                created_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Added: {rank_name} - {skill.korean_name}"
                    )
                )

        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                "Curriculum completion successful!"
            )
        )

        self.stdout.write(f"New requirements: {created_count}")
        self.stdout.write(f"Already existing: {existing_count}")