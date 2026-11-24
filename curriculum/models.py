from django.db import models

from ranks.models import Rank

class Skill(models.Model):

    CATEGORIES = [
        ("stance", "Stances"),
        ("technique", "General Techniques"),
        ("blocking", "Blocking Techniques"),
        ("punching", "Punching Techniques"),
        ("striking", "Striking Techniques"),
        ("kicking", "Kicking Techniques"),
        ("movement", "Movement and Footwork"),
        ("forms", "Forms and Patterns"),
        ("theory", "Theory and Knowledge"),
        ("discipline", "Discipline and Etiquette"),
        ("sparring", "Sparring"),
        ("fitness", "Physical Fitness"),
        ("self_defence", "Self Defence"),
    ]

    korean_name = models.CharField(
        max_length=150,
        blank=True
    )

    hangul = models.CharField(
        max_length=150,
        blank=True
    )

    english_name = models.CharField(
    max_length=200,
    unique=True
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORIES
    )

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):

        if self.korean_name:
            return f"{self.korean_name} ({self.english_name})"

        return self.english_name

class RankCurriculum(models.Model):

    REQUIREMENT_TYPES = [
        ("core", "Core Learning"),
        ("revision", "Revision and Mastery"),
        ]

    CATEGORIES = [
        ("technique", "Technique"),
        ("forms", "Forms and Patterns"),
        ("kicking", "Kicking Techniques"),
        ("sparring", "Sparring"),
        ("fitness", "Physical Fitness"),
        ("theory", "Theory and Knowledge"),
        ("discipline", "Discipline and Etiquette"),
        ("self_defence", "Self Defence"),
    ]

    ASSESSMENT_TYPES = [
        ("practical", "Practical"),
        ("theoretical", "Theoretical"),
        ("observation", "Instructor Observation"),
        ("physical", "Physical Assessment"),
    ]

    rank = models.ForeignKey(
        Rank,
        on_delete=models.PROTECT,
        related_name="skill_requirements"
    )

    requirement_type = models.CharField(
        max_length=10,
        choices=REQUIREMENT_TYPES,
        default="core"
    )

    is_milestone = models.BooleanField(
    default=False,
    help_text="Marks this requirement as a progression milestone rather than an ordinary curriculum requirement."
    )

    skill = models.ForeignKey(
    Skill,
    on_delete=models.PROTECT,
    related_name="rank_requirements",
    null=True,
    blank=True
    )

    name = models.CharField(
        max_length=200
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORIES
    )

    description = models.TextField()

    assessment_criteria = models.TextField(
        help_text="Describe what the student must demonstrate to pass."
    )

    assessment_type = models.CharField(
        max_length=20,
        choices=ASSESSMENT_TYPES,
        default="practical"
    )

    is_mandatory = models.BooleanField(
        default=True
    )

    display_order = models.PositiveIntegerField(
        default=1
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

    class Meta:
        ordering = ["rank__level", "display_order"]

        constraints = [
            models.UniqueConstraint(
                fields=["rank", "name"],
                name="unique_skill_per_rank"
            )
        ]

    def __str__(self):
        return f"{self.rank.name} - {self.name}"