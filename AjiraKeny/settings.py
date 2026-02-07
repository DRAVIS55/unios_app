from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-wiq&9wp5gch(c+mxs^pi44lntqcgj4wz5xx+a_&n^b9+g_801v')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True # Turn off in production

# Update with your PythonAnywhere domain
ALLOWED_HOSTS = []

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'AjiraApp',
    'rest_framework',
    
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    "AjiraApp.middleware.IPVisitorMiddleware",
    'AjiraApp.middleware.OnlineStatusMiddleware',
    'AjiraApp.middleware.CsrfExposeMiddleware',
]

ROOT_URLCONF = 'AjiraKeny.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # Safe absolute path
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'AjiraKeny.wsgi.application'

# Database (SQLite for PythonAnywhere default)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Needed for collectstatic

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Redirect unauthenticated users
LOGIN_URL = "auth"
LOGIN_REDIRECT_URL = "portal"
LOGOUT_REDIRECT_URL = "auth"


# HTTPS and Security settings (optional: only if you have HTTPS enabled)
SECURE_SSL_REDIRECT = False  # Keep False unless you add HTTPS

SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
GOOGLE_OAUTH2_CLIENT_SECRETS_JSON = os.path.join(BASE_DIR, 'credentials/client_secret.json')
GOOGLE_OAUTH2_SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.upload"
]

FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB

# Cache settings (optional, for better performance)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}
# Session settings for persistent sessions
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds
SESSION_EXPIRE_AT_BROWSER_CLOSE = False  # Sessions persist after browser close
SESSION_SAVE_EVERY_REQUEST = True  # Refresh session on each request

# Session security settings
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# If using HTTPS in production:
# SESSION_COOKIE_SECURE = True  # Uncomment for HTTPS

# CSRF settings for API
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False  # Allow JavaScript to access CSRF token
CSRF_COOKIE_SECURE = False  # Set to True in production with HTTPS
CSRF_USE_SESSIONS = False  # Store CSRF token in cookie, not session

# Authentication backend
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
]

# Authentication
LOGIN_URL = '/auth/'
LOGIN_REDIRECT_URL = '/chat/'
LOGOUT_REDIRECT_URL = '/'
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ]
}
ORS_API_KEY = 'eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6IjU2NWMzNTBlYzdiMTRjNmRhNzViMTA0MmEyY2JmNWViIiwiaCI6Im11cm11cjY0In0='
# settings.py - Free mapping configuration
import os

# ======================
# FREE MAPPING SETTINGS
# ======================

# No API keys needed!
MAP_SETTINGS = {
    # OpenStreetMap - Completely free, no API key
    'openstreetmap': {
        'tile_url': 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        'attribution': '© OpenStreetMap contributors',
        'max_zoom': 19,
    },
    
    # OpenTopoMap - Free topographic maps
    'opentopomap': {
        'tile_url': 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
        'attribution': '© OpenStreetMap contributors, SRTM | © OpenTopoMap',
        'max_zoom': 17,
    },
    
    # CartoDB - Free light/dark maps
    'cartodb_light': {
        'tile_url': 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
        'attribution': '© OpenStreetMap contributors, © CartoDB',
        'max_zoom': 20,
    },
    'cartodb_dark': {
        'tile_url': 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        'attribution': '© OpenStreetMap contributors, © CartoDB',
        'max_zoom': 20,
    },
    
    # ESRI World Imagery - Free satellite imagery
    'esri_satellite': {
        'tile_url': 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        'attribution': '© Esri &mdash; Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
        'max_zoom': 19,
    },
    
    # Humanitarian style
    'humanitarian': {
        'tile_url': 'https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png',
        'attribution': '© OpenStreetMap contributors, Tiles style by Humanitarian OpenStreetMap Team',
        'max_zoom': 19,
    },
}

# Free routing services
ROUTING_SERVICES = {
    # OSRM - Open Source Routing Machine (completely free, no API key)
    'osrm': {
        'base_url': 'https://router.project-osrm.org',
        'endpoints': {
            'route': '/route/v1/{profile}/{start_lng},{start_lat};{end_lng},{end_lat}',
            'nearest': '/nearest/v1/{profile}/{lng},{lat}',
        },
        'profiles': ['driving', 'walking', 'cycling'],
        'rate_limit': 1000,  # Very generous limits
    },
    
    # GraphHopper - Free tier (no API key needed for small usage)
    'graphhopper': {
        'base_url': 'https://graphhopper.com/api/1',
        'api_key': '',  # Can be empty for small usage
        'endpoints': {
            'route': '/route',
        },
        'rate_limit': 50,  # Per day
    },
    
    # OpenRouteService - Free tier (no API key for small requests)
    'ors': {
        'base_url': 'https://api.openrouteservice.org/v2',
        'api_key': '',  # Can be empty for testing
        'endpoints': {
            'directions': '/directions/{profile}/geojson',
        },
        'profiles': ['driving-car', 'foot-walking', 'cycling-regular'],
    },
}

# Geocoding services (free)
GEOCODING_SERVICES = {
    # Nominatim (OpenStreetMap) - Completely free
    'nominatim': {
        'base_url': 'https://nominatim.openstreetmap.org',
        'endpoints': {
            'search': '/search',
            'reverse': '/reverse',
        },
        'rate_limit': 1,  # 1 request per second
        'user_agent': 'HostelHub/1.0 (your-email@example.com)',  # Required
    },
    
    # Photon (based on OSM) - Completely free
    'photon': {
        'base_url': 'https://photon.komoot.io',
        'endpoints': {
            'search': '/api',
            'reverse': '/reverse',
        },
        'rate_limit': 4,  # 4 requests per second
    },
}

# Default settings (for Kenya/University)
DEFAULT_MAP_CENTER = {
    'lat': -1.286389,  # University of Nairobi
    'lng': 36.817223,
    'zoom': 15,
}

# Cache settings for free services
MAP_CACHE_DURATION = 24 * 60 * 60  # 24 hours in seconds
ROUTE_CACHE_DURATION = 7 * 24 * 60 * 60  # 7 days in seconds

# Leaflet settings
LEAFLET_CONFIG = {
    'DEFAULT_CENTER': (-1.286389, 36.817223),
    'DEFAULT_ZOOM': 15,
    'MIN_ZOOM': 3,
    'MAX_ZOOM': 19,
    'TILES': [
        ('OpenStreetMap', 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            'attribution': '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
            'maxZoom': 19,
        }),
        ('OpenStreetMap Humanitarian', 'https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png', {
            'attribution': '&copy; OpenStreetMap contributors, Tiles style by Humanitarian OpenStreetMap Team',
            'maxZoom': 19,
        }),
        ('Satellite', 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
            'attribution': 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community',
            'maxZoom': 18,
        }),
        ('Topographic', 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png', {
            'attribution': 'Map data: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, <a href="http://viewfinderpanoramas.org">SRTM</a> | Map style: &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC-BY-SA</a>)',
            'maxZoom': 17,
        }),
    ],
    'ATTRIBUTION_PREFIX': 'HostelHub Maps',
    'RESET_VIEW': False,
    'SCALE': 'metric',
    'NO_GLOBALS': False,
}

# Rate limiting for free services
FREE_SERVICE_RATE_LIMITS = {
    'nominatim': {'requests': 1, 'seconds': 1},  # 1 request per second
    'osrm': {'requests': 1000, 'seconds': 60},   # 1000 requests per minute
    'photon': {'requests': 4, 'seconds': 1},     # 4 requests per second
}