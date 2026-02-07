from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg, Sum, Min, Max
from django.db import transaction
from django.utils import timezone
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.middleware.csrf import get_token
import json
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
import os

from .models import *
from .forms import *
from .serializers import *
# hostels/views.py - Fixing missing imports and functions

# Add these imports at the top
from django.db import models
from django.conf import settings

# Add these missing constants
DEFAULT_MAP_CENTER = {'lat': -1.286389, 'lng': 36.817223}  # Nairobi coordinates

# Add missing free_map_view function
def free_map_view(request):
    """Render the free map page"""
    return render(request, 'hostels/free_map.html')

# Fix the haversine_distance function placement
def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points in kilometers"""
    import math
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c
# ===============================
# HELPER FUNCTIONS
# ===============================

def get_user_from_request(request):
    """Safely get user from request"""
    if request.user.is_authenticated:
        return request.user
    return None

def validate_file_upload(file, allowed_types=['image', 'video']):
    """Validate uploaded files"""
    if not file:
        return False, "No file provided"
    
    # Check file size (max 50MB)
    max_size = 50 * 1024 * 1024  # 50MB
    if file.size > max_size:
        return False, f"File too large. Max size is {max_size/(1024*1024)}MB"
    
    # Check file extension
    ext = os.path.splitext(file.name)[1].lower()
    
    if 'image' in allowed_types:
        image_exts = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
        if ext in image_exts:
            return True, "Image file accepted"
    
    if 'video' in allowed_types:
        video_exts = ['.mp4', '.mov', '.avi', '.wmv', '.flv', '.webm']
        if ext in video_exts:
            return True, "Video file accepted"
    
    return False, f"Invalid file type. Allowed: {', '.join(allowed_types)}"

def paginate_data(request, queryset, per_page=10):
    """Paginate queryset"""
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return {
        'items': page_obj.object_list,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'page_number': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_items': paginator.count
    }

# ===============================
# MAIN VIEW
# ===============================
# ===============================
# RELATED HOSTELS API
# ===============================

@csrf_exempt
@require_http_methods(["GET"])
def api_get_rehostels(request, hostel_id):
    """Get related/recommended hostels for a specific hostel"""
    try:
        # Get the main hostel
        main_hostel = get_object_or_404(Hostel, id=hostel_id, is_active=True)
        
        # Get filters
        limit = int(request.GET.get('limit', 6))
        exclude_same_location = request.GET.get('exclude_same_location', 'false') == 'true'
        
        # Start with active hostels, excluding the current one
        related_hostels = Hostel.objects.filter(
            is_active=True
        ).exclude(id=hostel_id)
        
        # Optionally exclude hostels in the same location
        if exclude_same_location and main_hostel.location:
            related_hostels = related_hostels.exclude(location=main_hostel.location)
        
        # Find hostels with similar characteristics
        # 1. Same price range (±20%)
        if main_hostel.min_price > 0:
            price_range_min = main_hostel.min_price * Decimal('0.8')
            price_range_max = main_hostel.min_price * Decimal('1.2')
            
            # Add price similarity score
            related_hostels = related_hostels.annotate(
                price_similarity=models.Case(
                    models.When(
                        min_price__gte=price_range_min,
                        min_price__lte=price_range_max,
                        then=models.Value(1)
                    ),
                    default=models.Value(0),
                    output_field=models.IntegerField()
                )
            )
        
        # 2. Similar amenities (if amenities field exists)
        if main_hostel.amenities:
            main_amenities = main_hostel.get_amenities_list()
            
            # Count matching amenities
            def count_matching_amenities(hostel_amenities_str):
                if not hostel_amenities_str:
                    return 0
                hostel_amenities = [a.strip().lower() for a in hostel_amenities_str.split(',')]
                main_amenities_lower = [a.lower() for a in main_amenities]
                return len(set(hostel_amenities) & set(main_amenities_lower))
            
            # Add amenity similarity score
            # Note: This is a simplified approach. For production, consider a better approach
            related_hostels = related_hostels.annotate(
                amenity_similarity=models.Value(0, output_field=models.IntegerField())
                # In a real implementation, you'd need to use database functions
                # or pre-calculate this in the model
            )
        
        # 3. Hostels with good ratings (at least 3 stars)
        related_hostels = related_hostels.filter(average_rating__gte=3)
        
        # 4. If main hostel is verified, prefer verified ones
        if main_hostel.is_verified:
            related_hostels = related_hostels.filter(is_verified=True)
        
        # 5. Order by: featured first, then rating, then similarity
        related_hostels = related_hostels.order_by(
            '-featured',
            '-average_rating',
            '-created_at'
        )
        
        # Apply limit
        related_hostels = related_hostels[:limit]
        
        # Prepare response data
        related_list = []
        for hostel in related_hostels:
            # Calculate distance if coordinates are available
            distance_km = None
            if (main_hostel.latitude and main_hostel.longitude and 
                hostel.latitude and hostel.longitude):
                distance_km = haversine_distance(
                    float(main_hostel.latitude), float(main_hostel.longitude),
                    float(hostel.latitude), float(hostel.longitude)
                )
            
            # Get similarity factors
            similarity_factors = []
            
            # Price similarity
            if main_hostel.min_price > 0 and hostel.min_price > 0:
                price_diff = abs(float(hostel.min_price) - float(main_hostel.min_price))
                price_diff_percent = (price_diff / float(main_hostel.min_price)) * 100
                if price_diff_percent <= 20:
                    similarity_factors.append("Similar price")
            
            # Location similarity (same area/neighborhood)
            if (main_hostel.location and hostel.location and 
                main_hostel.location.lower() in hostel.location.lower()):
                similarity_factors.append("Same area")
            
            # Rating similarity
            if (main_hostel.average_rating and hostel.average_rating and 
                abs(main_hostel.average_rating - hostel.average_rating) <= 1):
                similarity_factors.append("Similar quality")
            
            hostel_data = {
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description[:150] + '...' if hostel.description and len(hostel.description) > 150 else (hostel.description or ''),
                'location': hostel.location,
                'main_image': hostel.get_main_image_url,
                'min_price': float(hostel.min_price),
                'max_price': float(hostel.max_price),
                'average_rating': hostel.average_rating,
                'review_count': hostel.review_count,
                'total_rooms': hostel.total_rooms,
                'available_rooms': hostel.available_rooms,
                'is_verified': hostel.is_verified,
                'featured': hostel.featured,
                'distance_km': round(distance_km, 2) if distance_km else None,
                'similarity_factors': similarity_factors,
                'similarity_score': len(similarity_factors),
                'created_at': hostel.created_at.isoformat(),
            }
            related_list.append(hostel_data)
        
        # If we don't have enough related hostels, add some popular/featured ones
        if len(related_list) < limit:
            additional_needed = limit - len(related_list)
            additional_hostels = Hostel.objects.filter(
                is_active=True,
                is_verified=True
            ).exclude(
                id__in=[h['id'] for h in related_list] + [hostel_id]
            ).order_by('-featured', '-average_rating')[:additional_needed]
            
            for hostel in additional_hostels:
                hostel_data = {
                    'id': hostel.id,
                    'name': hostel.name,
                    'description': hostel.description[:150] + '...' if hostel.description and len(hostel.description) > 150 else (hostel.description or ''),
                    'location': hostel.location,
                    'main_image': hostel.get_main_image_url,
                    'min_price': float(hostel.min_price),
                    'max_price': float(hostel.max_price),
                    'average_rating': hostel.average_rating,
                    'review_count': hostel.review_count,
                    'total_rooms': hostel.total_rooms,
                    'available_rooms': hostel.available_rooms,
                    'is_verified': hostel.is_verified,
                    'featured': hostel.featured,
                    'similarity_factors': ["Popular choice"],
                    'similarity_score': 0,
                    'created_at': hostel.created_at.isoformat(),
                }
                related_list.append(hostel_data)
        
        return JsonResponse({
            'success': True,
            'main_hostel': {
                'id': main_hostel.id,
                'name': main_hostel.name,
                'location': main_hostel.location,
                'min_price': float(main_hostel.min_price),
                'average_rating': main_hostel.average_rating,
            },
            'related_hostels': related_list,
            'count': len(related_list),
            'recommendation_basis': [
                'Similar price range',
                'High ratings (3+ stars)',
                'Verified status' if main_hostel.is_verified else 'Quality accommodations',
                'Featured properties'
            ]
        })
        
    except Exception as e:
        import traceback
        print(f"Error in api_get_rehostels: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'message': f'Error fetching related hostels: {str(e)}'
        }, status=500)
def main_view(request):
    """Main hostel listing view - serves the HTML template"""
    return render(request, 'hostels/index.html')

# ===============================
# AUTHENTICATION VIEWS
# ===============================

@csrf_exempt
def user_login(request):
    """Login view that checks for existing session first"""
    # Check if user is already authenticated
    if request.user.is_authenticated:
        return JsonResponse({
            'success': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'is_landlord': Hostel.objects.filter(landlord=request.user).exists()
            },
            'message': 'Already logged in'
        })
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            # Try to authenticate user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                return JsonResponse({
                    'success': True,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'is_landlord': Hostel.objects.filter(landlord=user).exists()
                    }
                })
            else:
                return JsonResponse({
                    'success': False, 
                    'message': 'Invalid credentials'
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False, 
                'message': 'Invalid JSON data'
            })
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'message': f'Login error: {str(e)}'
            })
    
    return JsonResponse({
        'success': False, 
        'message': 'Invalid request method'
    })

@csrf_exempt
def user_register(request):
    """Register view that also checks for existing session"""
    # Check if user is already authenticated
    if request.user.is_authenticated:
        return JsonResponse({
            'success': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'is_landlord': Hostel.objects.filter(landlord=request.user).exists()
            },
            'message': 'Already logged in'
        })
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            form = UserRegisterForm(data)
            
            if form.is_valid():
                user = form.save()
                
                # Log the user in after registration
                login(request, user)
                
                return JsonResponse({
                    'success': True,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'is_landlord': False
                    }
                })
            else:
                return JsonResponse({
                    'success': False, 
                    'errors': form.errors
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False, 
                'message': 'Invalid JSON data'
            })
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'message': f'Registration error: {str(e)}'
            })
    
    return JsonResponse({
        'success': False, 
        'message': 'Invalid request method'
    })

@csrf_exempt
def user_logout(request):
    """Logout view with session cleanup"""
    if request.method == 'POST':
        logout(request)
        return JsonResponse({
            'success': True, 
            'message': 'Logged out successfully'
        })
    return JsonResponse({
        'success': False, 
        'message': 'Invalid request method'
    })

@csrf_exempt
def check_auth(request):
    """Check if user is authenticated and return user data"""
    if request.user.is_authenticated:
        return JsonResponse({
            'authenticated': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'is_landlord': Hostel.objects.filter(landlord=request.user).exists()
            }
        })
    else:
        return JsonResponse({
            'authenticated': False,
            'message': 'Not authenticated'
        })

@csrf_exempt
def session_info(request):
    """Get detailed session information"""
    if request.user.is_authenticated:
        session_info = {
            'session_key': request.session.session_key,
            'session_expiry_age': request.session.get_expiry_age(),
            'session_expiry_date': request.session.get_expiry_date().isoformat() if request.session.get_expiry_date() else None,
            'session_modified': request.session.modified,
        }
        
        return JsonResponse({
            'authenticated': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'is_landlord': Hostel.objects.filter(landlord=request.user).exists()
            },
            'session': session_info
        })
    else:
        return JsonResponse({
            'authenticated': False,
            'session': None
        })

@csrf_exempt
def refresh_session(request):
    """Refresh session expiry"""
    if request.user.is_authenticated:
        # This will update the session's modified time
        request.session.modified = True
        return JsonResponse({
            'success': True,
            'message': 'Session refreshed'
        })
    return JsonResponse({
        'success': False,
        'message': 'Not authenticated'
    })

@csrf_exempt
def get_csrf_token(request):
    """Get CSRF token for AJAX requests"""
    token = get_token(request)
    return JsonResponse({'csrfToken': token})

# ===============================
# ENHANCED AUTHENTICATION API
# ===============================

@csrf_exempt
def api_check_auth(request):
    """Check authentication status - Enhanced version"""
    if request.user.is_authenticated:
        user_data = {
            'id': request.user.id,
            'username': request.user.username,
            'email': request.user.email,
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'is_landlord': Hostel.objects.filter(landlord=request.user).exists()
        }
        return JsonResponse({
            'authenticated': True,
            'user': user_data
        })
    return JsonResponse({'authenticated': False})

@csrf_exempt
def api_login(request):
    """User login API - Enhanced version"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return JsonResponse({
                    'success': True,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'is_landlord': Hostel.objects.filter(landlord=user).exists()
                    }
                })
            return JsonResponse({
                'success': False,
                'message': 'Invalid credentials'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    return JsonResponse({'success': False, 'message': 'Invalid method'})

@csrf_exempt
def api_logout(request):
    """User logout API - Enhanced version"""
    if request.method == 'POST':
        logout(request)
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})

# ===============================
# HOSTEL LISTING & SEARCH
# ===============================

