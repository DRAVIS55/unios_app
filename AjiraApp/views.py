import json
import re
import fitz
from django.http import JsonResponse, HttpResponse
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Case, When, IntegerField
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from .models import YouTubeToken  # your token model
from django.utils import timezone
from datetime import timedelta
from .decorators import login_required_custom, admin_required
from .forms import (
    AdminRegistrationForm,

    PoliticsForm,
    MusicForm,
    AdvertisementForm,
    NewsForm,
    MemoForm,
    ReelForm,
    HostelForm,
    PDFUploadForm,
    SignUpForm,
    LoginForm,
    ConfessionForm,
    AdminLoginForm,
    ExamPDFUploadForm,
)
from .models import (
    #ChatMessage,
    #PrivateMessage,
    Religion,
    Politics,
    Music,
    Report,
    Advertisement,
    News,
    Memo,
    Reel,
    Hostel,
    TimetableEntry,
    UserProfile,
    Confession,
)

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import TimetableEntry
from django.db.models import Q


@csrf_exempt
def timetable_api(request):
    """
    Returns timetable entries as a JSON array for given course and optional year.
    GET parameters: ?course=...&year=...
    """
    course = request.GET.get("course", "").strip()
    year = request.GET.get("year", "").strip()

    # Nested function to parse time strings
    def parse_time(raw_time):
        if not raw_time:
            return None, None
        if "→" in raw_time:
            start, end = raw_time.split("→", 1)
            start, end = start.strip(), end.strip()
            if start in end:
                end = end.replace(start, "").strip()
            return start, end
        return raw_time.strip(), None

    if not course:
        return JsonResponse([], safe=False)

    try:
        query = Q(course_code__icontains=course)  # flexible match

        # Include year if valid
        if year:
            try:
                year_int = int(year)
                query &= Q(year=year_int)
            except ValueError:
                pass  # ignore invalid year

        entries = TimetableEntry.objects.filter(query).order_by("day", "time")

        result = []
        for e in entries:
            start, end = parse_time(e.time)
            result.append({
                "day": e.day,
                "start": start,
                "end": end,
                "unit": e.unit_code,
                "venue": e.room
            })

        return JsonResponse(result, safe=False)

    except Exception as ex:
        return JsonResponse({"error": str(ex)}, safe=False)




from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from django.contrib.auth.models import User
from .models import UserProfile
from .forms import SignUpForm, LoginForm

def auth_view(request):
    if request.user.is_authenticated:
        return redirect("portal")

    # Check for passwordless session
    user_id = request.session.get("passwordless_user")
    if user_id:
        try:
            user = User.objects.get(id=user_id)
            profile = UserProfile.objects.get(user=user)
            if profile.passwordless:
                login(request, user)
                return redirect("portal")
        except (User.DoesNotExist, UserProfile.DoesNotExist):
            pass

    mode = request.GET.get("mode", "login")
    signup_form = SignUpForm()
    login_form = LoginForm(request)

    if request.method == "POST":
        # ----------------- SIGNUP -----------------
        if request.POST.get("action") == "signup":
            signup_form = SignUpForm(request.POST)
            if signup_form.is_valid():
                username = signup_form.cleaned_data.get("username")
                email = signup_form.cleaned_data.get("email")

                # Check if username or email exists
                if User.objects.filter(username=username).exists():
                    messages.error(request, f"⚠️ Username '{username}' is already taken.")
                elif User.objects.filter(email=email).exists():
                    messages.error(request, f"⚠️ Email '{email}' is already registered.")
                else:
                    # Create user
                    user = signup_form.save(commit=False)
                    user.set_password(signup_form.cleaned_data["password"])
                    user.save()

                    # Signal will automatically create UserProfile, no manual create
                    login(request, user)
                    messages.success(request, "✅ Signed up and logged in successfully.")
                    return redirect("portal")

        # ----------------- LOGIN -----------------
        elif request.POST.get("action") == "login":
            login_form = LoginForm(request, data=request.POST)
            if login_form.is_valid():
                user = login_form.get_user()
                if user:
                    login(request, user)

                    # Handle passwordless login
                    profile, _ = UserProfile.objects.get_or_create(user=user)
                    if login_form.cleaned_data.get("passwordless"):
                        profile.passwordless = True
                        profile.save()
                        request.session["passwordless_user"] = user.id

                    # Handle remember me
                    if login_form.cleaned_data.get("remember_me"):
                        request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
                    else:
                        request.session.set_expiry(0)  # expires on browser close

                    messages.success(request, f"✅ Welcome back, {user.username}!")
                    return redirect("portal")
                else:
                    messages.error(request, "❌ Invalid username or password.")

    return render(request, "signUpIn.html", {
        "signup_form": signup_form,
        "login_form": login_form,
        "mode": mode,
    })

