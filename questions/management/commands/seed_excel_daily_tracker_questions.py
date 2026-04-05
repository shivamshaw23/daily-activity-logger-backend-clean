from django.core.management.base import BaseCommand

from questions.models import Question, Section


SECTIONS = [
    {"name": "Mood", "tags": ["daily", "mood", "excel_scoring"]},
    {"name": "Sleep", "tags": ["daily", "sleep", "excel_scoring"]},
    {"name": "Activity /Hobby", "tags": ["daily", "activity", "hobby", "excel_scoring"]},
    {"name": "Hydration", "tags": ["daily", "hydration", "excel_scoring"]},
    {"name": "Digital", "tags": ["daily", "digital", "excel_scoring"]},
    {"name": "Nutrition", "tags": ["daily", "nutrition", "excel_scoring"]},
    {"name": "Stress", "tags": ["daily", "stress", "excel_scoring"]},
    {"name": "Physcical", "tags": ["daily", "physical", "exercise", "excel_scoring"]},
]


QUESTIONS = [
    {
        "section": "Mood",
        "text": "Mood Emoji",
        "response_type": "buttons",
        "options": ["Crying", "Sad", "Neutral", "Happy", "Joyful"],
        "tags": ["emoji", "mood_score"],
    },
    {
        "section": "Sleep",
        "text": "Sleep Hours",
        "response_type": "slider",
        "options": {"min": 0, "max": 24, "step": 0.5},
        "tags": ["duration_input", "sleep_hours"],
    },
    {
        "section": "Sleep",
        "text": "Naps (Hours)",
        "response_type": "slider",
        "options": {"min": 0, "max": 12, "step": 0.5},
        "tags": ["naps"],
    },
    {
        "section": "Sleep",
        "text": "Sleep Disturbances",
        "response_type": "slider",
        "options": {"min": 0, "max": 20, "step": 1},
        "tags": ["disturbances"],
    },
    {
        "section": "Sleep",
        "text": "Sleep Quality",
        "response_type": "buttons",
        "options": ["Low", "Medium", "Good"],
        "tags": ["quality"],
    },
    {
        "section": "Activity /Hobby",
        "text": "Activity/Hobby Rating",
        "response_type": "buttons",
        "options": ["Worst", "Bad", "Okay", "Good", "Very Good"],
        "tags": ["activity_rating"],
    },
    {
        "section": "Hydration",
        "text": "Water Intake (Litre)",
        "response_type": "buttons",
        "options": ["0.5", "1", "1.5", "2", "2.5", "3", ">3"],
        "tags": ["litre", "water_intake"],
    },
    {
        "section": "Digital",
        "text": "Screentime Hours",
        "response_type": "buttons",
        "options": ["0-2", "3", "4", "5", "6", "7", ">=8"],
        "tags": ["screen", "hours"],
    },
    {
        "section": "Digital",
        "text": "Social Media Hours",
        "response_type": "buttons",
        "options": ["1", "2", "3", "4", ">4"],
        "tags": ["social", "hours"],
    },
    {
        "section": "Nutrition",
        "text": "Meals Taken",
        "response_type": "buttons",
        "options": ["0", "1", "2", "3"],
        "tags": ["meals_taken"],
    },
    {
        "section": "Nutrition",
        "text": "Meal Regularity Time Penalty",
        "response_type": "slider",
        "options": {"min": -10, "max": 0, "step": 0.5},
        "tags": ["time_penalty", "regularity"],
    },
    {
        "section": "Stress",
        "text": "Stress Level",
        "response_type": "buttons",
        "options": ["Very High", "High", "Moderate", "Low", "Very Low"],
        "tags": ["stress_level"],
    },
    {
        "section": "Physcical",
        "text": "Steps",
        "response_type": "buttons",
        "options": ["<2k", "2k-10k", "4k-6k", "6k-8k", "8k-10k", "10k-12k", "12k>"],
        "tags": ["steps", "exercise"],
    },
    {
        "section": "Physcical",
        "text": "Gym (mins)",
        "response_type": "slider",
        "options": {"min": 0, "max": 120, "step": 10},
        "tags": ["gym", "minutes"],
    },
]


class Command(BaseCommand):
    help = "Seed sections and questions from the Daily Tracker Excel scoring sheet."

    def handle(self, *args, **options):
        created_sections = 0
        updated_sections = 0
        created_questions = 0
        updated_questions = 0

        section_map = {}
        for section_data in SECTIONS:
            section, created = Section.objects.get_or_create(
                name=section_data["name"],
                defaults={"tags": section_data["tags"]},
            )
            if created:
                created_sections += 1
            else:
                if section.tags != section_data["tags"]:
                    section.tags = section_data["tags"]
                    section.save(update_fields=["tags"])
                    updated_sections += 1
            section_map[section.name] = section

        for question_data in QUESTIONS:
            section = section_map[question_data["section"]]
            question, created = Question.objects.get_or_create(
                section=section,
                text=question_data["text"],
                defaults={
                    "response_type": question_data["response_type"],
                    "options": question_data["options"],
                    "tags": question_data["tags"],
                },
            )
            if created:
                created_questions += 1
                continue

            has_changes = False
            if question.response_type != question_data["response_type"]:
                question.response_type = question_data["response_type"]
                has_changes = True
            if question.options != question_data["options"]:
                question.options = question_data["options"]
                has_changes = True
            if question.tags != question_data["tags"]:
                question.tags = question_data["tags"]
                has_changes = True
            if has_changes:
                question.save(update_fields=["response_type", "options", "tags"])
                updated_questions += 1

        self.stdout.write(self.style.SUCCESS("Excel-based question seed complete."))
        self.stdout.write(
            f"Sections -> created: {created_sections}, updated: {updated_sections}, total: {Section.objects.count()}"
        )
        self.stdout.write(
            f"Questions -> created: {created_questions}, updated: {updated_questions}, total: {Question.objects.count()}"
        )

        for section_name in [s["name"] for s in SECTIONS]:
            section = Section.objects.get(name=section_name)
            question_ids = list(section.questions.values_list("id", flat=True))
            self.stdout.write(f"{section_name}: question_ids={question_ids}")