@csrf_exempt
@require_http_methods(["GET"])
def hostel_list(request):
    """Original hostel list view - Updated for new models"""
    try:
        hostels = Hostel.objects.filter(is_active=True).order_by('-created_at')
        
        # Filter by search
        search = request.GET.get('search', '')
        if search:
            hostels = hostels.filter(
                Q(name__icontains=search) |
                Q(location__icontains=search) |
                Q(description__icontains=search)
            )
        
        paginator = Paginator(hostels, 10)
        page = request.GET.get('page', 1)
        hostels_page = paginator.get_page(page)
        
        hostel_list = []
        for hostel in hostels_page:
            hostel_data = {
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description[:200] + '...' if len(hostel.description) > 200 else hostel.description,
                'location': hostel.location,
                'main_image': hostel.get_main_image_url,
                'min_price': float(hostel.min_price),
                'max_price': float(hostel.max_price),
                'total_rooms': hostel.total_rooms,
                'available_rooms': hostel.available_rooms,
                'contact_phone': hostel.contact_phone,
                'contact_email': hostel.contact_email,
                'is_verified': hostel.is_verified,
                'average_rating': hostel.average_rating,
                'created_at': hostel.created_at.isoformat(),
            }
            hostel_list.append(hostel_data)
        
        return JsonResponse({
            'hostels': hostel_list,
            'has_next': hostels_page.has_next(),
            'has_previous': hostels_page.has_previous(),
            'page': hostels_page.number,
            'total_pages': paginator.num_pages
        })
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'hostels': []
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_hostel_list(request):
    """Enhanced hostel list API with filters - Updated for new models"""
    try:
        # Get filters from request
        search = request.GET.get('search', '')
        location = request.GET.get('location', '')
        min_price = request.GET.get('min_price')
        max_price = request.GET.get('max_price')
        room_type = request.GET.get('room_type')
        amenities = request.GET.getlist('amenities[]')
        
        # Start with active hostels
        hostels = Hostel.objects.filter(is_active=True).order_by('-created_at')
        
        # Apply filters
        if search:
            hostels = hostels.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search) |
                Q(location__icontains=search)
            )
        
        if location:
            hostels = hostels.filter(location__icontains=location)
        
        if min_price:
            try:
                hostels = hostels.filter(min_price__gte=Decimal(min_price))
            except:
                pass
        
        if max_price:
            try:
                hostels = hostels.filter(max_price__lte=Decimal(max_price))
            except:
                pass
        
        if room_type:
            hostels = hostels.filter(rooms__room_type=room_type).distinct()
        
        # Ordering
        order_by = request.GET.get('order_by', '-created_at')
        if order_by == 'price_asc':
            hostels = hostels.order_by('min_price')
        elif order_by == 'price_desc':
            hostels = hostels.order_by('-max_price')
        elif order_by == 'rating':
            hostels = hostels.order_by('-average_rating')
        elif order_by == 'newest':
            hostels = hostels.order_by('-created_at')
        
        # Paginate
        paginated = paginate_data(request, hostels, per_page=12)
        
        # Prepare response data
        hostel_list = []
        for hostel in paginated['items']:
            hostel_data = {
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description[:200] + '...' if hostel.description and len(hostel.description) > 200 else (hostel.description or ''),
                'location': hostel.location,
                'main_image': hostel.get_main_image_url,
                'min_price': float(hostel.min_price),
                'max_price': float(hostel.max_price),
                'total_rooms': hostel.total_rooms,
                'available_rooms': hostel.available_rooms,
                'contact_phone': hostel.contact_phone,
                'contact_email': hostel.contact_email,
                'is_verified': hostel.is_verified,
                'average_rating': hostel.average_rating,
                'review_count': hostel.review_count,
                'created_at': hostel.created_at.isoformat(),
            }
            hostel_list.append(hostel_data)
        
        return JsonResponse({
            'success': True,
            'hostels': hostel_list,
            'pagination': {
                'has_next': paginated['has_next'],
                'has_previous': paginated['has_previous'],
                'page': paginated['page_number'],
                'total_pages': paginated['total_pages'],
                'total_items': paginated['total_items']
            },
            'filters': {
                'search': search,
                'location': location,
                'min_price': min_price,
                'max_price': max_price,
                'room_type': room_type,
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# HOSTEL DETAIL VIEWS
# ===============================

@csrf_exempt
@require_http_methods(["GET"])
def hostel_detail(request, hostel_id):
    """Original hostel detail view - Updated for new models"""
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Get media items
        media_items = []
        for media in hostel.media_items.all().order_by('display_order'):
            media_items.append({
                'id': media.id,
                'media_type': media.media_type,
                'url': media.get_media_url,
                'thumbnail': media.get_thumbnail_url,
                'title': media.title,
                'description': media.description,
                'is_featured': media.is_featured,
            })
        
        # Get rooms
        rooms = []
        for room in hostel.rooms.all().order_by('room_number'):
            room_media = []
            for media in room.media.all().order_by('display_order'):
                room_media.append({
                    'id': media.id,
                    'image_url': media.image.url if media.image else None,
                    'caption': media.caption,
                    'is_primary': media.is_primary,
                })
            
            rooms.append({
                'id': room.id,
                'room_number': room.room_number,
                'room_type': room.room_type,
                'room_type_display': room.get_room_type_display(),
                'title': room.title,
                'description': room.description,
                'price_per_month': float(room.price_per_month),
                'security_deposit': float(room.security_deposit),
                'is_available': room.is_available,
                'available_from': room.available_from.isoformat() if room.available_from else None,
                'capacity': room.capacity,
                'beds': room.beds,
                'floor': room.floor,
                'wing': room.wing,
                'directions': room.directions,
                'features': room.get_features_list(),
                'media': room_media,
                'created_at': room.created_at.isoformat(),
            })
        
        # Get reviews
        reviews = []
        for review in hostel.reviews.filter(is_approved=True).order_by('-created_at')[:10]:
            reviews.append({
                'id': review.id,
                'user': {
                    'id': review.user.id,
                    'username': review.user.username,
                    'name': f"{review.user.first_name} {review.user.last_name}".strip() or review.user.username,
                },
                'rating': review.rating,
                'average_rating': review.average_rating,
                'title': review.title,
                'comment': review.comment,
                'pros': [p.strip() for p in review.pros.split(',')] if review.pros else [],
                'cons': [c.strip() for c in review.cons.split(',')] if review.cons else [],
                'would_recommend': review.would_recommend,
                'is_verified': review.is_verified,
                'created_at': review.created_at.isoformat(),
            })
        
        # Get landlord info
        landlord_info = None
        if hostel.landlord:
            landlord_info = {
                'id': hostel.landlord.id,
                'username': hostel.landlord.username,
                'email': hostel.landlord.email,
                'name': f"{hostel.landlord.first_name} {hostel.landlord.last_name}".strip() or hostel.landlord.username,
            }
        
        response_data = {
            'id': hostel.id,
            'name': hostel.name,
            'description': hostel.description,
            'location': hostel.location,
            'latitude': float(hostel.latitude) if hostel.latitude else None,
            'longitude': float(hostel.longitude) if hostel.longitude else None,
            'main_image': hostel.get_main_image_url,
            'contact_phone': hostel.contact_phone,
            'contact_email': hostel.contact_email,
            'amenities': hostel.get_amenities_list(),
            'rules': hostel.rules,
            'min_price': float(hostel.min_price),
            'max_price': float(hostel.max_price),
            'is_verified': hostel.is_verified,
            'is_active': hostel.is_active,
            'featured': hostel.featured,
            'average_rating': hostel.average_rating,
            'review_count': hostel.review_count,
            'total_rooms': hostel.total_rooms,
            'available_rooms': hostel.available_rooms,
            'media': media_items,
            'rooms': rooms,
            'reviews': reviews,
            'landlord': landlord_info,
            'created_at': hostel.created_at.isoformat(),
            'updated_at': hostel.updated_at.isoformat(),
        }
        
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'message': 'Failed to load hostel details'
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_hostel_detail(request, hostel_id):
    """Enhanced hostel detail API - Updated for new models"""
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Get all media items
        media_items = []
        for media in hostel.media_items.all().order_by('display_order'):
            media_items.append({
                'id': media.id,
                'media_type': media.media_type,
                'url': media.get_media_url,
                'thumbnail': media.get_thumbnail_url,
                'title': media.title,
                'description': media.description,
                'is_featured': media.is_featured,
                'display_order': media.display_order,
            })
        
        # Get all rooms with their media
        rooms = []
        for room in hostel.rooms.all().order_by('room_number'):
            room_media = []
            for media in room.media.all().order_by('display_order'):
                room_media.append({
                    'id': media.id,
                    'image_url': media.image.url if media.image else None,
                    'caption': media.caption,
                    'is_primary': media.is_primary,
                    'display_order': media.display_order,
                })
            
            primary_image = None
            if room_media:
                for media in room_media:
                    if media['is_primary']:
                        primary_image = media['image_url']
                        break
                if not primary_image:
                    primary_image = room_media[0]['image_url'] if room_media else None
            
            rooms.append({
                'id': room.id,
                'room_number': room.room_number,
                'room_type': room.room_type,
                'room_type_display': room.get_room_type_display(),
                'title': room.title,
                'description': room.description,
                'size_sqft': room.size_sqft,
                'capacity': room.capacity,
                'beds': room.beds,
                'price_per_month': float(room.price_per_month),
                'security_deposit': float(room.security_deposit),
                'total_price': float(room.total_price),
                'is_available': room.is_available,
                'available_from': room.available_from.isoformat() if room.available_from else None,
                'floor': room.floor,
                'wing': room.wing,
                'directions': room.directions,
                'has_bathroom': room.has_bathroom,
                'has_kitchen': room.has_kitchen,
                'has_ac': room.has_ac,
                'has_wifi': room.has_wifi,
                'has_tv': room.has_tv,
                'has_balcony': room.has_balcony,
                'utilities_included': room.utilities_included,
                'features': room.get_features_list(),
                'primary_image': primary_image,
                'media': room_media,
                'created_at': room.created_at.isoformat(),
                'updated_at': room.updated_at.isoformat(),
            })
        
        # Get recent reviews
        reviews = []
        for review in hostel.reviews.filter(is_approved=True).order_by('-created_at')[:5]:
            reviews.append({
                'id': review.id,
                'user': {
                    'id': review.user.id,
                    'username': review.user.username,
                    'name': f"{review.user.first_name} {review.user.last_name}".strip() or review.user.username,
                },
                'rating': review.rating,
                'average_rating': review.average_rating,
                'cleanliness': review.cleanliness,
                'location': review.location,
                'value': review.value,
                'amenities': review.amenities,
                'title': review.title,
                'comment': review.comment,
                'pros': [p.strip() for p in review.pros.split(',')] if review.pros else [],
                'cons': [c.strip() for c in review.cons.split(',')] if review.cons else [],
                'would_recommend': review.would_recommend,
                'is_verified': review.is_verified,
                'is_featured': review.is_featured,
                'created_at': review.created_at.isoformat(),
            })
        
        # Get landlord info
        landlord_info = None
        if hostel.landlord:
            landlord_info = {
                'id': hostel.landlord.id,
                'username': hostel.landlord.username,
                'email': hostel.landlord.email,
                'name': f"{hostel.landlord.first_name} {hostel.landlord.last_name}".strip() or hostel.landlord.username,
                'phone': hostel.contact_phone,
            }
        
        response_data = {
            'id': hostel.id,
            'name': hostel.name,
            'description': hostel.description,
            'location': hostel.location,
            'latitude': float(hostel.latitude) if hostel.latitude else None,
            'longitude': float(hostel.longitude) if hostel.longitude else None,
            'main_image': hostel.get_main_image_url,
            'contact_phone': hostel.contact_phone,
            'contact_email': hostel.contact_email,
            'amenities': hostel.get_amenities_list(),
            'rules': hostel.rules,
            'min_price': float(hostel.min_price),
            'max_price': float(hostel.max_price),
            'is_verified': hostel.is_verified,
            'is_active': hostel.is_active,
            'featured': hostel.featured,
            'average_rating': hostel.average_rating,
            'review_count': hostel.review_count,
            'total_rooms': hostel.total_rooms,
            'available_rooms': hostel.available_rooms,
            'media': media_items,
            'rooms': rooms,
            'reviews': reviews,
            'landlord': landlord_info,
            'created_at': hostel.created_at.isoformat(),
            'updated_at': hostel.updated_at.isoformat(),
        }
        
        return JsonResponse({
            'success': True,
            'hostel': response_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# HOSTEL MANAGEMENT (LANDLORD)
# ===============================

@login_required
@csrf_exempt
def create_hostel(request):
    """Create a new hostel - Updated for new models"""
    if request.method == 'POST':
        try:
            data = request.POST.copy()
            files = request.FILES
            
            # Create hostel
            hostel = Hostel(
                name=data.get('name'),
                landlord=request.user,
                description=data.get('description', ''),
                location=data.get('location', ''),
                contact_phone=data.get('contact_phone', ''),
                contact_email=data.get('contact_email', ''),
                amenities=data.get('amenities', ''),
                rules=data.get('rules', ''),
                is_active=data.get('is_active', 'true') == 'true',
            )
            
            # Handle coordinates
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            if latitude and longitude:
                hostel.latitude = Decimal(latitude)
                hostel.longitude = Decimal(longitude)
            
            # Handle main image
            if 'main_image' in files:
                hostel.main_image = files['main_image']
            
            hostel.save()
            
            # Handle additional media
            if 'media_files' in request.FILES:
                for media_file in request.FILES.getlist('media_files'):
                    media_type = 'image' if any(media_file.name.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']) else 'video'
                    HostelMedia.objects.create(
                        hostel=hostel,
                        media_type=media_type,
                        file=media_file,
                        title=media_file.name,
                    )
            
            return JsonResponse({
                'success': True, 
                'hostel_id': hostel.id,
                'message': 'Hostel created successfully'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error creating hostel: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False, 
        'message': 'Invalid request method'
    })

@login_required
@csrf_exempt
def my_hostels(request):
    """Get hostels owned by current user - Updated for new models"""
    try:
        hostels = Hostel.objects.filter(landlord=request.user).order_by('-created_at')
        
        hostel_list = []
        for hostel in hostels:
            hostel_data = {
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description[:100] + '...' if len(hostel.description) > 100 else hostel.description,
                'location': hostel.location,
                'main_image': hostel.get_main_image_url,
                'min_price': float(hostel.min_price),
                'max_price': float(hostel.max_price),
                'total_rooms': hostel.total_rooms,
                'available_rooms': hostel.available_rooms,
                'is_verified': hostel.is_verified,
                'is_active': hostel.is_active,
                'average_rating': hostel.average_rating,
                'created_at': hostel.created_at.isoformat(),
                'updated_at': hostel.updated_at.isoformat(),
            }
            hostel_list.append(hostel_data)
        
        return JsonResponse({
            'success': True,
            'hostels': hostel_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'hostels': []
        }, status=500)

@login_required
@csrf_exempt
def update_hostel(request, hostel_id):
    """Update hostel information - Updated for new models"""
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id, landlord=request.user)
        
        if request.method == 'POST':
            data = request.POST.copy()
            files = request.FILES
            
            # Update fields
            hostel.name = data.get('name', hostel.name)
            hostel.description = data.get('description', hostel.description)
            hostel.location = data.get('location', hostel.location)
            hostel.contact_phone = data.get('contact_phone', hostel.contact_phone)
            hostel.contact_email = data.get('contact_email', hostel.contact_email)
            hostel.amenities = data.get('amenities', hostel.amenities)
            hostel.rules = data.get('rules', hostel.rules)
            hostel.is_active = data.get('is_active', str(hostel.is_active)) == 'true'
            
            # Update coordinates
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            if latitude and longitude:
                hostel.latitude = Decimal(latitude)
                hostel.longitude = Decimal(longitude)
            
            # Update main image
            if 'main_image' in files:
                hostel.main_image = files['main_image']
            
            hostel.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Hostel updated successfully'
            })
        
        # GET request - return hostel data
        hostel_data = {
            'id': hostel.id,
            'name': hostel.name,
            'description': hostel.description,
            'location': hostel.location,
            'latitude': float(hostel.latitude) if hostel.latitude else None,
            'longitude': float(hostel.longitude) if hostel.longitude else None,
            'main_image': hostel.get_main_image_url,
            'contact_phone': hostel.contact_phone,
            'contact_email': hostel.contact_email,
            'amenities': hostel.amenities,
            'rules': hostel.rules,
            'is_active': hostel.is_active,
            'min_price': float(hostel.min_price),
            'max_price': float(hostel.max_price),
            'total_rooms': hostel.total_rooms,
            'available_rooms': hostel.available_rooms,
            'average_rating': hostel.average_rating,
            'review_count': hostel.review_count,
            'created_at': hostel.created_at.isoformat(),
            'updated_at': hostel.updated_at.isoformat(),
        }
        
        return JsonResponse({
            'success': True,
            'hostel': hostel_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error updating hostel: {str(e)}'
        }, status=500)

# ===============================
# MEDIA UPLOAD
# ===============================

@csrf_exempt
@login_required
def api_upload_hostel_media(request, hostel_id):
    """Enhanced media upload API supporting both images and videos - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Check permission
        if request.user != hostel.landlord and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        # Handle file upload
        file = request.FILES.get('file')
        media_type = request.POST.get('media_type', 'image')
        caption = request.POST.get('caption', '')
        title = request.POST.get('title', '')
        is_featured = request.POST.get('is_featured', 'false') == 'true'
        display_order = int(request.POST.get('display_order', 0))
        
        if not file and media_type != 'youtube':
            return JsonResponse({
                'success': False,
                'message': 'No file provided'
            })
        
        # Create media entry
        if media_type == 'youtube':
            youtube_url = request.POST.get('youtube_url')
            youtube_thumbnail = request.POST.get('youtube_thumbnail')
            
            if not youtube_url:
                return JsonResponse({
                    'success': False,
                    'message': 'YouTube URL is required'
                })
            
            media = HostelMedia.objects.create(
                hostel=hostel,
                media_type='youtube',
                youtube_url=youtube_url,
                youtube_thumbnail=youtube_thumbnail,
                title=title or 'YouTube Video',
                description=caption,
                is_featured=is_featured,
                display_order=display_order,
            )
            
            return JsonResponse({
                'success': True,
                'media_id': media.id,
                'media_type': 'youtube',
                'url': youtube_url,
                'thumbnail': youtube_thumbnail,
                'message': 'YouTube video added successfully'
            })
        
        else:
            # Validate file
            is_valid, error_message = validate_file_upload(file, ['image', 'video'])
            if not is_valid:
                return JsonResponse({
                    'success': False,
                    'message': error_message
                })
            
            # Determine media type from file
            if any(file.name.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']):
                media_type = 'image'
            else:
                media_type = 'video'
            
            # Create media entry
            media = HostelMedia.objects.create(
                hostel=hostel,
                media_type=media_type,
                file=file,
                title=title or file.name,
                description=caption,
                is_featured=is_featured,
                display_order=display_order,
            )
            
            return JsonResponse({
                'success': True,
                'media_id': media.id,
                'media_type': media_type,
                'url': file.url,
                'thumbnail': media.get_thumbnail_url,
                'message': f'{media_type.capitalize()} uploaded successfully'
            })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@login_required
@csrf_exempt
def delete_hostel_media(request, media_id):
    """Delete hostel media - Updated for new models"""
    try:
        media = get_object_or_404(HostelMedia, id=media_id)
        
        # Check if the user is the landlord of this hostel
        if media.hostel.landlord != request.user and not request.user.is_staff:
            return JsonResponse({
                'success': False, 
                'message': 'Not authorized'
            })
        
        if request.method == 'DELETE':
            media.delete()
            return JsonResponse({
                'success': True,
                'message': 'Media deleted successfully'
            })
        
        return JsonResponse({
            'success': False, 
            'message': 'Invalid request method'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error deleting media: {str(e)}'
        }, status=500)

# ===============================
# ROOM MANAGEMENT
# ===============================

@csrf_exempt
@login_required
def api_create_room(request, hostel_id):
    """Enhanced room creation API - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Check if user is the landlord
        if request.user != hostel.landlord and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        # Parse request data
        if request.content_type == 'multipart/form-data':
            data = request.POST
        else:
            data = json.loads(request.body)
        
        # Create room
        room = Room.objects.create(
            hostel=hostel,
            room_number=data.get('room_number'),
            room_type=data.get('room_type', 'single'),
            title=data.get('title', ''),
            description=data.get('description', ''),
            size_sqft=data.get('size_sqft'),
            capacity=int(data.get('capacity', 1)),
            beds=int(data.get('beds', 1)),
            price_per_month=Decimal(data.get('price_per_month', 0)),
            security_deposit=Decimal(data.get('security_deposit', 0)),
            utilities_included=data.get('utilities_included', 'true') == 'true',
            is_available=data.get('is_available', 'true') == 'true',
            available_from=data.get('available_from'),
            floor=int(data.get('floor', 0)),
            wing=data.get('wing', ''),
            directions=data.get('directions', ''),
            has_bathroom=data.get('has_bathroom', 'false') == 'true',
            has_kitchen=data.get('has_kitchen', 'false') == 'true',
            has_ac=data.get('has_ac', 'false') == 'true',
            has_wifi=data.get('has_wifi', 'true') == 'true',
            has_tv=data.get('has_tv', 'false') == 'true',
            has_balcony=data.get('has_balcony', 'false') == 'true',
        )
        
        # Handle file uploads if any
        files = request.FILES.getlist('images')
        for file in files:
            is_valid, message = validate_file_upload(file, ['image'])
            if is_valid:
                is_primary = file == files[0]  # First image is primary
                RoomMedia.objects.create(
                    room=room,
                    image=file,
                    caption='',
                    is_primary=is_primary,
                )
        
        # Update hostel pricing
        hostel.save()
        
        return JsonResponse({
            'success': True,
            'room_id': room.id,
            'message': 'Room created successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_room_detail(request, room_id):
    """Get detailed room information - Updated for new models"""
    try:
        room = get_object_or_404(Room, id=room_id)
        
        # Get all media
        media_items = []
        for media in room.media.all().order_by('display_order'):
            media_items.append({
                'id': media.id,
                'image_url': media.image.url if media.image else None,
                'caption': media.caption,
                'is_primary': media.is_primary,
                'display_order': media.display_order,
            })
        
        # Get hostel info
        hostel_info = {
            'id': room.hostel.id,
            'name': room.hostel.name,
            'location': room.hostel.location,
            'contact_phone': room.hostel.contact_phone,
            'contact_email': room.hostel.contact_email,
            'landlord_id': room.hostel.landlord.id if room.hostel.landlord else None,
        }
        
        response_data = {
            'id': room.id,
            'room_number': room.room_number,
            'room_type': room.room_type,
            'room_type_display': room.get_room_type_display(),
            'title': room.title,
            'description': room.description,
            'size_sqft': room.size_sqft,
            'capacity': room.capacity,
            'beds': room.beds,
            'price_per_month': float(room.price_per_month),
            'security_deposit': float(room.security_deposit),
            'total_price': float(room.total_price),
            'is_available': room.is_available,
            'is_occupied': room.is_occupied,
            'available_from': room.available_from.isoformat() if room.available_from else None,
            'floor': room.floor,
            'wing': room.wing,
            'directions': room.directions,
            'has_bathroom': room.has_bathroom,
            'has_kitchen': room.has_kitchen,
            'has_ac': room.has_ac,
            'has_wifi': room.has_wifi,
            'has_tv': room.has_tv,
            'has_balcony': room.has_balcony,
            'utilities_included': room.utilities_included,
            'features': room.get_features_list(),
            'media': media_items,
            'hostel': hostel_info,
            'created_at': room.created_at.isoformat(),
            'updated_at': room.updated_at.isoformat(),
        }
        
        return JsonResponse({
            'success': True,
            'room': response_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_upload_room_media(request, room_id):
    """Enhanced room media upload API - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        room = get_object_or_404(Room, id=room_id)
        
        # Check permission
        if request.user != room.hostel.landlord and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        file = request.FILES.get('image')
        if not file:
            return JsonResponse({
                'success': False,
                'message': 'No file provided'
            })
        
        # Validate file
        is_valid, error_message = validate_file_upload(file, ['image'])
        if not is_valid:
            return JsonResponse({
                'success': False,
                'message': error_message
            })
        
        # Check if this should be primary (if no primary exists)
        is_primary = request.POST.get('is_primary', 'false') == 'true'
        if is_primary or not room.media.filter(is_primary=True).exists():
            is_primary = True
        
        # Create media entry
        media = RoomMedia.objects.create(
            room=room,
            image=file,
            caption=request.POST.get('caption', ''),
            is_primary=is_primary,
            display_order=int(request.POST.get('display_order', 0)),
        )
        
        return JsonResponse({
            'success': True,
            'media_id': media.id,
            'image_url': media.image.url,
            'is_primary': media.is_primary,
            'message': 'Image uploaded successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_update_room(request, room_id):
    """Update room information - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        room = get_object_or_404(Room, id=room_id)
        
        # Check permission
        if request.user != room.hostel.landlord and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        data = json.loads(request.body)
        
        # Update fields
        update_fields = [
            'room_number', 'room_type', 'title', 'description', 'size_sqft',
            'capacity', 'beds', 'price_per_month', 'security_deposit',
            'utilities_included', 'is_available', 'available_from',
            'floor', 'wing', 'directions', 'has_bathroom', 'has_kitchen',
            'has_ac', 'has_wifi', 'has_tv', 'has_balcony'
        ]
        
        for field in update_fields:
            if field in data:
                if field in ['price_per_month', 'security_deposit']:
                    setattr(room, field, Decimal(data[field]))
                elif field in ['capacity', 'beds', 'floor', 'size_sqft']:
                    setattr(room, field, int(data[field]) if data[field] else None)
                elif field == 'available_from':
                    setattr(room, field, datetime.strptime(data[field], '%Y-%m-%d').date() if data[field] else None)
                elif field in ['is_available', 'utilities_included', 'has_bathroom', 'has_kitchen', 'has_ac', 'has_wifi', 'has_tv', 'has_balcony']:
                    setattr(room, field, data[field] == 'true')
                else:
                    setattr(room, field, data[field])
        
        room.save()
        
        # Update hostel pricing
        room.hostel.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Room updated successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# BOOKING SYSTEM
# ===============================

@csrf_exempt
@login_required
def api_create_booking(request, room_id):
    """Enhanced booking creation API - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        room = get_object_or_404(Room, id=room_id)
        
        # Check room availability
        if not room.is_available:
            return JsonResponse({
                'success': False,
                'message': 'Room is not available'
            })
        
        # Parse request data
        data = json.loads(request.body)
        
        # Validate dates
        try:
            check_in_date = datetime.strptime(data['check_in_date'], '%Y-%m-%d').date()
            check_out_date = datetime.strptime(data['check_out_date'], '%Y-%m-%d').date()
        except:
            return JsonResponse({
                'success': False,
                'message': 'Invalid date format. Use YYYY-MM-DD'
            })
        
        if check_in_date >= check_out_date:
            return JsonResponse({
                'success': False,
                'message': 'Check-out date must be after check-in date'
            })
        
        if check_in_date < timezone.now().date():
            return JsonResponse({
                'success': False,
                'message': 'Check-in date cannot be in the past'
            })
        
        # Calculate duration in months
        duration_months = (check_out_date.year - check_in_date.year) * 12 + (check_out_date.month - check_in_date.month)
        if check_out_date.day > check_in_date.day:
            duration_months += 1
        
        # Check for conflicting bookings
        conflicting_booking = Booking.objects.filter(
            room=room,
            check_in_date__lt=check_out_date,
            check_out_date__gt=check_in_date,
            status__in=['pending', 'confirmed', 'active']
        ).exists()
        
        if conflicting_booking:
            return JsonResponse({
                'success': False,
                'message': 'Room is not available for the selected dates'
            })
        
        # Calculate total amount
        monthly_rate = room.price_per_month
        security_deposit = room.security_deposit
        total_amount = (monthly_rate * duration_months) + security_deposit
        
        # Create booking
        booking = Booking.objects.create(
            user=request.user,
            room=room,
            check_in_date=check_in_date,
            check_out_date=check_out_date,
            duration_months=duration_months,
            monthly_rate=monthly_rate,
            security_deposit=security_deposit,
            total_amount=total_amount,
            visitor_name=data.get('visitor_name', ''),
            visitor_phone=data.get('visitor_phone', ''),
            visitor_email=data.get('visitor_email', ''),
            special_requests=data.get('special_requests', ''),
            schedule_visit=data.get('schedule_visit', False),
            visit_date=datetime.strptime(data['visit_date'], '%Y-%m-%d %H:%M') if data.get('visit_date') else None,
        )
        
        # Send initial message if provided
        initial_message = data.get('initial_message')
        if initial_message and room.hostel.landlord:
            BookingMessage.objects.create(
                booking=booking,
                sender=request.user,
                recipient=room.hostel.landlord,
                message_type='booking',
                content=initial_message
            )
        
        return JsonResponse({
            'success': True,
            'booking_id': str(booking.booking_id),
            'message': 'Booking request submitted successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# hostels/views.py - Fix the api_get_bookings function
@csrf_exempt
@login_required
def api_get_bookings(request):
    """Enhanced get bookings API - Updated for new models"""
    try:
        status_filter = request.GET.get('status', '')
        
        # Check if user is a landlord
        is_landlord = Hostel.objects.filter(landlord=request.user).exists()
        
        if is_landlord:
            # User is a landlord - get bookings for their hostels
            bookings_qs = Booking.objects.filter(
                room__hostel__landlord=request.user
            ).select_related('room', 'room__hostel', 'user').order_by('-created_at')
        else:
            # Regular user - get their own bookings
            bookings_qs = Booking.objects.filter(
                user=request.user
            ).select_related('room', 'room__hostel').order_by('-created_at')
        
        # Apply status filter
        if status_filter:
            bookings_qs = bookings_qs.filter(status=status_filter)
        
        # Paginate
        paginated = paginate_data(request, bookings_qs, per_page=10)
        
        # Prepare response
        bookings_list = []
        for booking in paginated['items']:
            # Count unread messages
            unread_messages = BookingMessage.objects.filter(
                booking=booking,
                recipient=request.user,
                is_read=False
            ).count()
            
            # Get hostel name safely
            hostel_name = "Unknown Hostel"
            hostel_location = "Unknown Location"
            if booking.room and booking.room.hostel:
                hostel_name = booking.room.hostel.name
                hostel_location = booking.room.hostel.location
            
            bookings_list.append({
                'booking_id': str(booking.booking_id),
                'room_id': booking.room.id if booking.room else None,
                'room_number': booking.room.room_number if booking.room else 'N/A',
                'room_type': booking.room.get_room_type_display() if booking.room else 'Unknown',
                'hostel_id': booking.room.hostel.id if booking.room and booking.room.hostel else None,
                'hostel_name': hostel_name,
                'hostel_location': hostel_location,
                'check_in_date': booking.check_in_date.isoformat() if booking.check_in_date else None,
                'check_out_date': booking.check_out_date.isoformat() if booking.check_out_date else None,
                'duration_months': booking.duration_months,
                'monthly_rate': float(booking.monthly_rate) if booking.monthly_rate else 0,
                'security_deposit': float(booking.security_deposit) if booking.security_deposit else 0,
                'total_amount': float(booking.total_amount) if booking.total_amount else 0,
                'amount_paid': float(booking.amount_paid) if booking.amount_paid else 0,
                'remaining_amount': float(booking.remaining_amount()) if booking.remaining_amount() else 0,  # FIXED: added parentheses
                'status': booking.status,
                'status_display': booking.get_status_display(),
                'payment_status': booking.payment_status,
                'payment_status_display': booking.get_payment_status_display(),
                'visitor_name': booking.visitor_name,
                'visitor_phone': booking.visitor_phone,
                'visitor_email': booking.visitor_email or '',
                'special_requests': booking.special_requests or '',
                'schedule_visit': booking.schedule_visit,
                'visit_date': booking.visit_date.isoformat() if booking.visit_date else None,
                'visit_confirmed': booking.visit_confirmed,
                'unread_messages': unread_messages,
                'created_at': booking.created_at.isoformat() if booking.created_at else None,
                'updated_at': booking.updated_at.isoformat() if booking.updated_at else None,
            })
        
        return JsonResponse({
            'success': True,
            'bookings': bookings_list,
            'pagination': {
                'has_next': paginated['has_next'],
                'has_previous': paginated['has_previous'],
                'page': paginated['page_number'],
                'total_pages': paginated['total_pages'],
                'total_items': paginated['total_items']
            },
            'is_landlord': is_landlord
        })
        
    except Exception as e:
        import traceback
        print(f"Error in api_get_bookings: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'message': str(e),
            'traceback': traceback.format_exc()
        }, status=500)

@csrf_exempt
@login_required
def api_update_booking_status(request, booking_id):
    """Enhanced update booking status API - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        booking = get_object_or_404(Booking, booking_id=booking_id)
        
        # Check permission
        if booking.room.hostel.landlord != request.user and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        data = json.loads(request.body)
        new_status = data.get('status')
        
        if new_status not in dict(Booking.STATUS_CHOICES):
            return JsonResponse({
                'success': False,
                'message': 'Invalid status'
            })
        
        # Update status
        old_status = booking.status
        booking.status = new_status
        booking.save()
        
        # Send notification message
        if new_status != old_status:
            BookingMessage.objects.create(
                booking=booking,
                sender=request.user,
                recipient=booking.user,
                message_type='system',
                subject='Booking Status Updated',
                content=f'Your booking status has been updated from {old_status} to {new_status}'
            )
        
        return JsonResponse({
            'success': True,
            'message': f'Booking status updated to {new_status}'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_update_payment_status(request, booking_id):
    """Update payment status for a booking"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        booking = get_object_or_404(Booking, booking_id=booking_id)
        
        # Check permission
        if booking.room.hostel.landlord != request.user and not request.user.is_staff:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        data = json.loads(request.body)
        payment_status = data.get('payment_status')
        amount_paid = data.get('amount_paid')
        
        if payment_status not in dict(Booking.PAYMENT_STATUS_CHOICES):
            return JsonResponse({
                'success': False,
                'message': 'Invalid payment status'
            })
        
        # Update payment status
        booking.payment_status = payment_status
        if amount_paid is not None:
            booking.amount_paid = Decimal(amount_paid)
        booking.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Payment status updated to {payment_status}'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# MESSAGING SYSTEM
# ===============================

@csrf_exempt
@login_required
def api_get_messages(request, booking_id):
    """Enhanced get messages API"""
    try:
        booking = get_object_or_404(Booking, booking_id=booking_id)
        
        # Check permission
        if request.user not in [booking.user, booking.room.hostel.landlord]:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        # Mark messages as read
        BookingMessage.objects.filter(
            booking=booking,
            recipient=request.user,
            is_read=False
        ).update(is_read=True)
        
        # Get messages
        messages = booking.messages.all().order_by('created_at')
        
        messages_list = []
        for msg in messages:
            messages_list.append({
                'id': msg.id,
                'sender_id': msg.sender.id if msg.sender else None,
                'sender_name': msg.sender.username if msg.sender else 'Unknown',
                'sender_is_landlord': Hostel.objects.filter(landlord=msg.sender).exists() if msg.sender else False,
                'message_type': msg.message_type,
                'subject': msg.subject or '',
                'content': msg.content,
                'attachment': msg.attachment.url if msg.attachment and hasattr(msg.attachment, 'url') else None,
                'attachment_name': msg.attachment.name.split('/')[-1] if msg.attachment else None,
                'is_read': msg.is_read,
                'is_important': msg.is_important,
                'created_at': msg.created_at.isoformat() if msg.created_at else None,
                'time_ago': (timezone.now() - msg.created_at).total_seconds() if msg.created_at else 0,
            })
        
        # Get other party info
        if request.user == booking.user:
            other_party = booking.room.hostel.landlord
        else:
            other_party = booking.user
        
        other_party_info = None
        if other_party:
            other_party_info = {
                'id': other_party.id,
                'username': other_party.username,
                'name': f"{other_party.first_name} {other_party.last_name}".strip() or other_party.username,
                'email': other_party.email,
                'is_landlord': Hostel.objects.filter(landlord=other_party).exists(),
            }
        
        return JsonResponse({
            'success': True,
            'messages': messages_list,
            'booking': {
                'id': str(booking.booking_id),
                'status': booking.status,
                'room': f"{booking.room.hostel.name if booking.room and booking.room.hostel else 'Unknown'} - Room {booking.room.room_number if booking.room else 'N/A'}",
            },
            'other_party': other_party_info,
            'user_is_landlord': Hostel.objects.filter(landlord=request.user).exists()
        })
        
    except Exception as e:
        import traceback
        print(f"Error in api_get_messages: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)
    
@csrf_exempt
@login_required
def api_send_message(request, booking_id):
    """Enhanced send message API - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        booking = get_object_or_404(Booking, booking_id=booking_id)
        
        # Check permission
        if request.user not in [booking.user, booking.room.hostel.landlord]:
            return JsonResponse({
                'success': False,
                'message': 'Permission denied'
            }, status=403)
        
        # Determine recipient
        if request.user == booking.user:
            recipient = booking.room.hostel.landlord
        else:
            recipient = booking.user
        
        if not recipient:
            return JsonResponse({
                'success': False,
                'message': 'Recipient not found'
            })
        
        # Handle form data or JSON
        if request.content_type == 'multipart/form-data':
            message_type = request.POST.get('message_type', 'general')
            subject = request.POST.get('subject', '')
            content = request.POST.get('message', '')
            attachment = request.FILES.get('attachment')
        else:
            data = json.loads(request.body)
            message_type = data.get('message_type', 'general')
            subject = data.get('subject', '')
            content = data.get('message', '')
            attachment = None
        
        if not content.strip():
            return JsonResponse({
                'success': False,
                'message': 'Message content is required'
            })
        
        # Create message
        message = BookingMessage.objects.create(
            booking=booking,
            sender=request.user,
            recipient=recipient,
            message_type=message_type,
            subject=subject,
            content=content,
            attachment=attachment
        )
        
        return JsonResponse({
            'success': True,
            'message_id': message.id,
            'message': 'Message sent successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# REVIEWS
# ===============================

@csrf_exempt
@login_required
def api_create_review(request, hostel_id):
    """Create a review for a hostel - Updated for new models"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Check if user already reviewed
        if Review.objects.filter(user=request.user, hostel=hostel).exists():
            return JsonResponse({
                'success': False,
                'message': 'You have already reviewed this hostel'
            })
        
        data = json.loads(request.body)
        
        # Check if user has a booking for this hostel
        has_booking = Booking.objects.filter(
            user=request.user,
            room__hostel=hostel,
            status__in=['completed', 'active']
        ).exists()
        
        # Create review
        review = Review.objects.create(
            user=request.user,
            hostel=hostel,
            rating=data.get('rating', 5),
            cleanliness=data.get('cleanliness', 5),
            location=data.get('location', 5),
            value=data.get('value', 5),
            amenities=data.get('amenities', 5),
            title=data.get('title', ''),
            comment=data.get('comment', ''),
            pros=data.get('pros', ''),
            cons=data.get('cons', ''),
            would_recommend=data.get('would_recommend', True),
            is_verified=has_booking,
        )
        
        # Update hostel rating
        hostel.save()
        
        return JsonResponse({
            'success': True,
            'review_id': review.id,
            'message': 'Review submitted successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_get_reviews(request, hostel_id):
    """Get reviews for a hostel"""
    try:
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        # Get filter parameters
        rating_filter = request.GET.get('rating')
        verified_only = request.GET.get('verified_only', 'false') == 'true'
        
        reviews_qs = hostel.reviews.filter(is_approved=True)
        
        if verified_only:
            reviews_qs = reviews_qs.filter(is_verified=True)
        
        if rating_filter:
            reviews_qs = reviews_qs.filter(rating=rating_filter)
        
        # Order by
        order_by = request.GET.get('order_by', '-created_at')
        if order_by == 'helpful':
            # You might want to add a helpful votes field
            reviews_qs = reviews_qs.order_by('-created_at')
        elif order_by == 'rating_high':
            reviews_qs = reviews_qs.order_by('-rating', '-created_at')
        elif order_by == 'rating_low':
            reviews_qs = reviews_qs.order_by('rating', '-created_at')
        else:
            reviews_qs = reviews_qs.order_by('-created_at')
        
        # Paginate
        paginated = paginate_data(request, reviews_qs, per_page=10)
        
        reviews_list = []
        for review in paginated['items']:
            reviews_list.append({
                'id': review.id,
                'user': {
                    'id': review.user.id,
                    'username': review.user.username,
                    'name': f"{review.user.first_name} {review.user.last_name}".strip() or review.user.username,
                },
                'rating': review.rating,
                'average_rating': review.average_rating,
                'cleanliness': review.cleanliness,
                'location': review.location,
                'value': review.value,
                'amenities': review.amenities,
                'title': review.title,
                'comment': review.comment,
                'pros': [p.strip() for p in review.pros.split(',')] if review.pros else [],
                'cons': [c.strip() for c in review.cons.split(',')] if review.cons else [],
                'would_recommend': review.would_recommend,
                'is_verified': review.is_verified,
                'is_featured': review.is_featured,
                'created_at': review.created_at.isoformat(),
                'updated_at': review.updated_at.isoformat(),
            })
        
        # Calculate rating breakdown
        rating_breakdown = {}
        for i in range(5, 0, -1):
            rating_breakdown[str(i)] = hostel.reviews.filter(rating=i, is_approved=True).count()
        
        return JsonResponse({
            'success': True,
            'reviews': reviews_list,
            'pagination': paginated,
            'rating_breakdown': rating_breakdown,
            'average_rating': hostel.average_rating,
            'total_reviews': hostel.review_count,
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# NOTIFICATIONS
# ===============================

@csrf_exempt
@login_required
def api_get_notifications(request):
    """Get user notifications - Updated for new models"""
    try:
        # Get unread notifications
        notifications = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).order_by('-created_at')[:50]
        
        notifications_list = []
        for notification in notifications:
            notifications_list.append({
                'id': notification.id,
                'type': notification.notification_type,
                'type_display': notification.get_notification_type_display(),
                'title': notification.title,
                'content': notification.content,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat(),
                'time_ago': (timezone.now() - notification.created_at).total_seconds(),
            })
        
        # Count unread
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
        
        return JsonResponse({
            'success': True,
            'notifications': notifications_list,
            'unread_count': unread_count
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_mark_notifications_read(request):
    """Mark notifications as read"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            notification_ids = data.get('notification_ids', [])
            
            if notification_ids == 'all':
                Notification.objects.filter(
                    user=request.user,
                    is_read=False
                ).update(is_read=True)
            elif notification_ids:
                Notification.objects.filter(
                    user=request.user,
                    id__in=notification_ids
                ).update(is_read=True)
            
            return JsonResponse({'success': True})
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=500)
    
    return JsonResponse({'success': False, 'message': 'Invalid method'})

# ===============================
# LANDLORD DASHBOARD
# ===============================

@csrf_exempt
@login_required
def api_landlord_dashboard(request):
    """Get landlord dashboard data"""
    try:
        # Check if user is a landlord
        hostels = Hostel.objects.filter(landlord=request.user)
        if not hostels.exists():
            return JsonResponse({
                'success': False,
                'message': 'User is not a landlord'
            }, status=403)
        
        # Get statistics
        total_hostels = hostels.count()
        total_rooms = Room.objects.filter(hostel__in=hostels).count()
        available_rooms = Room.objects.filter(hostel__in=hostels, is_available=True).count()
        
        # Get booking statistics
        bookings = Booking.objects.filter(room__hostel__landlord=request.user)
        total_bookings = bookings.count()
        pending_bookings = bookings.filter(status='pending').count()
        confirmed_bookings = bookings.filter(status='confirmed').count()
        active_bookings = bookings.filter(status='active').count()
        completed_bookings = bookings.filter(status='completed').count()
        
        # Calculate revenue
        total_revenue_result = bookings.filter(payment_status='paid').aggregate(
            total=Sum('amount_paid')
        )
        total_revenue = total_revenue_result['total'] or Decimal('0')
        
        pending_revenue_result = bookings.filter(payment_status='pending').aggregate(
            total=Sum('total_amount')
        )
        pending_revenue = pending_revenue_result['total'] or Decimal('0')
        
        # Get recent bookings
        recent_bookings = bookings.order_by('-created_at')[:10]
        recent_bookings_list = []
        for booking in recent_bookings:
            recent_bookings_list.append({
                'id': str(booking.booking_id),
                'room': f"Room {booking.room.room_number if booking.room else 'N/A'}",
                'hostel': booking.room.hostel.name if booking.room and booking.room.hostel else 'Unknown Hostel',
                'user': booking.user.username if booking.user else 'Unknown User',
                'check_in_date': booking.check_in_date.isoformat() if booking.check_in_date else '',
                'check_out_date': booking.check_out_date.isoformat() if booking.check_out_date else '',
                'status': booking.status,
                'payment_status': booking.payment_status,
                'amount': float(booking.total_amount) if booking.total_amount else 0,
                'amount_paid': float(booking.amount_paid) if booking.amount_paid else 0,
                'created_at': booking.created_at.isoformat() if booking.created_at else None,
            })
        
        # Get recent messages
        recent_messages = BookingMessage.objects.filter(
            booking__room__hostel__landlord=request.user,
            recipient=request.user
        ).order_by('-created_at')[:10]
        
        recent_messages_list = []
        for message in recent_messages:
            recent_messages_list.append({
                'id': message.id,
                'booking_id': str(message.booking.booking_id) if message.booking else 'Unknown',
                'sender': message.sender.username if message.sender else 'Unknown',
                'subject': message.subject or '',
                'message': message.content[:100] + '...' if len(message.content) > 100 else message.content,
                'is_read': message.is_read,
                'created_at': message.created_at.isoformat() if message.created_at else None,
            })
        
        # Get unread messages count
        unread_messages = BookingMessage.objects.filter(
            booking__room__hostel__landlord=request.user,
            recipient=request.user,
            is_read=False
        ).count()
        
        return JsonResponse({
            'success': True,
            'stats': {
                'total_hostels': total_hostels,
                'total_rooms': total_rooms,
                'available_rooms': available_rooms,
                'total_bookings': total_bookings,
                'pending_bookings': pending_bookings,
                'confirmed_bookings': confirmed_bookings,
                'active_bookings': active_bookings,
                'completed_bookings': completed_bookings,
                'total_revenue': float(total_revenue),
                'pending_revenue': float(pending_revenue),
                'unread_messages': unread_messages,
            },
            'recent_bookings': recent_bookings_list,
            'recent_messages': recent_messages_list,
            'hostels': [
                {
                    'id': hostel.id,
                    'name': hostel.name,
                    'location': hostel.location,
                    'total_rooms': hostel.total_rooms,
                    'available_rooms': hostel.available_rooms,
                    'average_rating': hostel.average_rating,
                    'is_verified': hostel.is_verified,
                }
                for hostel in hostels[:5]
            ]
        })
        
    except Exception as e:
        import traceback
        print(f"Error in api_landlord_dashboard: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)
# ===============================
# USER PROFILE
# ===============================

@csrf_exempt
@login_required
def api_get_profile(request):
    """Get user profile"""
    try:
        user = request.user
        
        # Get user's hostels if landlord
        hostels = []
        if Hostel.objects.filter(landlord=user).exists():
            for hostel in Hostel.objects.filter(landlord=user)[:5]:
                hostels.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'location': hostel.location,
                    'main_image': hostel.get_main_image_url,
                    'total_rooms': hostel.total_rooms,
                })
        
        # Get user's bookings
        bookings = Booking.objects.filter(user=user).order_by('-created_at')[:5]
        bookings_list = []
        for booking in bookings:
            bookings_list.append({
                'id': str(booking.booking_id),
                'hostel': booking.room.hostel.name,
                'room': f"Room {booking.room.room_number}",
                'check_in_date': booking.check_in_date.isoformat() if booking.check_in_date else None,
                'check_out_date': booking.check_out_date.isoformat() if booking.check_out_date else None,
                'status': booking.status,
                'total_amount': float(booking.total_amount),
            })
        
        profile_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'date_joined': user.date_joined.isoformat(),
            'is_landlord': Hostel.objects.filter(landlord=user).exists(),
            'hostels': hostels,
            'recent_bookings': bookings_list,
        }
        
        return JsonResponse({
            'success': True,
            'profile': profile_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_update_profile(request):
    """Update user profile"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid method'})
    
    try:
        user = request.user
        data = json.loads(request.body)
        
        # Update user fields
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            user.email = data['email']
        
        user.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Profile updated successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# SEARCH & FILTERS
# ===============================

@csrf_exempt
@require_http_methods(["GET"])
def api_search_hostels(request):
    """Advanced hostel search API"""
    try:
        # Get search parameters
        query = request.GET.get('q', '')
        location = request.GET.get('location', '')
        min_price = request.GET.get('min_price')
        max_price = request.GET.get('max_price')
        room_type = request.GET.get('room_type')
        amenities = request.GET.getlist('amenities')
        check_in = request.GET.get('check_in')
        check_out = request.GET.get('check_out')
        
        # Start with active hostels
        hostels = Hostel.objects.filter(is_active=True)
        
        # Apply text search
        if query:
            hostels = hostels.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(location__icontains=query) |
                Q(amenities__icontains=query)
            )
        
        # Apply location filter
        if location:
            hostels = hostels.filter(location__icontains=location)
        
        # Apply price filters
        if min_price:
            try:
                hostels = hostels.filter(min_price__gte=Decimal(min_price))
            except:
                pass
        
        if max_price:
            try:
                hostels = hostels.filter(max_price__lte=Decimal(max_price))
            except:
                pass
        
        # Apply room type filter
        if room_type:
            hostels = hostels.filter(rooms__room_type=room_type).distinct()
        
        # Apply date filters (availability check)
        if check_in and check_out:
            try:
                check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
                check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
                
                # Find hostels with available rooms for these dates
                available_hostel_ids = []
                for hostel in hostels:
                    # Check if any room in this hostel is available for the dates
                    available_rooms = hostel.rooms.filter(is_available=True)
                    for room in available_rooms:
                        # Check for conflicting bookings
                        conflicting = Booking.objects.filter(
                            room=room,
                            check_in_date__lt=check_out_date,
                            check_out_date__gt=check_in_date,
                            status__in=['pending', 'confirmed', 'active']
                        ).exists()
                        if not conflicting:
                            available_hostel_ids.append(hostel.id)
                            break
                
                hostels = hostels.filter(id__in=available_hostel_ids)
            except:
                pass
        
        # Ordering
        order_by = request.GET.get('order_by', 'relevance')
        if order_by == 'price_asc':
            hostels = hostels.order_by('min_price')
        elif order_by == 'price_desc':
            hostels = hostels.order_by('-max_price')
        elif order_by == 'rating':
            hostels = hostels.order_by('-average_rating')
        elif order_by == 'reviews':
            hostels = hostels.order_by('-review_count')
        elif order_by == 'newest':
            hostels = hostels.order_by('-created_at')
        
        # Paginate
        paginated = paginate_data(request, hostels, per_page=12)
        
        # Prepare response data
        hostel_list = []
        for hostel in paginated['items']:
            hostel_list.append({
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description[:150] + '...' if hostel.description and len(hostel.description) > 150 else (hostel.description or ''),
                'location': hostel.location,
                'main_image': hostel.get_main_image_url,
                'min_price': float(hostel.min_price),
                'max_price': float(hostel.max_price),
                'average_rating': hostel.average_rating,
                'review_count': hostel.review_count,
                'total_rooms': hostel.total_rooms,
                'available_rooms': hostel.available_rooms,
                'is_verified': hostel.is_verified,
                'amenities': hostel.get_amenities_list()[:5],  # First 5 amenities
            })
        
        return JsonResponse({
            'success': True,
            'hostels': hostel_list,
            'pagination': paginated,
            'search_params': {
                'query': query,
                'location': location,
                'min_price': min_price,
                'max_price': max_price,
                'room_type': room_type,
                'check_in': check_in,
                'check_out': check_out,
                'order_by': order_by,
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ===============================
# SYSTEM STATS
# ===============================

@csrf_exempt
@require_http_methods(["GET"])
def api_system_stats(request):
    """Get system statistics"""
    try:
        # Hostel statistics
        total_hostels = Hostel.objects.count()
        active_hostels = Hostel.objects.filter(is_active=True).count()
        verified_hostels = Hostel.objects.filter(is_verified=True).count()
        
        # Room statistics
        total_rooms = Room.objects.count()
        available_rooms = Room.objects.filter(is_available=True).count()
        
        # Booking statistics
        total_bookings = Booking.objects.count()
        active_bookings = Booking.objects.filter(status='active').count()
        pending_bookings = Booking.objects.filter(status='pending').count()
        
        # User statistics
        total_users = User.objects.count()
        landlords = User.objects.filter(managed_hostels__isnull=False).distinct().count()
        
        # Revenue statistics
        total_revenue = Booking.objects.filter(payment_status='paid').aggregate(
            total=Sum('amount_paid')
        )['total'] or 0
        
        stats = {
            'hostels': {
                'total': total_hostels,
                'active': active_hostels,
                'verified': verified_hostels,
            },
            'rooms': {
                'total': total_rooms,
                'available': available_rooms,
                'occupied': total_rooms - available_rooms,
            },
            'bookings': {
                'total': total_bookings,
                'active': active_bookings,
                'pending': pending_bookings,
                'completed': Booking.objects.filter(status='completed').count(),
            },
            'users': {
                'total': total_users,
                'landlords': landlords,
                'regular': total_users - landlords,
            },
            'revenue': {
                'total': float(total_revenue),
                'monthly': float(total_revenue / 12 if total_revenue > 0 else 0),
            }
        }
        
        return JsonResponse({
            'success': True,
            'stats': stats,
            'timestamp': timezone.now().isoformat(),
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# views.py - Free mapping services
import requests
import json
import time
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from django.shortcuts import get_object_or_404
import math

# ======================
# FREE GEOCODING SERVICE
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_free_geocode(request):
    """
    Free geocoding using OpenStreetMap Nominatim
    No API key required, but must follow usage policy
    """
    query = request.GET.get('q', '')
    
    if not query or len(query) < 3:
        return JsonResponse({
            'success': False,
            'message': 'Please provide a location query (minimum 3 characters)'
        }, status=400)
    
    # Check cache first
    cache_key = f'geocode_{hash(query)}'
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return JsonResponse({
            'success': True,
            'cached': True,
            'locations': cached_result
        })
    
    # Rate limiting: 1 request per second for Nominatim
    last_request = cache.get('nominatim_last_request')
    if last_request:
        time_since = time.time() - last_request
        if time_since < 1.1:  # 1 second + small buffer
            time.sleep(1.1 - time_since)
    
    try:
        # Use OpenStreetMap Nominatim (completely free)
        headers = {
            'User-Agent': 'HostelHub/1.0 (contact@hostelhub.com)',  # REQUIRED for Nominatim
            'Accept': 'application/json',
            'Accept-Language': 'en',  # Return results in English
        }
        
        params = {
            'q': query,
            'format': 'json',
            'addressdetails': 1,
            'limit': 10,  # Limit results
            'countrycodes': 'ke',  # Focus on Kenya (optional)
            'viewbox': '33.5,-5.0,42.0,0.0',  # Rough bounding box for Kenya
            'bounded': 1,
        }
        
        response = requests.get(
            'https://nominatim.openstreetmap.org/search',
            params=params,
            headers=headers,
            timeout=10
        )
        
        cache.set('nominatim_last_request', time.time(), 2)
        
        if response.status_code == 200:
            results = response.json()
            
            formatted_results = []
            for result in results[:5]:  # Limit to 5 best results
                address = result.get('address', {})
                
                # Build a nice display name
                display_parts = []
                if address.get('road'):
                    display_parts.append(address['road'])
                if address.get('suburb'):
                    display_parts.append(address['suburb'])
                if address.get('city') or address.get('town') or address.get('village'):
                    display_parts.append(address.get('city') or address.get('town') or address.get('village'))
                if address.get('county'):
                    display_parts.append(address['county'])
                if address.get('country'):
                    display_parts.append(address['country'])
                
                display_name = ', '.join(display_parts) if display_parts else result.get('display_name', '')
                
                formatted_results.append({
                    'display_name': display_name,
                    'latitude': float(result['lat']),
                    'longitude': float(result['lon']),
                    'importance': result.get('importance', 0),
                    'address': address,
                    'type': result.get('type', ''),
                    'class': result.get('class', ''),
                })
            
            # Cache for 24 hours (Nominatim allows caching)
            cache.set(cache_key, formatted_results, 24 * 60 * 60)
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'nominatim',
                'locations': formatted_results,
                'attribution': '© OpenStreetMap contributors'
            })
        else:
            # Fallback to Photon (also free)
            return fallback_photon_geocode(query)
            
    except requests.exceptions.Timeout:
        return JsonResponse({
            'success': False,
            'message': 'Geocoding service timeout. Please try again.'
        }, status=504)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Geocoding error: {str(e)}'
        }, status=500)

def fallback_photon_geocode(query):
    """Fallback geocoding service using Photon (Komoot)"""
    try:
        headers = {
            'User-Agent': 'HostelHub/1.0',
            'Accept': 'application/json',
        }
        
        params = {
            'q': query,
            'limit': 5,
            'lang': 'en',
        }
        
        response = requests.get(
            'https://photon.komoot.io/api/',
            params=params,
            headers=headers,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            features = data.get('features', [])
            
            formatted_results = []
            for feature in features[:5]:
                props = feature.get('properties', {})
                coords = feature.get('geometry', {}).get('coordinates', [0, 0])
                
                formatted_results.append({
                    'display_name': props.get('name', '') + ', ' + props.get('country', ''),
                    'latitude': coords[1],
                    'longitude': coords[0],
                    'address': {
                        'city': props.get('city'),
                        'country': props.get('country'),
                        'postcode': props.get('postcode'),
                    },
                    'type': 'photon_fallback',
                })
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'photon',
                'locations': formatted_results,
                'attribution': '© OpenStreetMap contributors, © Komoot'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'All geocoding services failed'
            }, status=503)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Fallback geocoding failed: {str(e)}'
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_reverse_geocode(request):
    """Free reverse geocoding (coordinates to address)"""
    lat = request.GET.get('lat')
    lng = request.GET.get('lng')
    
    if not lat or not lng:
        return JsonResponse({
            'success': False,
            'message': 'Latitude and longitude required'
        }, status=400)
    
    # Cache key
    cache_key = f'reverse_geocode_{lat}_{lng}'
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return JsonResponse({
            'success': True,
            'cached': True,
            'location': cached_result
        })
    
    # Rate limiting
    last_request = cache.get('nominatim_last_request')
    if last_request:
        time_since = time.time() - last_request
        if time_since < 1.1:
            time.sleep(1.1 - time_since)
    
    try:
        headers = {
            'User-Agent': 'HostelHub/1.0 (contact@hostelhub.com)',
            'Accept': 'application/json',
        }
        
        params = {
            'lat': lat,
            'lon': lng,
            'format': 'json',
            'addressdetails': 1,
            'zoom': 18,  # Detailed address
        }
        
        response = requests.get(
            'https://nominatim.openstreetmap.org/reverse',
            params=params,
            headers=headers,
            timeout=10
        )
        
        cache.set('nominatim_last_request', time.time(), 2)
        
        if response.status_code == 200:
            result = response.json()
            address = result.get('address', {})
            
            # Build display name
            display_parts = []
            if address.get('road'):
                display_parts.append(address['road'])
            if address.get('suburb'):
                display_parts.append(address['suburb'])
            if address.get('city') or address.get('town') or address.get('village'):
                display_parts.append(address.get('city') or address.get('town') or address.get('village'))
            if address.get('county'):
                display_parts.append(address['county'])
            if address.get('country'):
                display_parts.append(address['country'])
            
            location_data = {
                'display_name': ', '.join(display_parts) if display_parts else result.get('display_name', ''),
                'latitude': lat,
                'longitude': lng,
                'address': address,
                'type': result.get('type', ''),
            }
            
            # Cache for 30 days (reverse geocoding doesn't change often)
            cache.set(cache_key, location_data, 30 * 24 * 60 * 60)
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'nominatim',
                'location': location_data
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Reverse geocoding failed'
            }, status=response.status_code)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Reverse geocoding error: {str(e)}'
        }, status=500)

# ======================
# FREE ROUTING SERVICE
# ======================

@csrf_exempt
@require_http_methods(["POST"])
def api_free_calculate_route(request):
    """
    Free routing using OSRM (Open Source Routing Machine)
    Completely free, no API key, unlimited requests
    """
    try:
        data = json.loads(request.body)
        start_lat = float(data.get('start_lat', 0))
        start_lng = float(data.get('start_lng', 0))
        end_lat = float(data.get('end_lat', 0))
        end_lng = float(data.get('end_lng', 0))
        profile = data.get('profile', 'driving')
        
        # Validate coordinates
        if not all([-90 <= start_lat <= 90, -180 <= start_lng <= 180,
                    -90 <= end_lat <= 90, -180 <= end_lng <= 180]):
            return JsonResponse({
                'success': False,
                'message': 'Invalid coordinates'
            }, status=400)
        
        # Check cache first
        cache_key = f'route_{start_lat}_{start_lng}_{end_lat}_{end_lng}_{profile}'
        cached_route = cache.get(cache_key)
        
        if cached_route:
            return JsonResponse({
                'success': True,
                'cached': True,
                'service': 'osrm',
                'route': cached_route
            })
        
        # Map profile to OSRM profile
        profile_map = {
            'driving': 'car',
            'walking': 'foot',
            'cycling': 'bike',
        }
        osrm_profile = profile_map.get(profile, 'car')
        
        # Build OSRM URL (completely free public instance)
        url = f'https://router.project-osrm.org/route/v1/{osrm_profile}/{start_lng},{start_lat};{end_lng},{end_lat}'
        
        params = {
            'overview': 'full',  # Get full geometry
            'geometries': 'geojson',  # GeoJSON format
            'steps': 'true',  # Include turn-by-turn instructions
            'annotations': 'true',  # Include additional annotations
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('code') == 'Ok' and data.get('routes'):
                route = data['routes'][0]
                geometry = route.get('geometry', {})
                legs = route.get('legs', [])
                
                # Extract instructions
                instructions = []
                if legs:
                    for step in legs[0].get('steps', []):
                        instructions.append({
                            'instruction': step.get('maneuver', {}).get('instruction', ''),
                            'distance': step.get('distance', 0),
                            'duration': step.get('duration', 0),
                        })
                
                # Format route data
                route_data = {
                    'distance': route.get('distance', 0),  # meters
                    'duration': route.get('duration', 0),  # seconds
                    'geometry': geometry,  # GeoJSON LineString
                    'instructions': instructions,
                    'summary': route.get('summary', ''),
                    'weight': route.get('weight', 0),
                    'weight_name': route.get('weight_name', ''),
                }
                
                # Cache for 7 days (routes don't change often)
                cache.set(cache_key, route_data, 7 * 24 * 60 * 60)
                
                # Also save to database for analytics
                try:
                    from .models import RouteRequest
                    RouteRequest.objects.create(
                        start_latitude=start_lat,
                        start_longitude=start_lng,
                        end_latitude=end_lat,
                        end_longitude=end_lng,
                        route_type=profile,
                        distance_meters=int(route.get('distance', 0)),
                        duration_seconds=int(route.get('duration', 0)),
                        route_geometry=json.dumps(geometry),
                        route_instructions=json.dumps(instructions),
                    )
                except:
                    pass  # Ignore DB errors for caching
                
                return JsonResponse({
                    'success': True,
                    'cached': False,
                    'service': 'osrm',
                    'route': route_data,
                    'attribution': '© OpenStreetMap contributors, routing by OSRM'
                })
            else:
                # Fallback to straight-line calculation
                return fallback_straight_line_route(start_lat, start_lng, end_lat, end_lng, profile)
        else:
            return JsonResponse({
                'success': False,
                'message': f'Routing service error: {response.status_code}'
            }, status=response.status_code)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Routing error: {str(e)}'
        }, status=500)

def fallback_straight_line_route(start_lat, start_lng, end_lat, end_lng, profile):
    """Fallback: Calculate straight line distance and estimated time"""
    # Haversine formula for distance
    R = 6371000  # Earth radius in meters
    
    lat1 = math.radians(start_lat)
    lon1 = math.radians(start_lng)
    lat2 = math.radians(end_lat)
    lon2 = math.radians(end_lng)
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c  # meters
    
    # Estimated speed based on profile
    speed_ms = {
        'driving': 12.5,  # 45 km/h average
        'walking': 1.4,   # 5 km/h
        'cycling': 4.2,   # 15 km/h
    }.get(profile, 1.4)
    
    duration = distance / speed_ms  # seconds
    
    # Create simple straight line geometry
    geometry = {
        'type': 'LineString',
        'coordinates': [
            [start_lng, start_lat],
            [end_lng, end_lat]
        ]
    }
    
    route_data = {
        'distance': distance,
        'duration': duration,
        'geometry': geometry,
        'instructions': [{
            'instruction': 'Follow straight line to destination',
            'distance': distance,
            'duration': duration,
        }],
        'summary': 'Straight line approximation',
        'note': 'Using fallback calculation. OSRM service may be unavailable.',
    }
    
    return JsonResponse({
        'success': True,
        'cached': False,
        'service': 'fallback',
        'route': route_data,
        'warning': 'Using approximate straight-line route'
    })

# ======================
# FREE MAP DATA SERVICES
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_free_hostel_locations(request):
    """Get all hostel locations for the map"""
    try:
        from .models import Hostel, MapSettings
        
        hostels = Hostel.objects.filter(
            is_active=True,
            latitude__isnull=False,
            longitude__isnull=False
        ).select_related('landlord')
        
        hostel_data = []
        for hostel in hostels:
            hostel_data.append({
                'id': hostel.id,
                'name': hostel.name,
                'latitude': float(hostel.latitude),
                'longitude': float(hostel.longitude),
                'location': hostel.location,
                'price': float(hostel.min_price),
                'available_rooms': hostel.available_rooms,
                'rating': hostel.average_rating or 0,
                'is_verified': hostel.is_verified,
                'main_image': hostel.get_main_image_url,
                'marker_color': hostel.map_marker_color or '#4361ee',
                'marker_icon': hostel.marker_icon,
                'has_parking': hostel.has_parking,
                'description': hostel.description[:100] + '...' if len(hostel.description) > 100 else hostel.description,
            })
        
        # Get map settings
        map_settings = MapSettings.load()
        
        return JsonResponse({
            'success': True,
            'hostels': hostel_data,
            'map_settings': {
                'center': {
                    'lat': float(map_settings.default_latitude),
                    'lng': float(map_settings.default_longitude),
                },
                'zoom': map_settings.default_zoom,
                'provider': map_settings.map_provider,
                'cluster_markers': map_settings.cluster_markers,
            },
            'attribution': 'Map data © OpenStreetMap contributors'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_nearby_hostels(request):
    """Find hostels near a location (free calculation)"""
    try:
        lat = float(request.GET.get('lat', DEFAULT_MAP_CENTER['lat']))
        lng = float(request.GET.get('lng', DEFAULT_MAP_CENTER['lng']))
        radius = float(request.GET.get('radius', 5))  # kilometers
        
        from .models import Hostel
        
        hostels = Hostel.objects.filter(
            is_active=True,
            latitude__isnull=False,
            longitude__isnull=False
        )
        
        nearby_hostels = []
        for hostel in hostels:
            # Calculate distance using Haversine formula
            distance = haversine_distance(
                lat, lng,
                float(hostel.latitude), float(hostel.longitude)
            )
            
            if distance <= radius:
                nearby_hostels.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'latitude': float(hostel.latitude),
                    'longitude': float(hostel.longitude),
                    'distance_km': round(distance, 2),
                    'price': float(hostel.min_price),
                    'available_rooms': hostel.available_rooms,
                    'rating': hostel.average_rating or 0,
                    'main_image': hostel.get_main_image_url,
                })
        
        # Sort by distance
        nearby_hostels.sort(key=lambda x: x['distance_km'])
        
        return JsonResponse({
            'success': True,
            'center': {'lat': lat, 'lng': lng},
            'radius_km': radius,
            'hostels': nearby_hostels,
            'count': len(nearby_hostels)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points in kilometers"""
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

@csrf_exempt
@require_http_methods(["GET"])
def api_free_landmarks(request):
    """Get nearby landmarks for routing"""
    try:
        lat = float(request.GET.get('lat', DEFAULT_MAP_CENTER['lat']))
        lng = float(request.GET.get('lng', DEFAULT_MAP_CENTER['lng']))
        radius = float(request.GET.get('radius', 2))  # kilometers
        
        from .models import Landmark
        
        landmarks = Landmark.objects.filter(
            is_verified=True,
            latitude__isnull=False,
            longitude__isnull=False
        )
        
        nearby_landmarks = []
        for landmark in landmarks:
            distance = haversine_distance(
                lat, lng,
                float(landmark.latitude), float(landmark.longitude)
            )
            
            if distance <= radius:
                nearby_landmarks.append({
                    'id': landmark.id,
                    'name': landmark.name,
                    'type': landmark.landmark_type,
                    'type_display': landmark.get_landmark_type_display(),
                    'latitude': float(landmark.latitude),
                    'longitude': float(landmark.longitude),
                    'address': landmark.address,
                    'distance_km': round(distance, 2),
                })
        
        # Sort by distance
        nearby_landmarks.sort(key=lambda x: x['distance_km'])
        
        return JsonResponse({
            'success': True,
            'landmarks': nearby_landmarks,
            'count': len(nearby_landmarks)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_map_tiles(request):
    """Get available free map tile providers"""
    providers = []
    
    for key, config in settings.MAP_SETTINGS.items():
        providers.append({
            'id': key,
            'name': key.replace('_', ' ').title(),
            'url': config['tile_url'],
            'attribution': config['attribution'],
            'max_zoom': config.get('max_zoom', 19),
        })
    
    return JsonResponse({
        'success': True,
        'providers': providers,
        'default': 'openstreetmap'
    })

# ======================
# USER LOCATION SERVICES
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_user_location(request):
    """Get user's current location (browser geolocation)"""
    # This just returns the endpoint info - actual location is handled in browser
    return JsonResponse({
        'success': True,
        'supported': True,
        'permission_required': True,
        'accuracy_options': {
            'high': 'High accuracy (GPS)',
            'low': 'Low accuracy (IP-based)',
        }
    })

@csrf_exempt
@require_http_methods(["POST"])
def api_save_user_location(request):
    """Save user's location for future use"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        data = json.loads(request.body)
        name = data.get('name', 'My Location')
        address = data.get('address', '')
        lat = data.get('latitude')
        lng = data.get('longitude')
        
        if not lat or not lng:
            return JsonResponse({
                'success': False,
                'message': 'Coordinates required'
            }, status=400)
        
        from .models import UserSavedLocation
        
        # Check if location with this name already exists
        existing = UserSavedLocation.objects.filter(
            user=request.user,
            name=name
        ).first()
        
        if existing:
            existing.latitude = lat
            existing.longitude = lng
            existing.address = address
            existing.save()
        else:
            UserSavedLocation.objects.create(
                user=request.user,
                name=name,
                address=address,
                latitude=lat,
                longitude=lng,
                location_type=data.get('type', 'other')
            )
        
        return JsonResponse({
            'success': True,
            'message': 'Location saved successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_user_saved_locations(request):
    """Get user's saved locations"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        from .models import UserSavedLocation
        
        locations = UserSavedLocation.objects.filter(user=request.user)
        
        locations_list = []
        for loc in locations:
            locations_list.append({
                'id': loc.id,
                'name': loc.name,
                'address': loc.address,
                'latitude': float(loc.latitude),
                'longitude': float(loc.longitude),
                'type': loc.location_type,
                'is_default': loc.is_default_start,
                'created_at': loc.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'locations': locations_list
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# BATCH GEOCODING FOR HOSTELS
# ======================

@csrf_exempt
@require_http_methods(["POST"])
def api_batch_geocode_hostels(request):
    """Batch geocode hostels without coordinates"""
    if not request.user.is_staff:
        return JsonResponse({
            'success': False,
            'message': 'Staff access required'
        }, status=403)
    
    try:
        from .models import Hostel
        
        hostels = Hostel.objects.filter(
            latitude__isnull=True,
            longitude__isnull=True,
            location__isnull=False
        )[:10]  # Limit to 10 per request
        
        geocoded = []
        failed = []
        
        for hostel in hostels:
            try:
                # Rate limiting
                time.sleep(1.1)  # Respect Nominatim's 1 request per second
                
                headers = {
                    'User-Agent': 'HostelHub/1.0 (admin@hostelhub.com)',
                    'Accept': 'application/json',
                }
                
                params = {
                    'q': hostel.location,
                    'format': 'json',
                    'limit': 1,
                    'countrycodes': 'ke',
                }
                
                response = requests.get(
                    'https://nominatim.openstreetmap.org/search',
                    params=params,
                    headers=headers,
                    timeout=5
                )
                
                if response.status_code == 200:
                    results = response.json()
                    if results:
                        result = results[0]
                        hostel.latitude = result['lat']
                        hostel.longitude = result['lon']
                        hostel.geocoding_source = 'nominatim_batch'
                        hostel.save()
                        
                        geocoded.append({
                            'id': hostel.id,
                            'name': hostel.name,
                            'location': hostel.location,
                            'latitude': hostel.latitude,
                            'longitude': hostel.longitude,
                        })
                    else:
                        failed.append({
                            'id': hostel.id,
                            'name': hostel.name,
                            'location': hostel.location,
                            'reason': 'No results found'
                        })
                else:
                    failed.append({
                        'id': hostel.id,
                        'name': hostel.name,
                        'location': hostel.location,
                        'reason': f'API error: {response.status_code}'
                    })
                    
            except Exception as e:
                failed.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'location': hostel.location,
                    'reason': str(e)
                })
                continue
        
        return JsonResponse({
            'success': True,
            'geocoded': geocoded,
            'failed': failed,
            'total_processed': len(geocoded) + len(failed),
            'next_step': 'Run again if more hostels need geocoding'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# ROUTE VISUALIZATION
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_hostel_routes(request, hostel_id):
    """Get all saved routes to a hostel"""
    try:
        from .models import Hostel, HostelRoute
        
        hostel = get_object_or_404(Hostel, id=hostel_id)
        routes = HostelRoute.objects.filter(hostel=hostel, is_public=True)
        
        routes_list = []
        for route in routes:
            routes_list.append({
                'id': route.id,
                'name': route.name,
                'description': route.description,
                'start_name': route.start_name,
                'start_address': route.start_address,
                'start_latitude': float(route.start_latitude) if route.start_latitude else None,
                'start_longitude': float(route.start_longitude) if route.start_longitude else None,
                'distance_km': route.distance_km,
                'duration_minutes': route.duration_minutes,
                'route_type': route.route_type,
                'geometry': route.get_route_geometry_json(),
                'instructions': route.get_route_instructions_list(),
                'is_public': route.is_public,
                'created_by': route.created_by.username if route.created_by else 'System',
                'created_at': route.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'hostel': {
                'id': hostel.id,
                'name': hostel.name,
                'latitude': float(hostel.latitude) if hostel.latitude else None,
                'longitude': float(hostel.longitude) if hostel.longitude else None,
            },
            'routes': routes_list
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def api_save_route(request):
    """Save a calculated route"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        data = json.loads(request.body)
        hostel_id = data.get('hostel_id')
        name = data.get('name', 'My Route')
        description = data.get('description', '')
        route_data = data.get('route_data', {})
        
        if not hostel_id or not route_data:
            return JsonResponse({
                'success': False,
                'message': 'Hostel ID and route data required'
            }, status=400)
        
        from .models import Hostel, HostelRoute
        
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        route = HostelRoute.objects.create(
            hostel=hostel,
            name=name,
            description=description,
            start_name=data.get('start_name', 'Start Point'),
            start_address=data.get('start_address', ''),
            start_latitude=data.get('start_latitude'),
            start_longitude=data.get('start_longitude'),
            distance_meters=route_data.get('distance', 0),
            duration_seconds=route_data.get('duration', 0),
            route_type=data.get('route_type', 'foot'),
            route_geometry=json.dumps(route_data.get('geometry', {})),
            route_instructions=json.dumps(route_data.get('instructions', [])),
            is_public=data.get('is_public', False),
            created_by=request.user,
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Route saved successfully',
            'route_id': route.id
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# MAP STATISTICS
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_map_statistics(request):
    """Get statistics about the map data"""
    try:
        from .models import Hostel, Landmark, RouteRequest, UserSavedLocation
        
        stats = {
            'hostels': {
                'total': Hostel.objects.count(),
                'with_coordinates': Hostel.objects.filter(latitude__isnull=False).count(),
                'verified': Hostel.objects.filter(is_verified=True).count(),
                'active': Hostel.objects.filter(is_active=True).count(),
            },
            'landmarks': {
                'total': Landmark.objects.count(),
                'verified': Landmark.objects.filter(is_verified=True).count(),
            },
            'routing': {
                'cached_routes': RouteRequest.objects.count(),
                'total_hits': RouteRequest.objects.aggregate(models.Sum('hits'))['hits__sum'] or 0,
            },
            'users': {
                'saved_locations': UserSavedLocation.objects.count() if request.user.is_staff else 'N/A',
            }
        }
        
        return JsonResponse({
            'success': True,
            'stats': stats,
            'services': {
                'geocoding': 'OpenStreetMap Nominatim (free)',
                'routing': 'OSRM (free)',
                'tiles': 'OpenStreetMap (free)',
                'rate_limits': 'Unlimited for OSRM, 1/sec for Nominatim',
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)
# views.py - Free mapping services
import requests
import json
import time
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from django.shortcuts import get_object_or_404
import math

# ======================
# FREE GEOCODING SERVICE
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_free_geocode(request):
    """
    Free geocoding using OpenStreetMap Nominatim
    No API key required, but must follow usage policy
    """
    query = request.GET.get('q', '')
    
    if not query or len(query) < 3:
        return JsonResponse({
            'success': False,
            'message': 'Please provide a location query (minimum 3 characters)'
        }, status=400)
    
    # Check cache first
    cache_key = f'geocode_{hash(query)}'
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return JsonResponse({
            'success': True,
            'cached': True,
            'locations': cached_result
        })
    
    # Rate limiting: 1 request per second for Nominatim
    last_request = cache.get('nominatim_last_request')
    if last_request:
        time_since = time.time() - last_request
        if time_since < 1.1:  # 1 second + small buffer
            time.sleep(1.1 - time_since)
    
    try:
        # Use OpenStreetMap Nominatim (completely free)
        headers = {
            'User-Agent': 'HostelHub/1.0 (contact@hostelhub.com)',  # REQUIRED for Nominatim
            'Accept': 'application/json',
            'Accept-Language': 'en',  # Return results in English
        }
        
        params = {
            'q': query,
            'format': 'json',
            'addressdetails': 1,
            'limit': 10,  # Limit results
            'countrycodes': 'ke',  # Focus on Kenya (optional)
            'viewbox': '33.5,-5.0,42.0,0.0',  # Rough bounding box for Kenya
            'bounded': 1,
        }
        
        response = requests.get(
            'https://nominatim.openstreetmap.org/search',
            params=params,
            headers=headers,
            timeout=10
        )
        
        cache.set('nominatim_last_request', time.time(), 2)
        
        if response.status_code == 200:
            results = response.json()
            
            formatted_results = []
            for result in results[:5]:  # Limit to 5 best results
                address = result.get('address', {})
                
                # Build a nice display name
                display_parts = []
                if address.get('road'):
                    display_parts.append(address['road'])
                if address.get('suburb'):
                    display_parts.append(address['suburb'])
                if address.get('city') or address.get('town') or address.get('village'):
                    display_parts.append(address.get('city') or address.get('town') or address.get('village'))
                if address.get('county'):
                    display_parts.append(address['county'])
                if address.get('country'):
                    display_parts.append(address['country'])
                
                display_name = ', '.join(display_parts) if display_parts else result.get('display_name', '')
                
                formatted_results.append({
                    'display_name': display_name,
                    'latitude': float(result['lat']),
                    'longitude': float(result['lon']),
                    'importance': result.get('importance', 0),
                    'address': address,
                    'type': result.get('type', ''),
                    'class': result.get('class', ''),
                })
            
            # Cache for 24 hours (Nominatim allows caching)
            cache.set(cache_key, formatted_results, 24 * 60 * 60)
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'nominatim',
                'locations': formatted_results,
                'attribution': '© OpenStreetMap contributors'
            })
        else:
            # Fallback to Photon (also free)
            return fallback_photon_geocode(query)
            
    except requests.exceptions.Timeout:
        return JsonResponse({
            'success': False,
            'message': 'Geocoding service timeout. Please try again.'
        }, status=504)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Geocoding error: {str(e)}'
        }, status=500)

def fallback_photon_geocode(query):
    """Fallback geocoding service using Photon (Komoot)"""
    try:
        headers = {
            'User-Agent': 'HostelHub/1.0',
            'Accept': 'application/json',
        }
        
        params = {
            'q': query,
            'limit': 5,
            'lang': 'en',
        }
        
        response = requests.get(
            'https://photon.komoot.io/api/',
            params=params,
            headers=headers,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            features = data.get('features', [])
            
            formatted_results = []
            for feature in features[:5]:
                props = feature.get('properties', {})
                coords = feature.get('geometry', {}).get('coordinates', [0, 0])
                
                formatted_results.append({
                    'display_name': props.get('name', '') + ', ' + props.get('country', ''),
                    'latitude': coords[1],
                    'longitude': coords[0],
                    'address': {
                        'city': props.get('city'),
                        'country': props.get('country'),
                        'postcode': props.get('postcode'),
                    },
                    'type': 'photon_fallback',
                })
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'photon',
                'locations': formatted_results,
                'attribution': '© OpenStreetMap contributors, © Komoot'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'All geocoding services failed'
            }, status=503)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Fallback geocoding failed: {str(e)}'
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_reverse_geocode(request):
    """Free reverse geocoding (coordinates to address)"""
    lat = request.GET.get('lat')
    lng = request.GET.get('lng')
    
    if not lat or not lng:
        return JsonResponse({
            'success': False,
            'message': 'Latitude and longitude required'
        }, status=400)
    
    # Cache key
    cache_key = f'reverse_geocode_{lat}_{lng}'
    cached_result = cache.get(cache_key)
    
    if cached_result:
        return JsonResponse({
            'success': True,
            'cached': True,
            'location': cached_result
        })
    
    # Rate limiting
    last_request = cache.get('nominatim_last_request')
    if last_request:
        time_since = time.time() - last_request
        if time_since < 1.1:
            time.sleep(1.1 - time_since)
    
    try:
        headers = {
            'User-Agent': 'HostelHub/1.0 (contact@hostelhub.com)',
            'Accept': 'application/json',
        }
        
        params = {
            'lat': lat,
            'lon': lng,
            'format': 'json',
            'addressdetails': 1,
            'zoom': 18,  # Detailed address
        }
        
        response = requests.get(
            'https://nominatim.openstreetmap.org/reverse',
            params=params,
            headers=headers,
            timeout=10
        )
        
        cache.set('nominatim_last_request', time.time(), 2)
        
        if response.status_code == 200:
            result = response.json()
            address = result.get('address', {})
            
            # Build display name
            display_parts = []
            if address.get('road'):
                display_parts.append(address['road'])
            if address.get('suburb'):
                display_parts.append(address['suburb'])
            if address.get('city') or address.get('town') or address.get('village'):
                display_parts.append(address.get('city') or address.get('town') or address.get('village'))
            if address.get('county'):
                display_parts.append(address['county'])
            if address.get('country'):
                display_parts.append(address['country'])
            
            location_data = {
                'display_name': ', '.join(display_parts) if display_parts else result.get('display_name', ''),
                'latitude': lat,
                'longitude': lng,
                'address': address,
                'type': result.get('type', ''),
            }
            
            # Cache for 30 days (reverse geocoding doesn't change often)
            cache.set(cache_key, location_data, 30 * 24 * 60 * 60)
            
            return JsonResponse({
                'success': True,
                'cached': False,
                'service': 'nominatim',
                'location': location_data
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Reverse geocoding failed'
            }, status=response.status_code)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Reverse geocoding error: {str(e)}'
        }, status=500)

# ======================
# FREE ROUTING SERVICE
# ======================

@csrf_exempt
@require_http_methods(["POST"])
def api_free_calculate_route(request):
    """
    Free routing using OSRM (Open Source Routing Machine)
    Completely free, no API key, unlimited requests
    """
    try:
        data = json.loads(request.body)
        start_lat = float(data.get('start_lat', 0))
        start_lng = float(data.get('start_lng', 0))
        end_lat = float(data.get('end_lat', 0))
        end_lng = float(data.get('end_lng', 0))
        profile = data.get('profile', 'driving')
        
        # Validate coordinates
        if not all([-90 <= start_lat <= 90, -180 <= start_lng <= 180,
                    -90 <= end_lat <= 90, -180 <= end_lng <= 180]):
            return JsonResponse({
                'success': False,
                'message': 'Invalid coordinates'
            }, status=400)
        
        # Check cache first
        cache_key = f'route_{start_lat}_{start_lng}_{end_lat}_{end_lng}_{profile}'
        cached_route = cache.get(cache_key)
        
        if cached_route:
            return JsonResponse({
                'success': True,
                'cached': True,
                'service': 'osrm',
                'route': cached_route
            })
        
        # Map profile to OSRM profile
        profile_map = {
            'driving': 'car',
            'walking': 'foot',
            'cycling': 'bike',
        }
        osrm_profile = profile_map.get(profile, 'car')
        
        # Build OSRM URL (completely free public instance)
        url = f'https://router.project-osrm.org/route/v1/{osrm_profile}/{start_lng},{start_lat};{end_lng},{end_lat}'
        
        params = {
            'overview': 'full',  # Get full geometry
            'geometries': 'geojson',  # GeoJSON format
            'steps': 'true',  # Include turn-by-turn instructions
            'annotations': 'true',  # Include additional annotations
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('code') == 'Ok' and data.get('routes'):
                route = data['routes'][0]
                geometry = route.get('geometry', {})
                legs = route.get('legs', [])
                
                # Extract instructions
                instructions = []
                if legs:
                    for step in legs[0].get('steps', []):
                        instructions.append({
                            'instruction': step.get('maneuver', {}).get('instruction', ''),
                            'distance': step.get('distance', 0),
                            'duration': step.get('duration', 0),
                        })
                
                # Format route data
                route_data = {
                    'distance': route.get('distance', 0),  # meters
                    'duration': route.get('duration', 0),  # seconds
                    'geometry': geometry,  # GeoJSON LineString
                    'instructions': instructions,
                    'summary': route.get('summary', ''),
                    'weight': route.get('weight', 0),
                    'weight_name': route.get('weight_name', ''),
                }
                
                # Cache for 7 days (routes don't change often)
                cache.set(cache_key, route_data, 7 * 24 * 60 * 60)
                
                # Also save to database for analytics
                try:
                    from .models import RouteRequest
                    RouteRequest.objects.create(
                        start_latitude=start_lat,
                        start_longitude=start_lng,
                        end_latitude=end_lat,
                        end_longitude=end_lng,
                        route_type=profile,
                        distance_meters=int(route.get('distance', 0)),
                        duration_seconds=int(route.get('duration', 0)),
                        route_geometry=json.dumps(geometry),
                        route_instructions=json.dumps(instructions),
                    )
                except:
                    pass  # Ignore DB errors for caching
                
                return JsonResponse({
                    'success': True,
                    'cached': False,
                    'service': 'osrm',
                    'route': route_data,
                    'attribution': '© OpenStreetMap contributors, routing by OSRM'
                })
            else:
                # Fallback to straight-line calculation
                return fallback_straight_line_route(start_lat, start_lng, end_lat, end_lng, profile)
        else:
            return JsonResponse({
                'success': False,
                'message': f'Routing service error: {response.status_code}'
            }, status=response.status_code)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Routing error: {str(e)}'
        }, status=500)

def fallback_straight_line_route(start_lat, start_lng, end_lat, end_lng, profile):
    """Fallback: Calculate straight line distance and estimated time"""
    # Haversine formula for distance
    R = 6371000  # Earth radius in meters
    
    lat1 = math.radians(start_lat)
    lon1 = math.radians(start_lng)
    lat2 = math.radians(end_lat)
    lon2 = math.radians(end_lng)
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c  # meters
    
    # Estimated speed based on profile
    speed_ms = {
        'driving': 12.5,  # 45 km/h average
        'walking': 1.4,   # 5 km/h
        'cycling': 4.2,   # 15 km/h
    }.get(profile, 1.4)
    
    duration = distance / speed_ms  # seconds
    
    # Create simple straight line geometry
    geometry = {
        'type': 'LineString',
        'coordinates': [
            [start_lng, start_lat],
            [end_lng, end_lat]
        ]
    }
    
    route_data = {
        'distance': distance,
        'duration': duration,
        'geometry': geometry,
        'instructions': [{
            'instruction': 'Follow straight line to destination',
            'distance': distance,
            'duration': duration,
        }],
        'summary': 'Straight line approximation',
        'note': 'Using fallback calculation. OSRM service may be unavailable.',
    }
    
    return JsonResponse({
        'success': True,
        'cached': False,
        'service': 'fallback',
        'route': route_data,
        'warning': 'Using approximate straight-line route'
    })

# ======================
# FREE MAP DATA SERVICES
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_free_hostel_locations(request):
    """Get all hostel locations for the map"""
    try:
        from .models import Hostel, MapSettings
        
        hostels = Hostel.objects.filter(
            is_active=True,
            latitude__isnull=False,
            longitude__isnull=False
        ).select_related('landlord')
        
        hostel_data = []
        for hostel in hostels:
            hostel_data.append({
                'id': hostel.id,
                'name': hostel.name,
                'latitude': float(hostel.latitude),
                'longitude': float(hostel.longitude),
                'location': hostel.location,
                'price': float(hostel.min_price),
                'available_rooms': hostel.available_rooms,
                'rating': hostel.average_rating or 0,
                'is_verified': hostel.is_verified,
                'main_image': hostel.get_main_image_url,
                'marker_color': hostel.map_marker_color or '#4361ee',
                'marker_icon': hostel.marker_icon,
                'has_parking': hostel.has_parking,
                'description': hostel.description[:100] + '...' if len(hostel.description) > 100 else hostel.description,
            })
        
        # Get map settings
        map_settings = MapSettings.load()
        
        return JsonResponse({
            'success': True,
            'hostels': hostel_data,
            'map_settings': {
                'center': {
                    'lat': float(map_settings.default_latitude),
                    'lng': float(map_settings.default_longitude),
                },
                'zoom': map_settings.default_zoom,
                'provider': map_settings.map_provider,
                'cluster_markers': map_settings.cluster_markers,
            },
            'attribution': 'Map data © OpenStreetMap contributors'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_nearby_hostels(request):
    """Find hostels near a location (free calculation)"""
    try:
        lat = float(request.GET.get('lat', DEFAULT_MAP_CENTER['lat']))
        lng = float(request.GET.get('lng', DEFAULT_MAP_CENTER['lng']))
        radius = float(request.GET.get('radius', 5))  # kilometers
        
        from .models import Hostel
        
        hostels = Hostel.objects.filter(
            is_active=True,
            latitude__isnull=False,
            longitude__isnull=False
        )
        
        nearby_hostels = []
        for hostel in hostels:
            # Calculate distance using Haversine formula
            distance = haversine_distance(
                lat, lng,
                float(hostel.latitude), float(hostel.longitude)
            )
            
            if distance <= radius:
                nearby_hostels.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'latitude': float(hostel.latitude),
                    'longitude': float(hostel.longitude),
                    'distance_km': round(distance, 2),
                    'price': float(hostel.min_price),
                    'available_rooms': hostel.available_rooms,
                    'rating': hostel.average_rating or 0,
                    'main_image': hostel.get_main_image_url,
                })
        
        # Sort by distance
        nearby_hostels.sort(key=lambda x: x['distance_km'])
        
        return JsonResponse({
            'success': True,
            'center': {'lat': lat, 'lng': lng},
            'radius_km': radius,
            'hostels': nearby_hostels,
            'count': len(nearby_hostels)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points in kilometers"""
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

@csrf_exempt
@require_http_methods(["GET"])
def api_free_landmarks(request):
    """Get nearby landmarks for routing"""
    try:
        lat = float(request.GET.get('lat', DEFAULT_MAP_CENTER['lat']))
        lng = float(request.GET.get('lng', DEFAULT_MAP_CENTER['lng']))
        radius = float(request.GET.get('radius', 2))  # kilometers
        
        from .models import Landmark
        
        landmarks = Landmark.objects.filter(
            is_verified=True,
            latitude__isnull=False,
            longitude__isnull=False
        )
        
        nearby_landmarks = []
        for landmark in landmarks:
            distance = haversine_distance(
                lat, lng,
                float(landmark.latitude), float(landmark.longitude)
            )
            
            if distance <= radius:
                nearby_landmarks.append({
                    'id': landmark.id,
                    'name': landmark.name,
                    'type': landmark.landmark_type,
                    'type_display': landmark.get_landmark_type_display(),
                    'latitude': float(landmark.latitude),
                    'longitude': float(landmark.longitude),
                    'address': landmark.address,
                    'distance_km': round(distance, 2),
                })
        
        # Sort by distance
        nearby_landmarks.sort(key=lambda x: x['distance_km'])
        
        return JsonResponse({
            'success': True,
            'landmarks': nearby_landmarks,
            'count': len(nearby_landmarks)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_free_map_tiles(request):
    """Get available free map tile providers"""
    providers = []
    
    for key, config in settings.MAP_SETTINGS.items():
        providers.append({
            'id': key,
            'name': key.replace('_', ' ').title(),
            'url': config['tile_url'],
            'attribution': config['attribution'],
            'max_zoom': config.get('max_zoom', 19),
        })
    
    return JsonResponse({
        'success': True,
        'providers': providers,
        'default': 'openstreetmap'
    })

# ======================
# USER LOCATION SERVICES
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_user_location(request):
    """Get user's current location (browser geolocation)"""
    # This just returns the endpoint info - actual location is handled in browser
    return JsonResponse({
        'success': True,
        'supported': True,
        'permission_required': True,
        'accuracy_options': {
            'high': 'High accuracy (GPS)',
            'low': 'Low accuracy (IP-based)',
        }
    })

@csrf_exempt
@require_http_methods(["POST"])
def api_save_user_location(request):
    """Save user's location for future use"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        data = json.loads(request.body)
        name = data.get('name', 'My Location')
        address = data.get('address', '')
        lat = data.get('latitude')
        lng = data.get('longitude')
        
        if not lat or not lng:
            return JsonResponse({
                'success': False,
                'message': 'Coordinates required'
            }, status=400)
        
        from .models import UserSavedLocation
        
        # Check if location with this name already exists
        existing = UserSavedLocation.objects.filter(
            user=request.user,
            name=name
        ).first()
        
        if existing:
            existing.latitude = lat
            existing.longitude = lng
            existing.address = address
            existing.save()
        else:
            UserSavedLocation.objects.create(
                user=request.user,
                name=name,
                address=address,
                latitude=lat,
                longitude=lng,
                location_type=data.get('type', 'other')
            )
        
        return JsonResponse({
            'success': True,
            'message': 'Location saved successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def api_user_saved_locations(request):
    """Get user's saved locations"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        from .models import UserSavedLocation
        
        locations = UserSavedLocation.objects.filter(user=request.user)
        
        locations_list = []
        for loc in locations:
            locations_list.append({
                'id': loc.id,
                'name': loc.name,
                'address': loc.address,
                'latitude': float(loc.latitude),
                'longitude': float(loc.longitude),
                'type': loc.location_type,
                'is_default': loc.is_default_start,
                'created_at': loc.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'locations': locations_list
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# BATCH GEOCODING FOR HOSTELS
# ======================

@csrf_exempt
@require_http_methods(["POST"])
def api_batch_geocode_hostels(request):
    """Batch geocode hostels without coordinates"""
    if not request.user.is_staff:
        return JsonResponse({
            'success': False,
            'message': 'Staff access required'
        }, status=403)
    
    try:
        from .models import Hostel
        
        hostels = Hostel.objects.filter(
            latitude__isnull=True,
            longitude__isnull=True,
            location__isnull=False
        )[:10]  # Limit to 10 per request
        
        geocoded = []
        failed = []
        
        for hostel in hostels:
            try:
                # Rate limiting
                time.sleep(1.1)  # Respect Nominatim's 1 request per second
                
                headers = {
                    'User-Agent': 'HostelHub/1.0 (admin@hostelhub.com)',
                    'Accept': 'application/json',
                }
                
                params = {
                    'q': hostel.location,
                    'format': 'json',
                    'limit': 1,
                    'countrycodes': 'ke',
                }
                
                response = requests.get(
                    'https://nominatim.openstreetmap.org/search',
                    params=params,
                    headers=headers,
                    timeout=5
                )
                
                if response.status_code == 200:
                    results = response.json()
                    if results:
                        result = results[0]
                        hostel.latitude = result['lat']
                        hostel.longitude = result['lon']
                        hostel.geocoding_source = 'nominatim_batch'
                        hostel.save()
                        
                        geocoded.append({
                            'id': hostel.id,
                            'name': hostel.name,
                            'location': hostel.location,
                            'latitude': hostel.latitude,
                            'longitude': hostel.longitude,
                        })
                    else:
                        failed.append({
                            'id': hostel.id,
                            'name': hostel.name,
                            'location': hostel.location,
                            'reason': 'No results found'
                        })
                else:
                    failed.append({
                        'id': hostel.id,
                        'name': hostel.name,
                        'location': hostel.location,
                        'reason': f'API error: {response.status_code}'
                    })
                    
            except Exception as e:
                failed.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'location': hostel.location,
                    'reason': str(e)
                })
                continue
        
        return JsonResponse({
            'success': True,
            'geocoded': geocoded,
            'failed': failed,
            'total_processed': len(geocoded) + len(failed),
            'next_step': 'Run again if more hostels need geocoding'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# ROUTE VISUALIZATION
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_hostel_routes(request, hostel_id):
    """Get all saved routes to a hostel"""
    try:
        from .models import Hostel, HostelRoute
        
        hostel = get_object_or_404(Hostel, id=hostel_id)
        routes = HostelRoute.objects.filter(hostel=hostel, is_public=True)
        
        routes_list = []
        for route in routes:
            routes_list.append({
                'id': route.id,
                'name': route.name,
                'description': route.description,
                'start_name': route.start_name,
                'start_address': route.start_address,
                'start_latitude': float(route.start_latitude) if route.start_latitude else None,
                'start_longitude': float(route.start_longitude) if route.start_longitude else None,
                'distance_km': route.distance_km,
                'duration_minutes': route.duration_minutes,
                'route_type': route.route_type,
                'geometry': route.get_route_geometry_json(),
                'instructions': route.get_route_instructions_list(),
                'is_public': route.is_public,
                'created_by': route.created_by.username if route.created_by else 'System',
                'created_at': route.created_at.isoformat(),
            })
        
        return JsonResponse({
            'success': True,
            'hostel': {
                'id': hostel.id,
                'name': hostel.name,
                'latitude': float(hostel.latitude) if hostel.latitude else None,
                'longitude': float(hostel.longitude) if hostel.longitude else None,
            },
            'routes': routes_list
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def api_save_route(request):
    """Save a calculated route"""
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    try:
        data = json.loads(request.body)
        hostel_id = data.get('hostel_id')
        name = data.get('name', 'My Route')
        description = data.get('description', '')
        route_data = data.get('route_data', {})
        
        if not hostel_id or not route_data:
            return JsonResponse({
                'success': False,
                'message': 'Hostel ID and route data required'
            }, status=400)
        
        from .models import Hostel, HostelRoute
        
        hostel = get_object_or_404(Hostel, id=hostel_id)
        
        route = HostelRoute.objects.create(
            hostel=hostel,
            name=name,
            description=description,
            start_name=data.get('start_name', 'Start Point'),
            start_address=data.get('start_address', ''),
            start_latitude=data.get('start_latitude'),
            start_longitude=data.get('start_longitude'),
            distance_meters=route_data.get('distance', 0),
            duration_seconds=route_data.get('duration', 0),
            route_type=data.get('route_type', 'foot'),
            route_geometry=json.dumps(route_data.get('geometry', {})),
            route_instructions=json.dumps(route_data.get('instructions', [])),
            is_public=data.get('is_public', False),
            created_by=request.user,
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Route saved successfully',
            'route_id': route.id
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

# ======================
# MAP STATISTICS
# ======================

@csrf_exempt
@require_http_methods(["GET"])
def api_map_statistics(request):
    """Get statistics about the map data"""
    try:
        from .models import Hostel, Landmark, RouteRequest, UserSavedLocation
        
        stats = {
            'hostels': {
                'total': Hostel.objects.count(),
                'with_coordinates': Hostel.objects.filter(latitude__isnull=False).count(),
                'verified': Hostel.objects.filter(is_verified=True).count(),
                'active': Hostel.objects.filter(is_active=True).count(),
            },
            'landmarks': {
                'total': Landmark.objects.count(),
                'verified': Landmark.objects.filter(is_verified=True).count(),
            },
            'routing': {
                'cached_routes': RouteRequest.objects.count(),
                'total_hits': RouteRequest.objects.aggregate(models.Sum('hits'))['hits__sum'] or 0,
            },
            'users': {
                'saved_locations': UserSavedLocation.objects.count() if request.user.is_staff else 'N/A',
            }
        }
        
        return JsonResponse({
            'success': True,
            'stats': stats,
            'services': {
                'geocoding': 'OpenStreetMap Nominatim (free)',
                'routing': 'OSRM (free)',
                'tiles': 'OpenStreetMap (free)',
                'rate_limits': 'Unlimited for OSRM, 1/sec for Nominatim',
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

def manifest_json(request):
    """Serve manifest.json for PWA"""
    return render(request, 'hostels/manifest.json', content_type='application/manifest+json')

def service_worker(request):
    """Serve service-worker.js for PWA"""
    return render(request, 'hostels/service-worker.js', content_type='application/javascript')