# ====================== Admin Auth Views ======================
def admin_auth_view(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect("admin_panel")  # adjust to your admin panel route

    form = AdminLoginForm(request, data=request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, "✅ Logged in as admin.")
        return redirect("admin_panel")

    return render(request, "adminLogin.html", {"form": form})
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import user_passes_test


# Restrict view to superusers (admin only)



@admin_required
def manage_users(request):
    if request.method == "POST":
        action = request.POST.get("action")

        # Add new user
        if action == "add_user":
            username = request.POST.get("username")
            email = request.POST.get("email")
            password = request.POST.get("password")
            if User.objects.filter(username=username).exists():
                messages.error(request, f"User {username} already exists.")
            else:
                user = User(username=username, email=email, password=make_password(password))
                user.save()
                messages.success(request, f"User {username} created successfully.")

        # Reset password
        elif action == "reset_password":
            username = request.POST.get("username")
            new_password = request.POST.get("new_password")
            try:
                user = User.objects.get(username=username)
                user.set_password(new_password)
                user.save()
                messages.success(request, f"Password reset for {username}.")
            except User.DoesNotExist:
                messages.error(request, f"User {username} not found.")

        # Delete user
        elif action == "delete_user":
            username = request.POST.get("username")
            try:
                user = User.objects.get(username=username)
                user.delete()
                messages.success(request, f"User {username} deleted.")
            except User.DoesNotExist:
                messages.error(request, f"User {username} not found.")

        return redirect("manage_users")

    # Fetch all users
    users = User.objects.all().order_by("username")
    return render(request, "manage_users.html", {"users": users})


# ====================== log out ======================
def logout_view(request):
    # Clear any custom session values
    request.session.pop("passwordless_user", None)

    # Django logout (clears session and user auth)
    logout(request)

    # Redirect to login page (make sure name matches in urls.py)
    return redirect("auth")

# ====================== Portal & Timetable ======================
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Case, When, IntegerField, F, Func, Value, Q
from django.shortcuts import render
from django.core.cache import cache
from django.db import connection
from django.views.decorators.cache import cache_page
from django.core.paginator import Paginator
import re
import hashlib

# 🔧 Custom function to remove spaces in queries
class RemoveSpaces(Func):
    function = "REPLACE"
    arity = 3

def get_cache_key(*args):
    """Generate a cache key from arguments."""
    key_string = ":".join(str(arg) for arg in args)
    return hashlib.md5(key_string.encode()).hexdigest()

def normalize_slot_cached(raw: str) -> str:
    """
    Optimized slot normalization with caching for common patterns.
    """
    if not raw:
        return ""

    raw = raw.strip()

    # Check cache first (common patterns appear frequently)
    cache_key = f"slot_norm:{hashlib.md5(raw.encode()).hexdigest()[:16]}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # Canonical slots for quick matching
    CANONICAL_SLOTS = [
        "7.00 AM→10.00 AM",
        "10.00 AM→1.00 PM",
        "1.00 PM→4.00 PM",
        "4.00 PM→7.00 PM",
    ]

    # Quick exact match
    if raw in CANONICAL_SLOTS:
        cache.set(cache_key, raw, 86400)  # Cache for 24 hours
        return raw

    # Common OCR fixes (optimized)
    fixes = [
        (r"(?i)(10\.00 AM→1\.00) AM", r"\1 PM"),
        (r"PMPM", "PM"),
        (r"\s+", " "),
        (r"(?i)to|–|-", "→"),
    ]

    text = raw
    for pattern, replacement in fixes:
        text = re.sub(pattern, replacement, text)

    # Regex for time parsing (pre-compiled)
    TIME_PATTERN = re.compile(
        r"(?i)^\s*(\d{1,2})\.(\d{2})\s*(AM|PM)?\s*→\s*(\d{1,2})\.(\d{2})\s*(AM|PM)?\s*$"
    )

    m = TIME_PATTERN.match(text)
    if m:
        start_hour, start_min, start_ampm, end_hour, end_min, end_ampm = m.groups()
        start_ampm = (start_ampm or "AM").upper()
        end_ampm = (end_ampm or "").upper()

        # Infer missing end AM/PM
        if not end_ampm:
            sh = int(start_hour)
            eh = int(end_hour)
            if start_ampm == "AM" and sh == 10 and eh == 1:
                end_ampm = "PM"
            elif eh < sh or (sh < 12 and eh == 12):
                end_ampm = "PM"
            else:
                end_ampm = start_ampm

        result = f"{start_hour}.{start_min} {start_ampm}→{end_hour}.{end_min} {end_ampm}"
        cache.set(cache_key, result, 86400)
        return result

    # Return normalized text
    cache.set(cache_key, text, 3600)
    return text

def portal(request):
    """Optimized portal view with caching and pagination."""
    # Get and validate parameters
    q_course = (request.GET.get("course") or "COSC").strip().upper()[:10]
    q_year = (request.GET.get("year") or "3").strip()
    page = request.GET.get('page', 1)

    # Generate cache key for this query
    query_params = f"{q_course}:{q_year}:{page}"
    cache_key = get_cache_key("portal", query_params)

    # Try to get full response from cache
    cached_response = cache.get(cache_key)
    if cached_response:
        return cached_response

    # ===================================================
    # 📅 Timetable Optimization - SQLite compatible
    # ===================================================
    qs = TimetableEntry.objects.only(
        'course_code', 'time', 'day', 'room', 'year', 'unit_code', 'unit_name'
    )

    # Optimized filtering
    if q_course:
        normalized_course = q_course.replace(" ", "")
        # Django ORM approach for case-insensitive search
        qs = qs.filter(course_code__iregex=r'^{}'.format(re.escape(normalized_course)))

    if q_year.isdigit():
        qs = qs.filter(year=int(q_year))

    # Pre-fetch all and normalize in batch
    entries = list(qs)

    # Batch normalization using list comprehension
    CANONICAL_SLOTS = [
        "7.00 AM→10.00 AM",
        "10.00 AM→1.00 PM",
        "1.00 PM→4.00 PM",
        "4.00 PM→7.00 PM",
    ]
    slot_order = {s: i + 1 for i, s in enumerate(CANONICAL_SLOTS)}
    day_order = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5}

    # Apply normalization
    for entry in entries:
        if entry.time:
            entry.time = normalize_slot_cached(entry.time)

    # Sort with key function outside loop
    def get_sort_key(entry):
        return (
            day_order.get(entry.day, 99),
            slot_order.get(entry.time, 99),
            entry.room or ""
        )

    sorted_entries = sorted(entries, key=get_sort_key)

    # Pagination
    paginator = Paginator(sorted_entries, 50)  # 50 items per page
    try:
        timetable_page = paginator.page(page)
    except:
        timetable_page = paginator.page(1)

    # ===================================================
    # 📢 Ads Optimization (with caching)
    # ===================================================
    ads_cache_key = "portal:ads:all"
    ads_data = cache.get(ads_cache_key)

    if not ads_data:
        # Use correct field names from your Advertisement model
        ads = list(Advertisement.objects.filter(active=True).only(
            'id', 'title', 'image', 'link', 'description'  # Changed 'url' to 'link'
        )[:12])

        # Split ads
        mid = len(ads) // 2 + len(ads) % 2
        ads_left = ads[:mid]
        ads_right = ads[mid:]

        ads_data = {
            'ads_left': ads_left,
            'ads_right': ads_right,
            'ads_inline': []
        }
        cache.set(ads_cache_key, ads_data, 600)  # 10 minutes
    else:
        ads_left = ads_data['ads_left']
        ads_right = ads_data['ads_right']

    # Inline ad - user-specific but cached
    user_id = request.user.id if request.user.is_authenticated else 0
    inline_ad_key = f"portal:inline_ad:{user_id}"

    inline_ad = cache.get(inline_ad_key)
    if not inline_ad:
        inline_ad = Advertisement.objects.filter(active=True).order_by('?').first()
        if inline_ad:
            cache.set(inline_ad_key, inline_ad, 300)  # 5 minutes per user

    ads_inline = [inline_ad] if inline_ad else []

    # ===================================================
    # 📰 News & Memos (cached)
    # ===================================================
    news_cache_key = "portal:news:latest"
    news_memos = cache.get(news_cache_key)

    if not news_memos:
        news_list = list(News.objects.all().only(
            'id', 'title', 'media', 'created_at'
        ).order_by("-created_at")[:2])

        memos = list(Memo.objects.all().only(
            'id', 'title', 'file', 'created_at'
        ).order_by("-created_at")[:2])

        news_memos = {'news': news_list, 'memos': memos}
        cache.set(news_cache_key, news_memos, 1800)  # 30 minutes
    else:
        news_list = news_memos['news']
        memos = news_memos['memos']

    # ===================================================
    # 🎥 Reels (cached with uniqueness)
    # ===================================================
    reels_cache_key = "portal:reels:unique"
    unique_reels = cache.get(reels_cache_key)

    if not unique_reels:
        reels_qs = Reel.objects.filter(video__isnull=False).only(
            'id', 'title', 'video', 'created_at'
        ).order_by("-created_at")[:20]

        seen_videos = set()
        unique_reels = []
        for reel in reels_qs:
            if reel.video and reel.video.name not in seen_videos:
                unique_reels.append(reel)
                seen_videos.add(reel.video.name)
            if len(unique_reels) >= 10:
                break

        cache.set(reels_cache_key, unique_reels, 3600)  # 1 hour

    # ===================================================
    # 🏠 Hostels (cached)
    # ===================================================
    hostels_cache_key = "portal:hostels:all"
    hostels = cache.get(hostels_cache_key)

    if not hostels:
        hostels = list(Hostel.objects.all().only(
            'id', 'name', 'description'
        )[:2])
        cache.set(hostels_cache_key, hostels, 3600)

    # ===================================================
    # 📚 Courses & Years (cached aggressively)
    # ===================================================
    courses_cache_key = "portal:courses:prefixes"
    prefixes_data = cache.get(courses_cache_key)

    if not prefixes_data:
        # Use Django ORM instead of raw SQL for compatibility
        codes = TimetableEntry.objects.exclude(
            course_code__isnull=True
        ).exclude(
            course_code__exact=''
        ).values_list('course_code', flat=True).distinct()

        prefixes = set()
        for code in codes:
            if code:
                # Extract prefix (remove trailing numbers)
                prefix = re.sub(r'\d+$', '', code.upper())
                if prefix:
                    prefixes.add(prefix)

        prefixes_data = sorted(prefixes)
        cache.set(courses_cache_key, prefixes_data, 86400)  # 24 hours

    years = ["1", "2", "3", "4", "5", "6"]

    # ===================================================
    # 🎯 Build Context
    # ===================================================
    context = {
        "timetable_entries": timetable_page,
        "courses": prefixes_data,
        "selected_course": q_course,
        "selected_year": q_year,
        "ads_left": ads_left,
        "ads_right": ads_right,
        "ads_inline": ads_inline,
        "news_list": news_list,
        "memos": memos,
        "reels": unique_reels,
        "hostels": hostels,
        "slots": CANONICAL_SLOTS,
        "years": years,
        "page_obj": timetable_page,
        "is_paginated": timetable_page.has_other_pages(),
    }

    # Render the response
    response = render(request, "chukaPortal.html", context)

    # Cache the rendered response
    cache.set(cache_key, response, 300)  # 5 minutes

    return response

