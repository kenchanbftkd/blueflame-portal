from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from curriculum.models import Skill, RankCurriculum
from ranks.models import Rank


class Command(BaseCommand):

    help = "Populate the Blueflame Taekwondo skill catalogue"

    SKILLS = [
        # STANCES
        ("Charyeot Seogi", "차렷서기", "Attention stance", "stance"),
        ("Junbi Seogi", "준비서기", "Ready stance", "stance"),
        ("Naranhi Seogi", "나란히서기", "Parallel stance", "stance"),
        ("Moa Seogi", "모아서기", "Closed stance", "stance"),
        ("Ap Seogi", "앞서기", "Walking stance", "stance"),
        ("Juchum Seogi", "주춤서기", "Horse-riding stance", "stance"),
        ("Ap Kubi", "앞굽이", "Front stance", "stance"),

        # BLOCKING
        ("Arae Makgi", "아래막기", "Low block", "blocking"),
        ("Momtong Bakkat Makgi", "몸통바깥막기", "Middle outside block", "blocking"),

        # PUNCHING
        ("Momtong Jireugi", "몸통지르기", "Middle punch", "punching"),

        # KICKING AND STRIKING
        ("Mureup Chigi", "무릎치기", "Knee strike", "striking"),
        ("Ap Chagi", "앞차기", "Front kick", "kicking"),
        ("Dollyeo Chagi", "돌려차기", "Roundhouse kick", "kicking"),

        # MOVEMENT
        ("Ap Ditgi", "앞딛기", "Forward stepping", "movement"),
        ("Dwi Ditgi", "뒤딛기", "Backward stepping", "movement"),
        ("Dwiro Dora", "뒤로 돌아", "Turn around", "movement"),
        ("Bal Bakkwo", "발 바꿔", "Switch feet", "movement"),
        ("", "", "Turning and Directional Movement", "movement"),

        # FORMS
        ("Kibon Il Jang", "기본 일장", "Basic Form 1", "forms"),
        ("Kibon Ee Jang", "기본 이장", "Basic Form 2", "forms"),

        # GENERAL REQUIREMENTS
        ("", "", "Taekwondo Etiquette and Discipline", "discipline"),
        ("", "", "Basic Taekwondo Commands", "theory"),
        ("", "", "Basic Combination Techniques", "technique"),
    ]

    RECORD_MAPPING = {
        1: "Taekwondo Etiquette and Discipline",
        2: "Closed stance",
        3: "Parallel stance",
        4: "Walking stance",
        5: "Middle punch",
        6: "Low block",
        7: "Front kick",
        8: "Basic Taekwondo Commands",
        9: "Basic Form 1",
        10: "Taekwondo Etiquette and Discipline",
        11: "Basic Taekwondo Commands",
        14: "Middle outside block",
        15: "Roundhouse kick",
        16: "Turning and Directional Movement",
        17: "Basic Combination Techniques",
    }

    @transaction.atomic
    def handle(self, *args, **options):

        skill_objects = {}

        self.stdout.write("Creating skill catalogue...")

        for korean, hangul, english, category in self.SKILLS:

            skill, created = Skill.objects.update_or_create(
                english_name=english,
                defaults={
                    "korean_name": korean,
                    "hangul": hangul,
                    "category": category,
                    "is_active": True,
                }
            )

            skill_objects[english] = skill

            if created:
                self.stdout.write(
                    self.style.SUCCESS(f"Created: {skill}")
                )

        self.stdout.write("Connecting existing curriculum records...")

        for record_id, english_name in self.RECORD_MAPPING.items():

            try:
                requirement = RankCurriculum.objects.get(pk=record_id)

            except RankCurriculum.DoesNotExist:
                raise CommandError(
                    f"Curriculum record {record_id} was not found."
                )

            skill = skill_objects[english_name]

            requirement.skill = skill
            requirement.name = str(skill)
            requirement.save()

        # Move Front Kick from 10th Keup to 9th Keup.
        front_kick = RankCurriculum.objects.get(pk=7)
        ninth_keup = Rank.objects.get(name="9th Keup")

        front_kick.rank = ninth_keup
        front_kick.save()

        # Deactivate the two requirements the academy removed.
        RankCurriculum.objects.filter(
            pk__in=[12, 13]
        ).update(is_active=False)

        # Keep the two approved requirements active.
        RankCurriculum.objects.filter(
            pk__in=[16, 17]
        ).update(is_active=True)

        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                "Blueflame skill catalogue populated successfully!"
            )
        )

        self.stdout.write(
            f"Total unique skills: {Skill.objects.count()}"
        )

        self.stdout.write(
            f"Linked curriculum records: {len(self.RECORD_MAPPING)}"
        )

        self.stdout.write("Records 12 and 13 deactivated.")
        self.stdout.write("Records 16 and 17 remain active.")
        self.stdout.write("Front Kick moved to 9th Keup.")