import json
import random
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.utils.timezone import now, make_aware

# Faker
try:
    from faker import Faker
except ImportError:
    import sys, subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "faker"])
    from faker import Faker

from AjiraApp.models import (
    Hostel, Room, Booking, Review,
    HostelRoute, Landmark, UserSavedLocation, BookingMessage, MapSettings
)

User = get_user_model()
fake = Faker()

print("🚀 Starting hostel dummy data population...")

# ==================================================
# SUPERUSER
# ==================================================
admin, created = User.objects.get_or_create(
    username="admin",
    defaults={"email": "admin@hostelhub.com"}
)
if created:
    admin.is_staff = True
    admin.is_superuser = True
    admin.set_password("admin123")
    admin.save()
    print("✓ Admin created")
else:
    print("• Admin already exists")

# ==================================================
# LANDLORDS + STUDENTS
# ==================================================
landlords = []
landlord_data = [
    ("John", "Doe", "johndoe"),
    ("Sarah", "Smith", "sarahs"),
    ("Michael", "Johnson", "mikej"),
    ("Emily", "Williams", "emilyw"),
    ("Robert", "Brown", "robb"),
]

for fn, ln, username in landlord_data:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "first_name": fn,
            "last_name": ln,
            "email": f"{username}@example.com",
        }
    )
    if created:
        user.set_password("password123")
        user.save()
        print(f"✓ Landlord created: {username}")
    landlords.append(user)

for i in range(10):
    username = f"student{i+1}"
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": f"{username}@university.edu",
        }
    )
    if created:
        user.set_password("password123")
        user.save()
        print(f"✓ Student created: {username}")

# ==================================================
# HOSTELS
# ==================================================
hostel_data = [
    ("University View Hostel", "Westlands, Nairobi", -1.2665, 36.8035),
    ("Green Valley Apartments", "Kilimani, Nairobi", -1.2908, 36.7965),
    ("City Center Hostel", "CBD, Nairobi", -1.2864, 36.8172),
    ("Campus Suites", "Kileleshwa, Nairobi", -1.2801, 36.7932),
    ("Budget Stay Hostel", "Buruburu, Nairobi", -1.2756, 36.8781),
]

hostels = []

for i, (name, location, lat, lon) in enumerate(hostel_data):
    hostel, created = Hostel.objects.get_or_create(
        name=name,
        defaults={
            "landlord": landlords[i % len(landlords)],
            "location": location,
            "latitude": lat,
            "longitude": lon,
            "description": fake.paragraph(),
            "amenities": "WiFi, Security, Water, Laundry",
            "rules": "No loud music after 10PM",
            "is_active": True,
            "is_verified": True,
        }
    )
    hostels.append(hostel)
    print(f"{'✓ Created' if created else '• Exists'} hostel: {name}")

# ==================================================
# ROOMS
# ==================================================
room_prices = {
    "single": 8000,
    "double": 12000,
    "shared": 5000,
    "suite": 25000,
}

for hostel in hostels:
    room_number = 100
    for room_type, price in room_prices.items():
        for _ in range(3):
            room_number += 1
            Room.objects.get_or_create(
                hostel=hostel,
                room_number=str(room_number),
                defaults={
                    "room_type": room_type,
                    "description": f"{room_type.capitalize()} room",
                    "capacity": 1 if room_type == "single" else 2,
                    "beds": 1 if room_type == "single" else 2,
                    "price_per_month": price,
                    "security_deposit": price * 1.5,
                    "is_available": True,
                    "available_from": make_aware(datetime.now()),
                }
            )
    print(f"✓ Rooms added for {hostel.name}")

# ==================================================
# BOOKINGS
# ==================================================
students = list(User.objects.filter(username__startswith="student"))
rooms = list(Room.objects.all())

for _ in range(30):
    user = random.choice(students)
    room = random.choice(rooms)

    Booking.objects.create(
        user=user,
        room=room,
        check_in_date=now().date(),
        check_out_date=(now() + timedelta(days=180)).date(),
        duration_months=6,
        monthly_rate=room.price_per_month,
        security_deposit=room.security_deposit,
        total_amount=(room.price_per_month * 6) + room.security_deposit,
        amount_paid=room.price_per_month * 2,
        status="confirmed",
        payment_status="partial",
        visitor_name=f"{user.first_name} {user.last_name}",
        visitor_phone=f"+2547{random.randint(10000000, 99999999)}",
        visitor_email=user.email,
    )

print("✓ Bookings created")

# ==================================================
# REVIEWS
# ==================================================
for hostel in hostels:
    for _ in range(3):
        user = random.choice(students)
        Review.objects.get_or_create(
            user=user,
            hostel=hostel,
            defaults={
                "rating": random.randint(3, 5),
                "comment": fake.paragraph(),
                "is_approved": True,
            }
        )

print("✓ Reviews created")

# ==================================================
# MAP SETTINGS
# ==================================================
MapSettings.load()
print("✓ Map settings initialized")

# ==================================================
# SUMMARY
# ==================================================
print("\n📊 DATA SUMMARY")
print("Users:", User.objects.count())
print("Hostels:", Hostel.objects.count())
print("Rooms:", Room.objects.count())
print("Bookings:", Booking.objects.count())
print("Reviews:", Review.objects.count())

print("\n✅ DATA POPULATION COMPLETE")
print("Admin login → admin / admin123")