def homepage(request):
    return render(request, "homepage.html")



@login_required_custom
def timetable_view(request):
    return portal(request)


#=================displayer in portal===================#
SECTION_MODELS = {
    "news": News,
    "hostels": Hostel,
    "reels": Reel,
    "memos": Memo,
    "music": Music,
    "ads": Advertisement,
}

def displayer(request, section):
    context = {"section": section}
    Model = SECTION_MODELS.get(section)

    if Model:
        if section == "ads":
            context["items"] = Model.objects.filter(active=True).order_by("-created_at")
        else:
            context["items"] = Model.objects.all().order_by("-created_at")
    else:
        context["items"] = []

    return render(request, "displayer.html", context)
import re
import fitz  # PyMuPDF
from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib import messages
from .forms import PDFUploadForm
from .models import TimetableEntry
# use your existing login decorator
from .decorators import login_required_custom

DAY_NAMES = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"]


# =================== helpers ==================
def _group_words_by_lines(words, y_tol=4.0):
    """Group words by their y coordinate into visual lines."""
    if not words:
        return []
    words = sorted(words, key=lambda w: (round(w[1], 1), w[0]))
    lines, current = [], [words[0]]
    current_y = words[0][1]
    for w in words[1:]:
        if abs(w[1] - current_y) <= y_tol:
            current.append(w)
        else:
            lines.append(sorted(current, key=lambda t: t[0]))
            current = [w]
            current_y = w[1]
    lines.append(sorted(current, key=lambda t: t[0]))
    return lines


def _line_text(line_words):
    return " ".join(w[4] for w in line_words).strip()


def _build_columns_from_header(line_words):
    """
    Identify ROOM + 4 timeslot columns by matching full time-range patterns
    in the header text (robust to token splits and to en-dash).
    Returns (col_ranges, time_labels) where col_ranges is a list of 5 (x0,x1)
    and time_labels is a list of 4 strings.
    """
    ws = sorted(line_words, key=lambda w: w[0])

    # find "ROOM"
    room_x = None
    for w in ws:
        if "ROOM" in w[4].upper():
            room_x = w[0]
            break
    if room_x is None:
        return None, None

    # join header words into a single string and map char offsets -> words
    header_text = " ".join(w[4] for w in ws)
    offsets = []
    pos = 0
    for w in ws:
        offsets.append(pos)
        pos += len(w[4]) + 1  # +1 for the joined space

    # pattern covers "→", "-" and en-dash (–)
    time_pattern = re.compile(
        r"\d{1,2}[:\.]\d{2}\s*(?:AM|PM)?\s*(?:[→\-\u2013])\s*\d{1,2}[:\.]\d{2}\s*(?:AM|PM)?",
        re.IGNORECASE,
    )

    matches = []
    for m in time_pattern.finditer(header_text):
        start_char = m.start()
        # find the word index corresponding to match start
        j = 0
        for idx in range(len(offsets)):
            if offsets[idx] <= start_char:
                j = idx
            else:
                break
        start_x = ws[j][0]
        label = m.group(0).strip()
        matches.append((start_x, label))

    # fallback: if we didn't find 4 time-ranges, fall back to numeric tokens
    if len(matches) < 4:
        starts = [w[0] for w in ws if re.match(r"\d{1,2}[:\.]\d{2}", w[4])]
        starts = sorted(starts)
        if len(starts) < 4:
            return None, None
        matches = [(s, "") for s in starts[:4]]

    # sort by x and take first 4
    matches = sorted(matches, key=lambda t: t[0])[:4]
    time_starts = [m[0] for m in matches]
    time_labels = [m[1] for m in matches]

    col_starts = sorted([room_x] + time_starts)
    col_ranges = []
    for i, x_start in enumerate(col_starts):
        if i < len(col_starts) - 1:
            x_end = (col_starts[i] + col_starts[i + 1]) / 2.0
        else:
            x_end = max(w[2] for w in ws) + 50.0
        col_ranges.append((x_start - 2.0, x_end))

    # if any time label is empty, build it from the header words that fall inside the range
    if not all(time_labels):
        labels = []
        for c in range(1, 5):
            x0, x1 = col_ranges[c]
            words_in_cell = [w[4] for w in ws if x0 <= w[0] < x1]
            labels.append(" ".join(words_in_cell).strip())
        time_labels = labels

    return col_ranges, time_labels


