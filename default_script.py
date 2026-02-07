from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date
from AjiraApp.models import Religion, Scripture, DailyMotivation, News

# -------------------------------------------------
# Helper admin user
# -------------------------------------------------
admin, _ = User.objects.get_or_create(
    username="system_admin",
    defaults={
        "email": "admin@example.com",
        "is_staff": True,
        "is_superuser": True
    }
)

# -------------------------------------------------
# RELIGIONS (REAL & GLOBAL)
# -------------------------------------------------
religions_data = [
    {
        "title": "Christianity",
        "description": "A monotheistic religion centered on the life and teachings of Jesus Christ.",
        "denomination": "Catholic, Protestant, Orthodox",
        "primary_color": "#3F51B5",
        "secondary_color": "#FFC107"
    },
    {
        "title": "Islam",
        "description": "A monotheistic faith based on the belief in one God (Allah) and the teachings of Prophet Muhammad.",
        "denomination": "Sunni, Shia",
        "primary_color": "#2E7D32",
        "secondary_color": "#A5D6A7"
    },
    {
        "title": "Hinduism",
        "description": "An ancient and diverse spiritual tradition originating in the Indian subcontinent.",
        "denomination": "Shaivism, Vaishnavism, Shaktism",
        "primary_color": "#FF5722",
        "secondary_color": "#FFCCBC"
    },
    {
        "title": "Buddhism",
        "description": "A spiritual tradition based on the teachings of Siddhartha Gautama (the Buddha).",
        "denomination": "Theravada, Mahayana, Vajrayana",
        "primary_color": "#6A1B9A",
        "secondary_color": "#CE93D8"
    },
    {
        "title": "Judaism",
        "description": "One of the world’s oldest monotheistic religions, rooted in the Hebrew Bible.",
        "denomination": "Orthodox, Conservative, Reform",
        "primary_color": "#1A237E",
        "secondary_color": "#90CAF9"
    },
]

religions = {}
for r in religions_data:
    obj, _ = Religion.objects.get_or_create(
        title=r["title"],
        defaults=r
    )
    religions[r["title"]] = obj

print("✔ Religions seeded")

# -------------------------------------------------
# SCRIPTURES (DESCRIPTIVE – NOT FABRICATED VERSES)
# -------------------------------------------------
scriptures_data = [
    {
        "religion": "Christianity",
        "title": "Teachings of Love and Compassion",
        "content": "Christian teachings emphasize love, forgiveness, humility, and care for others.",
        "category": "teaching",
    },
    {
        "religion": "Islam",
        "title": "Principles of Faith and Charity",
        "content": "Islam encourages faith in one God, prayer, charity, fasting, and moral conduct.",
        "category": "teaching",
    },
    {
        "religion": "Hinduism",
        "title": "Paths of Dharma",
        "content": "Hindu philosophy teaches righteous living, self-knowledge, and spiritual balance.",
        "category": "wisdom",
    },
    {
        "religion": "Buddhism",
        "title": "The Middle Path",
        "content": "Buddhism teaches mindfulness, compassion, and liberation from suffering.",
        "category": "wisdom",
    },
    {
        "religion": "Judaism",
        "title": "Ethical Living",
        "content": "Judaism emphasizes justice, ethical behavior, and responsibility to community.",
        "category": "teaching",
    },
]

for s in scriptures_data:
    Scripture.objects.get_or_create(
        religion=religions[s["religion"]],
        title=s["title"],
        defaults={
            "content": s["content"],
            "category": s["category"],
            "created_by": admin
        }
    )

print("✔ Scriptures seeded")

# -------------------------------------------------
# DAILY MOTIVATIONS (SAFE & GENERIC)
# -------------------------------------------------
motivations = [
    ("Christianity", "Hope and Faith", "Faith encourages hope even in difficult times."),
    ("Islam", "Patience and Trust", "Patience and trust are central values in spiritual life."),
    ("Hinduism", "Inner Balance", "Peace comes from understanding oneself."),
    ("Buddhism", "Mindful Living", "Awareness brings clarity and compassion."),
    ("Judaism", "Justice and Kindness", "A just and kind society benefits everyone."),
]

for religion, title, content in motivations:
    DailyMotivation.objects.get_or_create(
        religion=religions[religion],
        date=date.today(),
        defaults={
            "title": title,
            "content": content,
            "author": "System"
        }
    )

print("✔ Daily motivations seeded")

# -------------------------------------------------
# GLOBAL NEWS (NON-LOCAL, NON-MISLEADING)
# -------------------------------------------------
news_items = [
    "Global Interfaith Leaders Call for Peace and Dialogue",
    "Religious Communities Unite for Climate Action",
    "World Conference Highlights Role of Faith in Mental Wellbeing",
]

for title in news_items:
    News.objects.get_or_create(title=title)

print("✔ Global news seeded")

print("\n🎉 INITIAL DATA SEEDING COMPLETE")
