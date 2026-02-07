# =================== TIME TABLE VIEWS ============================
import re
from django.db.models import F, Func, Value
from django.shortcuts import render
from django.http import JsonResponse
from django.core.paginator import Paginator
from .models import TimetableEntry

# Custom function to remove spaces in queries
class RemoveSpaces(Func):
    function = "REPLACE"
    arity = 3


# 1. MAIN PAGE VIEW (renders HTML only)
# =================== TIME TABLE VIEW ============================
import re
from collections import defaultdict
from django.db.models import F, Func, Value
from django.shortcuts import render,redirect
from .models import TimetableEntry

# Custom function to remove spaces in queries
class RemoveSpaces(Func):
    function = "REPLACE"
    arity = 3

def newtimetable_view(request):
    entries = TimetableEntry.objects.all()
    course = request.GET.get("course", "").strip()
    year = request.GET.get("year", "").strip()

    if course:
        normalized_course = course.replace(" ", "")
        entries = entries.annotate(
            course_no_space=RemoveSpaces(F("course_code"), Value(" "), Value(""))
        ).filter(course_no_space__icontains=normalized_course)

    if year.isdigit():
        entries = entries.filter(year=int(year))

    slots = [
        ("7–10 AM", 7, 10),
        ("10–1 PM", 10, 13),
        ("1–4 PM", 13, 16),
        ("4–7 PM", 16, 19),
    ]

    entries = list(entries)
    for entry in entries:
        entry.slot = None
        time_match = re.match(r"(\d{1,2})\.\d{1,2}\s*(AM|PM)", entry.time)
        if time_match:
            hour = int(time_match.group(1))
            meridian = time_match.group(2)
            if meridian.upper() == "PM" and hour != 12:
                hour += 12
            elif meridian.upper() == "AM" and hour == 12:
                hour = 0
            for slot_name, start, end in slots:
                if start <= hour < end:
                    entry.slot = slot_name
                    break

    day_order_dict = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5}
    slot_order_dict = {s[0]: i+1 for i, s in enumerate(slots)}

    entries.sort(key=lambda e: (
        day_order_dict.get(e.day, 99),
        slot_order_dict.get(e.slot, 99),
        e.room
    ))

    # Group entries by day
    timetable_by_day = defaultdict(list)
    for e in entries:
        timetable_by_day[e.day].append(e)

    context = {
        "timetable_by_day": dict(timetable_by_day),
        "selected_course": course,
        "selected_year": year,
        "slots": [s[0] for s in slots],
        "courses": TimetableEntry.objects.values_list("course_code", flat=True).distinct()
    }
    return render(request, "new_timetable.html", context)


# 2. API VIEW (returns JSON for infinite scroll + search + filter)
def timetable_api(request):
    search = request.GET.get("search", "").strip()
    year = request.GET.get("year", "").strip()
    page = int(request.GET.get("page", 1))

    # Start with all entries
    qs = TimetableEntry.objects.all()

    # Apply search filter
    if search:
        normalized = search.replace(" ", "")
        qs = qs.annotate(
            course_no_space=RemoveSpaces(F("course_code"), Value(" "), Value(""))
        ).filter(course_no_space__icontains=normalized)

    # Apply year filter
    if year.isdigit():
        qs = qs.filter(year=int(year))

    # Map slot times
    slots = [
        ("7–10 AM", 7, 10),
        ("10–1 PM", 10, 13),
        ("1–4 PM", 13, 16),
        ("4–7 PM", 16, 19),
    ]

    # Assign slot dynamically
    entries = list(qs)
    for entry in entries:
        entry.slot = None
        time_match = re.match(r"(\d{1,2})\.\d{1,2}\s*(AM|PM)", entry.time)
        if time_match:
            hour = int(time_match.group(1))
            meridian = time_match.group(2)
            if meridian.upper() == "PM" and hour != 12:
                hour += 12
            elif meridian.upper() == "AM" and hour == 12:
                hour = 0
            for slot_name, start, end in slots:
                if start <= hour < end:
                    entry.slot = slot_name
                    break

    # Pagination: 20 per page
    paginator = Paginator(entries, 20)
    page_obj = paginator.get_page(page)

    data = [
        {
            "day": e.day,
            "room": e.room,
            "course": e.course_code,
            "year": e.year,
            "slot": e.slot or e.time,
        }
        for e in page_obj
    ]

    return JsonResponse({
        "entries": data,
        "has_more": page_obj.has_next()
    })

from django.shortcuts import render, redirect
from .models import PortfolioMessage

def portifolio(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')

        # Save to database
        PortfolioMessage.objects.create(name=name, email=email, message=message)
        return redirect('portifolio')

    return render(request, 'portifolio.html')

# app_name/views.py
from django.shortcuts import render
from .models import PortfolioMessage

def portfolio_messages(request):
    # Fetch all messages, newest first
    messages = PortfolioMessage.objects.all().order_by('-submitted_at')
    return render(request, 'portfolio_messages.html', {'messages': messages})