def _cells_from_row(line_words, col_ranges):
    """Split a line into 5 cells (room + 4 slots)."""
    ws = sorted(line_words, key=lambda w: w[0])
    cells = []
    for x0, x1 in col_ranges:
        words_in_cell = [w[4] for w in ws if x0 <= w[0] < x1]
        cells.append(" ".join(words_in_cell).strip())
    return cells


def _normalize_day(text):
    """Return capitalized day name if the line contains a weekday label."""
    t = text.strip().upper()
    for d in DAY_NAMES:
        if d in t:
            return d.capitalize()
    return None


def _extract_course_info(unit_text: str):
    """Extract (course_code, year) from unit text. Robust to parentheses and variants."""
    if not unit_text:
        return "", None
    # take the first piece before '/', '&', ',', 'and'
    first_piece = re.split(r"\s*(?:/|&|,|\band\b)\s*", unit_text, flags=re.IGNORECASE)[0]
    cleaned = re.sub(r"[()\.\s]+", "", first_piece)  # remove parentheses, dots & spaces

    m = re.search(r"([A-Za-z]{2,})[-_ ]*(\d{3,4})", cleaned, flags=re.IGNORECASE)
    if not m:
        m = re.search(r"([A-Za-z]{2,})(\d{3,4})", cleaned, flags=re.IGNORECASE)
    if not m:
        return "", None

    letters = m.group(1)
    digits_all = m.group(2)
    last3 = digits_all[-3:]
    course_code = (letters + last3).lower()
    year = int(last3[0]) if last3 and last3[0].isdigit() else None
    return course_code, year


# =================== main parse ==================
def parse_timetable(pdf_file):
    """Parse timetable PDF into TimetableEntry objects (unsaved)."""
    try:
        pdf_file.seek(0)
    except Exception:
        pass

    doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
    entries = []
    current_day, col_ranges, time_labels = None, None, None

    for page in doc:
        words = page.get_text("words")
        lines = _group_words_by_lines(words, y_tol=4.0)

        for line_words in lines:
            text = _line_text(line_words)

            # Detect day headers
            nd = _normalize_day(text)
            if nd:
                current_day, col_ranges, time_labels = nd, None, None
                continue

            # Detect table headers
            if "ROOM" in text.upper():
                cr, tl = _build_columns_from_header(line_words)
                if cr and tl and len(cr) == 5 and len(tl) >= 4:
                    col_ranges, time_labels = cr, tl[:4]
                else:
                    col_ranges, time_labels = None, None
                continue

            if not current_day or not col_ranges:
                continue

            # Split into cells (room + 4 timeslots)
            room, s1, s2, s3, s4 = _cells_from_row(line_words, col_ranges)
            if not room or len(room) < 2:
                continue

            for i, cell in enumerate([s1, s2, s3, s4]):
                cell = cell.strip()
                if not cell:
                    continue
                course_code, year = _extract_course_info(cell)
                if not course_code:
                    continue
                entries.append(
                    TimetableEntry(
                        course_code=course_code,
                        unit_code=cell,
                        unit_name="",
                        year=year,
                        day=current_day,
                        time=time_labels[i],
                        room=room,
                    )
                )
    return entries


# ====================== PDF Upload & Parsing ======================
@login_required_custom
def upload_timetable(request):
    if request.method == "POST":
        form = PDFUploadForm(request.POST, request.FILES)
        if form.is_valid():
            pdf = form.cleaned_data.get("timetable_pdf")
            if not pdf:
                messages.error(request, "No PDF file was uploaded.")
                return redirect("upload_timetable")

            try:
                entries = parse_timetable(pdf)
            except Exception as e:
                messages.error(request, f"Failed to parse PDF: {e}")
                return redirect("upload_timetable")

            if not entries:
                messages.warning(request, "No valid timetable entries found in the PDF.")
                return redirect("timetable")

            with transaction.atomic():
                TimetableEntry.objects.all().delete()
                TimetableEntry.objects.bulk_create(entries, batch_size=500)

            messages.success(request, f"✅ Uploaded {len(entries)} entries (replaced previous timetable).")
            return redirect("timetable")
        else:
            messages.error(request, "Invalid form. Please upload a valid PDF.")
    else:
        form = PDFUploadForm()
    return render(request, "upload.html", {"form": form})

import re
import fitz  # PyMuPDF
from collections import OrderedDict

from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib import messages

from .forms import ExamPDFUploadForm
from .models import ExamEntries
from .decorators import login_required_custom


EXAM_DAY_NAMES = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"]


# =================== helpers ==================

def _group_exam_words_by_lines(words, y_tol=4.0):
    """Group words into lines based on y coordinate tolerance."""
    if not words:
        return []
    words = sorted(words, key=lambda w: (round(w[1], 1), w[0]))
    lines, current = [], [words[0]]
    current_y = words[0][1]
    for w in words[1:]:
        if abs(w[1] - current_y) <= y_tol:
            current.append(w)
        else:
            lines.append(sorted(current, key=lambda t: t[0]))
            current = [w]
            current_y = w[1]
    lines.append(sorted(current, key=lambda t: t[0]))
    return lines


def _exam_line_text(line_words):
    """Join words into one line of text."""
    return " ".join(w[4] for w in line_words).strip()


def _normalize_exam_day(text):
    """Detect headers like 'MONDAY 25/08/2025' → return as 'Monday 25/08/2025'"""
    t = text.strip().upper()
    for d in EXAM_DAY_NAMES:
        if d in t:
            # preserve the full header (e.g. "MONDAY 25/08/2025") but title-case it
            return text.title()
    return None


def _build_exam_columns(line_words):
    """
    Identify ROOM + 3 slots by header tokens (attempt to detect 8:30, 11:30, 2:30).
    If detection fails, fall back to equal-width 4-column split.
    Returns (col_ranges, labels) where col_ranges is list of 4 (x0,x1).
    """
    ws = sorted(line_words, key=lambda w: w[0])
    if not ws:
        return None, None

    # Try to find the x position of the word "ROOM"
    room_x = None
    for w in ws:
        if "ROOM" in w[4].upper():
            room_x = w[0]
            break

    # Try to find approximate x starts for timeslots by locating typical time tokens
    time_pattern = re.compile(r"(8[:\.]?30|11[:\.]?30|2[:\.]?30|14[:\.]?30)", re.IGNORECASE)
    starts = [w[0] for w in ws if time_pattern.search(w[4])]
    starts = sorted(set(starts))

    if room_x and len(starts) >= 3:
        col_starts = [room_x] + starts[:3]
        col_ranges = []
        for i, x_start in enumerate(col_starts):
            if i < len(col_starts) - 1:
                x_end = (col_starts[i] + col_starts[i + 1]) / 2.0
            else:
                x_end = max(w[2] for w in ws) + 50.0
            col_ranges.append((x_start - 2.0, x_end))
    else:
        # fallback: equal-width 4 columns across the available width
        x_min = min(w[0] for w in ws)
        x_max = max(w[2] for w in ws)
        step = (x_max - x_min) / 4.0
        col_ranges = [(x_min + i * step, x_min + (i + 1) * step) for i in range(4)]

    labels = [
        "8:30 AM → 10:30 AM",
        "11:30 AM → 1:30 PM",
        "2:30 PM → 4:30 PM",
    ]

    return col_ranges, labels


