python manage.py shell << 'EOF'
from AjiraApp.models import Religion

religions = [
    # ---------------- CHRISTIANITY ----------------
    {
        "title": "Christianity",
        "denomination": "Catholic",
        "description": "Catholic Christianity follows the teachings of Jesus Christ under the authority of the Roman Catholic Church.",
        "primary_color": "#4CAF50",
        "secondary_color": "#2196F3",
    },
    {
        "title": "Christianity",
        "denomination": "Protestant",
        "description": "Protestant Christianity emphasizes salvation by faith alone and the authority of Scripture.",
        "primary_color": "#388E3C",
        "secondary_color": "#1976D2",
    },
    {
        "title": "Christianity",
        "denomination": "Orthodox",
        "description": "Orthodox Christianity preserves ancient Christian traditions and liturgical practices.",
        "primary_color": "#2E7D32",
        "secondary_color": "#0D47A1",
    },
    {
        "title": "Christianity",
        "denomination": "Pentecostal",
        "description": "Pentecostal Christianity emphasizes the work of the Holy Spirit and spiritual gifts.",
        "primary_color": "#C62828",
        "secondary_color": "#FBC02D",
    },

    # ---------------- ISLAM ----------------
    {
        "title": "Islam",
        "denomination": "Sunni",
        "description": "Sunni Islam is the largest branch of Islam, following the Sunnah of Prophet Muhammad.",
        "primary_color": "#00695C",
        "secondary_color": "#004D40",
    },
    {
        "title": "Islam",
        "denomination": "Shia",
        "description": "Shia Islam holds that leadership should come from the family of Prophet Muhammad.",
        "primary_color": "#1A237E",
        "secondary_color": "#283593",
    },
    {
        "title": "Islam",
        "denomination": "Sufism",
        "description": "Sufism focuses on the mystical and spiritual aspects of Islam.",
        "primary_color": "#4E342E",
        "secondary_color": "#8D6E63",
    },

    # ---------------- JUDAISM ----------------
    {
        "title": "Judaism",
        "denomination": "Orthodox",
        "description": "Orthodox Judaism strictly follows traditional Jewish law and customs.",
        "primary_color": "#1E88E5",
        "secondary_color": "#0D47A1",
    },
    {
        "title": "Judaism",
        "denomination": "Conservative",
        "description": "Conservative Judaism balances tradition with modern interpretation.",
        "primary_color": "#1565C0",
        "secondary_color": "#90CAF9",
    },
    {
        "title": "Judaism",
        "denomination": "Reform",
        "description": "Reform Judaism emphasizes personal faith and modern values.",
        "primary_color": "#42A5F5",
        "secondary_color": "#BBDEFB",
    },

    # ---------------- HINDUISM ----------------
    {
        "title": "Hinduism",
        "denomination": "Vaishnavism",
        "description": "Vaishnavism worships Vishnu and his incarnations like Krishna and Rama.",
        "primary_color": "#F57C00",
        "secondary_color": "#FFB300",
    },
    {
        "title": "Hinduism",
        "denomination": "Shaivism",
        "description": "Shaivism centers worship around Lord Shiva.",
        "primary_color": "#5D4037",
        "secondary_color": "#795548",
    },
    {
        "title": "Hinduism",
        "denomination": "Shaktism",
        "description": "Shaktism focuses on worship of the Divine Feminine (Shakti).",
        "primary_color": "#AD1457",
        "secondary_color": "#F06292",
    },

    # ---------------- BUDDHISM ----------------
    {
        "title": "Buddhism",
        "denomination": "Theravada",
        "description": "Theravada Buddhism emphasizes monastic discipline and original teachings of Buddha.",
        "primary_color": "#6D4C41",
        "secondary_color": "#A1887F",
    },
    {
        "title": "Buddhism",
        "denomination": "Mahayana",
        "description": "Mahayana Buddhism promotes the path of the Bodhisattva.",
        "primary_color": "#8E24AA",
        "secondary_color": "#CE93D8",
    },
    {
        "title": "Buddhism",
        "denomination": "Vajrayana",
        "description": "Vajrayana Buddhism includes tantric practices and rituals.",
        "primary_color": "#C62828",
        "secondary_color": "#FFD54F",
    },

    # ---------------- OTHER WORLD RELIGIONS ----------------
    {
        "title": "Sikhism",
        "denomination": "Khalsa",
        "description": "Sikhism teaches devotion to one God and equality of all humans.",
        "primary_color": "#1976D2",
        "secondary_color": "#FFC107",
    },
    {
        "title": "Taoism",
        "denomination": "Philosophical Taoism",
        "description": "Taoism emphasizes harmony with the Tao, the natural order of the universe.",
        "primary_color": "#2E7D32",
        "secondary_color": "#A5D6A7",
    },
    {
        "title": "Confucianism",
        "denomination": "Classical",
        "description": "Confucianism focuses on moral values, social harmony, and respect.",
        "primary_color": "#5D4037",
        "secondary_color": "#D7CCC8",
    },
    {
        "title": "Traditional African Religion",
        "denomination": "Indigenous",
        "description": "Traditional African religions emphasize ancestors, spirits, and community harmony.",
        "primary_color": "#6A1B9A",
        "secondary_color": "#BA68C8",
    },

    # ---------------- ANTICHRIST ----------------
    {
        "title": "Antichrist",
        "denomination": "Eschatological Figure",
        "description": "The Antichrist is a figure described in Christian eschatology as opposing Christ.",
        "primary_color": "#B71C1C",
        "secondary_color": "#000000",
    },
]

created_count = 0

for data in religions:
    religion, created = Religion.objects.get_or_create(
        title=data["title"],
        denomination=data["denomination"],
        defaults={
            "description": data["description"],
            "primary_color": data["primary_color"],
            "secondary_color": data["secondary_color"],
            "is_active": True,
        }
    )
    if created:
        created_count += 1
        print(f"✔ Created: {religion.title} ({religion.denomination})")
    else:
        print(f"• Exists: {religion.title} ({religion.denomination})")

print(f"\nDone. {created_count} new religions added.")
EOF