def _cells_from_exam_row(line_words, col_ranges):
    """
    Split a line into 4 cells (room + 3 slots).
    Uses overlap-based inclusion: a word is considered inside a column if its box overlaps the column range.
    This is more robust than checking only the word x origin.
    """
    ws = sorted(line_words, key=lambda w: w[0])  # already left->right
    cells = []
    for x0, x1 in col_ranges:
        # include token if its box overlaps the column interval (w[0], w[2])
        words_in_cell = [w[4] for w in ws if not (w[2] <= x0 or w[0] >= x1)]
        # join preserving left-to-right order, collapse multiple spaces
        cell_text = " ".join(words_in_cell).strip()
        cell_text = re.sub(r"\s+", " ", cell_text)
        cells.append(cell_text)
    return cells


def _extract_exam_courses(unit_text: str):
    """
    Extract multiple courses from a cell preserving order.

    Strategy:
    1. Split the cell by top-level separators (commas/semicolon/newline).
    2. For each token, split by slashes (/) to handle things like 'ECON 100/BPLM 101' or 'ECON 301/306'.
       - If a slash-part has letters + digits, add it.
       - If a slash-part has only digits, reuse the last seen letters in that token to form the code (ECON 301/306 -> ECON306).
    3. As a robust fallback we also try to find letter+digits patterns using a regex finditer,
       in case separators are missing or unusual.

    Returns list of tuples: (course_code_lower, year_int_or_None, raw_display_text)
    """
    if not unit_text:
        return []

    results = []
    # first-level split by common separators preserving order
    top_parts = re.split(r"[,\n;]+", unit_text)
    for part in top_parts:
        part = part.strip()
        if not part:
            continue

        # handle slash-subparts (ECON 100/BPLM 101 or ECON 301/306)
        subparts = re.split(r"[\/&]+", part)
        last_letters = None
        for sp in subparts:
            sp = sp.strip()
            if not sp:
                continue

            # try to find LETTERS + DIGITS (like 'ECON 100' or 'BPLM 101')
            m = re.search(r"([A-Za-z]{2,})\s*[-_ ]*(\d{3,4})", sp, flags=re.IGNORECASE)
            if m:
                letters = m.group(1)
                digits = m.group(2)
                last_letters = letters
                last3 = digits[-3:]
                course_code = (letters + last3).lower()
                year = int(last3[0]) if last3 and last3[0].isdigit() else None
                results.append((course_code, year, m.group(0).strip()))
                continue

            # If only digits present (e.g. '/306' where previous subpart had 'ECON 301')
            m2 = re.search(r"(\d{3,4})", sp)
            if m2 and last_letters:
                digits = m2.group(1)
                last3 = digits[-3:]
                course_code = (last_letters + last3).lower()
                year = int(last3[0]) if last3 and last3[0].isdigit() else None
                results.append((course_code, year, f"{last_letters} {digits}"))
                continue

            # If the subpart couldn't be parsed above, try a more general finditer fallback
            # (this is conservative; we don't want duplicates)
            # We'll skip here and let the fallback below handle it

    # If we already found tokens by the above logic, return them
    if results:
        return results

    # Fallback: find sequential LETTERS+DIGITS patterns anywhere in the text
    fallback_matches = list(re.finditer(r"([A-Za-z]{2,})\s*[-_ ]*(\d{3,4})", unit_text, flags=re.IGNORECASE))
    if fallback_matches:
        for m in fallback_matches:
            letters = m.group(1)
            digits = m.group(2)
            last3 = digits[-3:]
            course_code = (letters + last3).lower()
            year = int(last3[0]) if last3 and last3[0].isdigit() else None
            results.append((course_code, year, m.group(0).strip()))
    return results


# =================== main parse ==================

def parse_exam_timetable(pdf_file):
    """
    Parse exam timetable PDF into ExamEntries objects (unsaved).
    Handles:
      - header detection (day / ROOM row)
      - column detection (3 timeslots + room)
      - multi-line room rows: continuation lines that have empty room cell are merged
      - robust token extraction inside cells with slashes, commas, and 'ECON 301/306' style tokens
    """
    try:
        pdf_file.seek(0)
    except Exception:
        pass

    doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
    entries = []

    current_day = None
    col_ranges = None
    time_labels = None

    # State for multi-line room aggregation
    current_room = None
    current_slots = None  # list of strings [slot1_text, slot2_text, slot3_text]

    def _flush_room():
        """Flush the aggregated current_room + current_slots into entries list."""
        nonlocal entries, current_room, current_slots, current_day, time_labels
        if not current_room or not current_slots:
            current_room, current_slots = None, None
            return

        # fallback labels if missing
        labels = time_labels or [
            "8:30 AM → 10:30 AM",
            "11:30 AM → 1:30 PM",
            "2:30 PM → 4:30 PM",
        ]

        for i, cell_text in enumerate(current_slots):
            label = labels[i] if i < len(labels) else labels[0]
            for course_code, year, raw in _extract_exam_courses(cell_text):
                entries.append(
                    ExamEntries(
                        course_code=course_code,
                        unit_code=raw,
                        unit_name="",
                        year=year,
                        day=current_day,
                        time=label,
                        room=current_room,
                    )
                )
        current_room, current_slots = None, None

    for page in doc:
        words = page.get_text("words")
        lines = _group_exam_words_by_lines(words, y_tol=4.0)

        for line_words in lines:
            text = _exam_line_text(line_words)

            # Detect day header (e.g. MONDAY 25/08/2025)
            nd = _normalize_exam_day(text)
            if nd:
                # flush any pending room before switching day
                _flush_room()
                current_day, col_ranges, time_labels = nd, None, None
                continue

            # Detect "ROOM" header row which indicates column positions
            if "ROOM" in text.upper():
                _flush_room()
                cr, tl = _build_exam_columns(line_words)
                if cr and tl and len(cr) == 4 and len(tl) == 3:
                    col_ranges, time_labels = cr, tl
                else:
                    col_ranges, time_labels = None, None
                continue

            # need a detected day and column ranges to parse rows
            if not current_day or not col_ranges:
                continue

            # split current line into cell texts
            cells = _cells_from_exam_row(line_words, col_ranges)
            if len(cells) < 4:
                continue

            room_cell, s1, s2, s3 = cells[:4]
            room_cell_clean = room_cell.strip()

            if room_cell_clean:
                # new room begins — flush previous aggregated room
                _flush_room()
                current_room = room_cell_clean
                # initialize current slots with the first line values
                current_slots = [s1 or "", s2 or "", s3 or ""]
            else:
                # continuation line for the previous room — append the slot texts
                if current_room and current_slots:
                    # append with a single space to preserve separation; cell texts already collapsed
                    if s1:
                        current_slots[0] = (current_slots[0] + " " + s1).strip()
                    if s2:
                        current_slots[1] = (current_slots[1] + " " + s2).strip()
                    if s3:
                        current_slots[2] = (current_slots[2] + " " + s3).strip()
                else:
                    # no current room to attach to — skip (or optionally handle as malformed row)
                    continue

        # end of page: flush any pending room aggregation
        _flush_room()

    # done iterating pages
    return entries


# =================== views ==================

def uploadExam_timetable(request):
    if request.method == "POST":
        form = ExamPDFUploadForm(request.POST, request.FILES)
        if form.is_valid():
            pdf = form.cleaned_data.get("Examtimetable_pdf")
            if not pdf:
                messages.error(request, "No PDF file was uploaded.")
                return redirect("uploadexam_timetable")

            try:
                entries = parse_exam_timetable(pdf)
            except Exception as e:
                messages.error(request, f"Failed to parse PDF: {e}")
                return redirect("uploadexam_timetable")

            if not entries:
                messages.warning(request, "No valid exam entries found in the PDF.")
                return redirect("exam_timetable")

            with transaction.atomic():
                ExamEntries.objects.all().delete()
                ExamEntries.objects.bulk_create(entries, batch_size=500)

            messages.success(request, f"✅ Uploaded {len(entries)} exam entries (replaced previous exam timetable).")
            return redirect("exam_timetable")
        else:
            messages.error(request, "Invalid form. Please upload a valid PDF.")
    else:
        form = ExamPDFUploadForm()
    return render(request, "upload.html", {"form": form})

from django.shortcuts import render
from datetime import datetime
from collections import OrderedDict
from .models import ExamEntries

def exam_timetable(request):
    # Get all exam entries
    entries = ExamEntries.objects.all()

    # Define time slots
    slots = ["8:30 AM → 10:30 AM", "11:30 AM → 1:30 PM", "2:30 PM → 4:30 PM"]

    # Sort entries properly by date and time
    def parse_date(date_str):
        """Parse date string to datetime object"""
        if not date_str:
            return None

        # Common date formats
        date_formats = [
            '%Y-%m-%d',      # 2024-03-15
            '%d/%m/%Y',      # 15/03/2024
            '%d-%m-%Y',      # 15-03-2024
            '%m/%d/%Y',      # 03/15/2024
            '%d %b %Y',      # 15 Mar 2024
            '%d %B %Y',      # 15 March 2024
            '%b %d, %Y',     # Mar 15, 2024
            '%B %d, %Y',     # March 15, 2024
        ]

        for fmt in date_formats:
            try:
                return datetime.strptime(str(date_str).strip(), fmt)
            except ValueError:
                continue

        return None

    def get_time_value(time_str):
        """Convert time string to sortable value"""
        if not time_str:
            return 0

        try:
            # Handle AM/PM format
            if 'AM' in time_str.upper() or 'PM' in time_str.upper():
                time_obj = datetime.strptime(time_str, '%I:%M %p')
                return time_obj.hour * 60 + time_obj.minute
            # Handle 24-hour format
            elif ':' in time_str:
                hour, minute = map(int, time_str.split(':'))
                return hour * 60 + minute
        except:
            pass

        return 0

    # First, group by date to ensure proper date sorting
    entries_by_date = OrderedDict()

    for entry in entries:
        # Get date information
        exam_date = parse_date(entry.exam_date) if hasattr(entry, 'exam_date') else None
        date_key = exam_date.strftime('%Y-%m-%d') if exam_date else "No Date"

        if date_key not in entries_by_date:
            entries_by_date[date_key] = {
                'date_obj': exam_date,
                'date_str': exam_date.strftime('%d %b %Y') if exam_date else "No Date",
                'timestamp': int(exam_date.timestamp() * 1000) if exam_date else 0,
                'entries': []
            }

        entries_by_date[date_key]['entries'].append(entry)

    # Sort dates chronologically
    sorted_dates = sorted(entries_by_date.items(),
                         key=lambda x: x[1]['date_obj'] if x[1]['date_obj'] else datetime.max)

    # Build timetable structure
    timetable = []
    for date_key, date_info in sorted_dates:
        # Get entries for this date and sort by time, then room
        date_entries = sorted(date_info['entries'],
                             key=lambda e: (get_time_value(e.time), str(e.room or "")))

        # Group by day (if we have day field)
        days_in_date = OrderedDict()
        for entry in date_entries:
            day_str = entry.day if hasattr(entry, 'day') and entry.day else "Exams"

            if day_str not in days_in_date:
                days_in_date[day_str] = {
                    'day': f"{day_str}",
                    'date': date_info['date_str'],
                    'timestamp': date_info['timestamp'],
                    'exam_count': 0,
                    'rooms': OrderedDict()
                }

            # Group by room
            room_str = entry.room if entry.room else "TBA"
            time_str = entry.time if entry.time else slots[0]  # Default to first slot

            if room_str not in days_in_date[day_str]['rooms']:
                days_in_date[day_str]['rooms'][room_str] = {slot: [] for slot in slots}

            # Match time to slot
            matched_slot = slots[0]  # Default
            time_lower = str(time_str).lower()
            for slot in slots:
                if any(x in time_lower for x in ['8:30', '830', '8.30']):
                    matched_slot = slots[0]
                    break
                elif any(x in time_lower for x in ['11:30', '1130', '11.30']):
                    matched_slot = slots[1]
                    break
                elif any(x in time_lower for x in ['2:30', '1430', '14:30', '2.30']):
                    matched_slot = slots[2]
                    break
                elif slot in time_str:
                    matched_slot = slot
                    break

            days_in_date[day_str]['rooms'][room_str][matched_slot].append(entry)
            days_in_date[day_str]['exam_count'] += 1

        # Convert to list format for template
        for day_data in days_in_date.values():
            room_list = []
            for room_name, slot_map in day_data['rooms'].items():
                slot_cells = []
                for slot in slots:
                    slot_cells.append({
                        "label": slot,
                        "entries": slot_map.get(slot, [])
                    })
                room_list.append({
                    "room": room_name,
                    "slot_cells": slot_cells
                })

            timetable.append({
                "day": day_data['day'],
                "date": day_data['date'],
                "timestamp": day_data['timestamp'],
                "rooms": room_list,
                "exam_count": day_data['exam_count']
            })

    # Calculate statistics
    total_exams = sum(day['exam_count'] for day in timetable)
    total_days = len(timetable)

    # Find next exam date
    now = datetime.now()
    next_exam_date = None
    for day in timetable:
        if day['timestamp'] > now.timestamp() * 1000:
            next_exam_date = day['date']
            break

    context = {
        "timetable": timetable,
        "slots": slots,
        "total_exams": total_exams,
        "total_days": total_days,
        "next_exam_date": next_exam_date,
    }

    return render(request, "exam_timetable.html", context)


#===================TIME TABLE VIEW============================
import re
from django.db.models import F, Func, Value
from django.shortcuts import render
from .models import TimetableEntry

# Custom function to remove spaces in queries
class RemoveSpaces(Func):
    function = "REPLACE"
    arity = 3

def timetable_view(request):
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

    # Convert QuerySet to list so we can add dynamic attributes
    entries = list(entries)
    for entry in entries:
        entry.slot = None
        # Parse time string like "7.00 AM→10.00"
        time_match = re.match(r"(\d{1,2})\.\d{1,2}\s*(AM|PM)", entry.time)
        if time_match:
            hour = int(time_match.group(1))
            meridian = time_match.group(2)
            if meridian.upper() == "PM" and hour != 12:
                hour += 12
            elif meridian.upper() == "AM" and hour == 12:
                hour = 0
            # Assign slot
            for slot_name, start, end in slots:
                if start <= hour < end:
                    entry.slot = slot_name
                    break

    # Sort entries by day, slot, room
    day_order_dict = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5}
    slot_order_dict = {s[0]: i+1 for i, s in enumerate(slots)}

    entries.sort(key=lambda e: (
        day_order_dict.get(e.day, 99),
        slot_order_dict.get(e.slot, 99),
        e.room
    ))

    context = {
        "timetable_entries": entries,
        "selected_course": course,
        "selected_year": year,
        "slots": [s[0] for s in slots],
        "courses": TimetableEntry.objects.values_list("course_code", flat=True).distinct()
    }

    return render(request, "timetable.html", context)



# ======================= delete view =====================
def delete_timetable(request):
    if request.method == "POST":
        with transaction.atomic():
            TimetableEntry.objects.all().delete()
        messages.success(request, "✅ All timetable entries have been deleted.")
        return redirect("upload_timetable")
    return render(request, "delete_timetable.html")




# ====================== Chat, Confession, Displayer ======================
from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import ConfessionForm
from .models import Confession
from django.core.files.storage import default_storage
from django.conf import settings

def confession(request):
    if request.method == "POST":
        form = ConfessionForm(request.POST, request.FILES)
        if form.is_valid():
            confession_instance = form.save()

            # Handle image resizing if needed (you can add Pillow for this)
            if confession_instance.image:
                # Optional: Add image processing here
                pass

            messages.success(request, "Confession sent successfully!")
            return redirect('confession-board')
        else:
            messages.error(request, "Failed to send confession. Please check your input.")
    else:
        form = ConfessionForm()

    all_confessions = Confession.objects.all().order_by("-created_at")

    context = {
        'form': form,
        'confessions': all_confessions,
    }
    return render(request, "confession.html", context)


from django.contrib import messages

def submit_entries(request):
    if request.method == 'POST':
        # Handle deletion
        if 'delete_religion' in request.POST:
            rid = request.POST.get('delete_religion')
            Religion.objects.filter(id=rid).delete()
            messages.success(request, "Religion entry deleted successfully!")
            return redirect('submit_entries')

        if 'delete_politics' in request.POST:
            pid = request.POST.get('delete_politics')
            Politics.objects.filter(id=pid).delete()
            messages.success(request, "Politics entry deleted successfully!")
            return redirect('submit_entries')

        # Handle addition
        religion_form = ReligionForm(request.POST, request.FILES, prefix='religion')
        politics_form = PoliticsForm(request.POST, request.FILES, prefix='politics')

        if religion_form.is_valid():
            religion_form.save()
            messages.success(request, "Religion entry added successfully!")
            return redirect('submit_entries')

        if politics_form.is_valid():
            politics_form.save()
            messages.success(request, "Politics entry added successfully!")
            return redirect('submit_entries')
    else:
        religion_form = ReligionForm(prefix='religion')
        politics_form = PoliticsForm(prefix='politics')

    context = {
        'religion_form': religion_form,
        'politics_form': politics_form,
        'religion_entries': Religion.objects.all(),
        'politics_entries': Politics.objects.all(),
    }
    return render(request, 'submit_entries.html', context)

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from collections import defaultdict
from .models import ClassSchedule


def index(request):
    # ✅ Local fallback choices (avoid AttributeError)
    DAY_CHOICES = [
        ("MON", "Monday"),
        ("TUE", "Tuesday"),
        ("WED", "Wednesday"),
        ("THU", "Thursday"),
        ("FRI", "Friday"),
        ("SAT", "Saturday"),
        ("SUN", "Sunday"),
    ]
    TIMESLOT_CHOICES = [
        ("8-10", "08:00 – 10:00"),
        ("10-12", "10:00 – 12:00"),
        ("12-2", "12:00 – 02:00"),
        ("2-4", "02:00 – 04:00"),
        ("4-6", "04:00 – 06:00"),
    ]
    WEEK_OPTION_CHOICES = [
        ("this_week", "This Week"),
        ("next_week", "Next Week"),
    ]

    # Order helpers for sorting
    day_order = {k: i for i, (k, _) in enumerate(DAY_CHOICES)}
    timeslot_order = {k: i for i, (k, _) in enumerate(TIMESLOT_CHOICES)}

    # Clean expired schedules
    ClassSchedule.cleanup_expired()

    if request.method == "POST":
        action = request.POST.get("action")

        # --- Add Schedule ---
        if action == "add_session":
            status = request.POST.get("class_type")
            course_code = request.POST.get("course_code")
            course_name = request.POST.get("course_name", "")
            venue = request.POST.get("venue")
            timeslot = request.POST.get("timeslot")
            weekday = request.POST.get("day")  # e.g. "MON"
            week_option = request.POST.get("week_option")

            if not (status and course_code and venue and timeslot and weekday and week_option):
                messages.error(request, "All fields are required.")
                return redirect(reverse("index"))

            existing = ClassSchedule.objects.filter(
                day=weekday,
                week_option=week_option,
                venue=venue,
                timeslot=timeslot,
            ).first()

            if existing:
                existing.course_code = course_code
                existing.course_name = course_name
                existing.status = status
                existing.save()
                messages.success(request, f"Schedule updated for {course_code}.")
            else:
                ClassSchedule.objects.create(
                    status=status,
                    course_code=course_code,
                    course_name=course_name,
                    venue=venue,
                    timeslot=timeslot,
                    day=weekday,
                    week_option=week_option,
                )
                messages.success(request, "Schedule added successfully.")

            return redirect(reverse("index"))

        # --- Change Venue ---
        elif action == "change_venue":
            schedule_id = request.POST.get("schedule_id")
            new_venue = request.POST.get("new_venue")

            sched = get_object_or_404(ClassSchedule, pk=schedule_id)
            sched.previous_venue = sched.venue
            sched.venue = new_venue
            sched.status = "CHANGED"
            sched.save()

            messages.success(request, f"Venue changed to {new_venue}.")
            return redirect(reverse("index"))

        # --- Mark as Fixed ---
        elif action == "fix_class":
            schedule_id = request.POST.get("schedule_id")
            sched = get_object_or_404(ClassSchedule, pk=schedule_id)
            sched.status = "FIXED"
            sched.save()

            messages.success(request, f"{sched.course_code} marked as FIXED.")
            return redirect(reverse("index"))

    # Fetch schedules
    bounced = ClassSchedule.objects.filter(status="BOUNCED")
    changed = ClassSchedule.objects.filter(status="CHANGED")
    fixed = ClassSchedule.objects.filter(status="FIXED")

    # ---------------------------
    # Compute free venues grouped by day+timeslot+week
    # ---------------------------
    grouped_slots = defaultdict(set)
    all_venues = list(ClassSchedule.objects.values_list("venue", flat=True).distinct())

    for b in bounced:
        occupied = list(ClassSchedule.objects.filter(
            day=b.day,
            timeslot=b.timeslot,
            week_option=b.week_option
        ).values_list("venue", flat=True))

        free = [v for v in all_venues if v not in occupied]

        # Add bounced venue back as free
        if b.venue not in free:
            free.append(b.venue)

        key = (b.day, b.timeslot, b.week_option)
        for v in free:
            grouped_slots[key].add(v)

    # Convert grouped dict → list for template
    free_slots = []
    for (day, timeslot, week_option), venues in grouped_slots.items():
        free_slots.append({
            "day": dict(DAY_CHOICES).get(day, day),
            "day_key": day,  # needed for sorting
            "timeslot": dict(TIMESLOT_CHOICES).get(timeslot, timeslot),
            "timeslot_key": timeslot,  # needed for sorting
            "week": dict(WEEK_OPTION_CHOICES).get(week_option, week_option),
            "free": sorted(venues),
        })

    # ✅ Sort by day then timeslot
    free_slots.sort(key=lambda x: (
        day_order.get(x["day_key"], 99),
        timeslot_order.get(x["timeslot_key"], 99)
    ))

    context = {
        "bounced": bounced,
        "changed": changed,
        "fixed": fixed,
        "free_slots": free_slots,
    }
    return render(request, "scheduler_index.html", context)
"""
@login_required_custom
def private_contacts_with_preview(request):
    # Returns a list of users who have private messages with the current user,
    # along with the latest message snippet.

    # Get all users that have DMed or received DMs
    sent_to = PrivateMessage.objects.filter(sender=request.user).values_list('recipient', flat=True)
    received_from = PrivateMessage.objects.filter(recipient=request.user).values_list('sender', flat=True)
    user_ids = set(list(sent_to) + list(received_from))

    users = User.objects.filter(id__in=user_ids)

    data = []
    for u in users:
        # Get latest message between current user and this user
        latest_msg = PrivateMessage.objects.filter(
            sender__in=[request.user, u],
            recipient__in=[request.user, u]
        ).order_by('-timestamp').first()

        data.append({
            "username": u.username,
            "latest_message": latest_msg.message[:50] if latest_msg else ""
        })

    return JsonResponse(data, safe=False)
"""

import json
from datetime import timedelta
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Count
from django.db.models.functions import TruncHour
from django.http import JsonResponse
from .models import VisitorLog


def home(request):
    now = timezone.now()
    today = now.date()
    yesterday = today - timedelta(days=1)

    # Today
    today_visitors = VisitorLog.objects.filter(visited_at__date=today)
    unique_today = today_visitors.values("ip_address").distinct().count()
    total_today = today_visitors.count()
    nonunique_today = total_today - unique_today

    # Yesterday
    yest_visitors = VisitorLog.objects.filter(visited_at__date=yesterday)
    unique_yesterday = yest_visitors.values("ip_address").distinct().count()
    total_yesterday = yest_visitors.count()
    nonunique_yesterday = total_yesterday - unique_yesterday

    # All time
    all_visitors = VisitorLog.objects.all()
    total_unique = all_visitors.values("ip_address").distinct().count()
    total_views = all_visitors.count()
    nonunique_all = total_views - total_unique

    # Hourly breakdown (last 24h) – optional future use
    last_24 = VisitorLog.objects.filter(visited_at__gte=now - timedelta(hours=24))
    hourly = (
        last_24.annotate(hour=TruncHour("visited_at"))
        .values("hour")
        .annotate(count=Count("id"))
        .order_by("hour")
    )

    hourly_labels = [h["hour"].strftime("%H:%M") for h in hourly]
    hourly_counts = [h["count"] for h in hourly]

    context = {
        "unique_today": unique_today,
        "nonunique_today": nonunique_today,
        "total_today": total_today,
        "unique_yesterday": unique_yesterday,
        "nonunique_yesterday": nonunique_yesterday,
        "total_yesterday": total_yesterday,
        "total_unique": total_unique,
        "nonunique_all": nonunique_all,
        "total_views": total_views,
        "hourly_labels": json.dumps(hourly_labels),
        "hourly_counts": json.dumps(hourly_counts),
    }
    return render(request, "home.html", context)


def traffic_data(request):
    now = timezone.now()
    today = now.date()
    yesterday = today - timedelta(days=1)

    # Today
    today_visitors = VisitorLog.objects.filter(visited_at__date=today)
    unique_today = today_visitors.values("ip_address").distinct().count()
    total_today = today_visitors.count()
    nonunique_today = total_today - unique_today

    # Yesterday
    yest_visitors = VisitorLog.objects.filter(visited_at__date=yesterday)
    unique_yesterday = yest_visitors.values("ip_address").distinct().count()
    total_yesterday = yest_visitors.count()
    nonunique_yesterday = total_yesterday - unique_yesterday

    # All time
    all_visitors = VisitorLog.objects.all()
    total_unique = all_visitors.values("ip_address").distinct().count()
    total_views = all_visitors.count()
    nonunique_all = total_views - total_unique

    return JsonResponse({
        "unique_today": unique_today,
        "nonunique_today": nonunique_today,
        "total_today": total_today,
        "unique_yesterday": unique_yesterday,
        "nonunique_yesterday": nonunique_yesterday,
        "total_yesterday": total_yesterday,
        "total_unique": total_unique,
        "nonunique_all": nonunique_all,
        "total_views": total_views,
    })

from django.http import HttpResponseServerError, HttpResponseNotFound, HttpResponseForbidden

def custom_error_400(request, exception=None):
    return render(request, 'errors/400.html', status=400)

def custom_error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)

def custom_error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)

def custom_error_500(request, exception=None):
    return render(request, 'errors/500.html', status=500)

def custom_error_503(request, exception=None):
    return render(request, 'errors/503.html', status=503)

