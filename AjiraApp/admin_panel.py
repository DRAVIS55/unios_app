# admin_panel_views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
import json
from django.core.files.storage import FileSystemStorage
from django.utils.timezone import now
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from django.utils import timezone

# Import models
from .models import (
    Religion, Politics, Music, Advertisement, News, 
    Memo, Reel, Hostel, Confession, Report,
    TimetableEntry, ClassSchedule, VisitorLog, ExamEntries,
    Food, FoodImage, FoodOption, Offer, PortfolioMessage,
    YouTubeToken, Scripture, Event, DailyMotivation, Post,
    Comment, UserReligionPreference, PoliticalPost, PoliticalLeader,
    PostSupport, Donation, PoliticalComment, PoliticalStat,
    CustomUser, UserProfile, ChatRoom, Message, Reaction,
    UserRelationship, Notification, SystemStats,
    MarketplaceUserProfile, MarketplaceCategory, MarketplaceProduct,
    MarketplaceProductImage, MarketplaceProductVideo, MarketplaceOrder,
    MarketplaceMessage, MarketplaceReview,
    HostelMedia, Room, RoomMedia, Booking, BookingMessage, Review,
    HostelNotification
)

# Import forms
from .forms import (
    AdminRegistrationForm, ReligionForm, PoliticsForm, MusicForm,
    AdvertisementForm, NewsForm, MemoForm, ReelForm, HostelForm,
    PostForm, CommentForm, EventForm, ScriptureForm,
    CampusPoliticalPostForm, CampusPoliticalLeaderForm,
    MarketplaceProductForm, MarketplaceImageForm, MarketplaceOrderForm,
    RoomForm, BookingForm, ReviewForm
)

# ================== ADMIN REQUIRED DECORATOR ==================
def admin_required(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('auth')
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "🚫 You don't have permission to access the admin panel.")
            return redirect('portal')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# ================== MAIN ADMIN PANEL VIEW ==================
@admin_required
def admin_panel(request):
    """Main admin panel dashboard view"""
    # Get counts for badges
    counts = {
        'religions': Religion.objects.count(),
        'politics': Politics.objects.count(),
        'music': Music.objects.count(),
        'ads': Advertisement.objects.filter(active=True).count(),
        'news': News.objects.count(),
        'memos': Memo.objects.count(),
        'reels': Reel.objects.count(),
        'hostels': Hostel.objects.count(),
        'confessions': Confession.objects.count(),
        'admins': User.objects.filter(is_staff=True).count(),
        'users': User.objects.count(),
        'posts': Post.objects.count(),
        'events': Event.objects.count(),
        'scriptures': Scripture.objects.count(),
        'bookings': Booking.objects.count(),
        'marketplace_products': MarketplaceProduct.objects.count(),
        'orders': MarketplaceOrder.objects.count(),
    }
    
    context = {
        'counts': counts,
        'page_title': 'Admin Dashboard',
    }
    
    return render(request, 'admin_panel.html', context)

# ================== AJAX DATA ENDPOINTS FOR DATATABLES ==================

@login_required
def get_users_data(request):
    """Get users data for DataTables with proper format"""
    try:
        # Get DataTables parameters
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        order_column_index = int(request.GET.get('order[0][column]', 0))
        order_direction = request.GET.get('order[0][dir]', 'asc')
        
        # Column mapping
        columns = ['id', 'username', 'email', 'is_staff', 'date_joined', 'last_login']
        order_column = columns[order_column_index] if order_column_index < len(columns) else 'id'
        
        # Build query
        users = User.objects.all()
        
        # Apply search
        if search_value:
            users = users.filter(
                Q(username__icontains=search_value) |
                Q(email__icontains=search_value) |
                Q(first_name__icontains=search_value) |
                Q(last_name__icontains=search_value)
            )
        
        # Get total count before filtering
        total_records = User.objects.count()
        
        # Get filtered count
        filtered_records = users.count()
        
        # Apply ordering
        if order_direction == 'desc':
            order_column = '-' + order_column
        users = users.order_by(order_column)
        
        # Apply pagination
        users = users[start:start + length]
        
        # Prepare data in the format DataTables expects
        data = []
        for user in users:
            # Fix the f-string syntax by separating the conditional logic
            if user == request.user:
                delete_button = ''
            else:
                delete_button = f'<button class="btn btn-danger btn-sm btn-action" onclick="deleteItem(\'user\', {user.id})"><i class="fas fa-trash"></i></button>'
            
            data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name or '',
                'last_name': user.last_name or '',
                'is_staff': 'Yes' if user.is_staff else 'No',
                'is_active': 'Active' if user.is_active else 'Inactive',
                'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M') if user.date_joined else '',
                'last_login': user.last_login.strftime('%Y-%m-%d %H:%M') if user.last_login else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('user', {user.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    {delete_button}
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_users_data: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': [],
            'error': str(e)
        }, status=500)

@login_required
def get_religions_data(request):
    """Get religions data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        religions = Religion.objects.all()
        
        if search_value:
            religions = religions.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value) |
                Q(denomination__icontains=search_value)
            )
        
        total_records = Religion.objects.count()
        filtered_records = religions.count()
        
        religions = religions.order_by('-created_at')[start:start + length]
        
        data = []
        for religion in religions:
            data.append({
                'id': religion.id,
                'title': religion.title,
                'description': religion.description[:100] + '...' if religion.description and len(religion.description) > 100 else religion.description or '',
                'denomination': religion.denomination or '-',
                'followers': religion.get_followers(),
                'is_active': 'Active' if religion.is_active else 'Inactive',
                'created_at': religion.created_at.strftime('%Y-%m-%d %H:%M') if religion.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('religion', {religion.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('religion', {religion.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                    <button class="btn btn-info btn-sm btn-action" onclick="viewDetails('religion', {religion.id})">
                        <i class="fas fa-eye"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_religions_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_music_data(request):
    """Get music data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        music_list = Music.objects.all()
        
        if search_value:
            music_list = music_list.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value)
            )
        
        total_records = Music.objects.count()
        filtered_records = music_list.count()
        
        music_list = music_list.order_by('-created_at')[start:start + length]
        
        data = []
        for music in music_list:
            audio_html = ''
            if music.audio_file:
                audio_html = f'''
                    <audio controls style="width: 150px; height: 30px;">
                        <source src="{music.audio_file.url}" type="audio/mpeg">
                    </audio>
                '''
            else:
                audio_html = '<span class="text-muted">No audio</span>'
            
            data.append({
                'id': music.id,
                'title': music.title,
                'description': music.description[:100] + '...' if music.description and len(music.description) > 100 else music.description or '',
                'audio': audio_html,
                'created_at': music.created_at.strftime('%Y-%m-%d %H:%M') if music.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('music', {music.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('music', {music.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_music_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_politics_data(request):
    """Get politics data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        politics_list = Politics.objects.all()
        
        if search_value:
            politics_list = politics_list.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value) |
                Q(party__icontains=search_value)
            )
        
        total_records = Politics.objects.count()
        filtered_records = politics_list.count()
        
        politics_list = politics_list.order_by('-created_at')[start:start + length]
        
        data = []
        for politics in politics_list:
            data.append({
                'id': politics.id,
                'title': politics.title,
                'description': politics.description[:100] + '...' if politics.description and len(politics.description) > 100 else politics.description or '',
                'party': politics.party or '-',
                'created_at': politics.created_at.strftime('%Y-%m-%d %H:%M') if politics.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('politics', {politics.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('politics', {politics.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_politics_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_ads_data(request):
    """Get advertisements data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        ads = Advertisement.objects.all()
        
        if search_value:
            ads = ads.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value)
            )
        
        total_records = Advertisement.objects.count()
        filtered_records = ads.count()
        
        ads = ads.order_by('-created_at')[start:start + length]
        
        data = []
        for ad in ads:
            image_html = ''
            if ad.image:
                image_html = f'<img src="{ad.image.url}" alt="{ad.title}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 5px;">'
            else:
                image_html = '<span class="text-muted">No image</span>'
            
            status_html = '<span class="badge bg-success">Active</span>' if ad.active else '<span class="badge bg-danger">Inactive</span>'
            
            data.append({
                'id': ad.id,
                'title': ad.title,
                'description': ad.description[:100] + '...' if ad.description and len(ad.description) > 100 else ad.description or '',
                'image': image_html,
                'link': f'<a href="{ad.link}" target="_blank">{ad.link[:20]}...</a>' if ad.link else '<span class="text-muted">No link</span>',
                'status': status_html,
                'created_at': ad.created_at.strftime('%Y-%m-%d %H:%M') if ad.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('ad', {ad.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('ad', {ad.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_ads_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_news_data(request):
    """Get news data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        news_list = News.objects.all()
        
        if search_value:
            news_list = news_list.filter(
                Q(title__icontains=search_value)
            )
        
        total_records = News.objects.count()
        filtered_records = news_list.count()
        
        news_list = news_list.order_by('-created_at')[start:start + length]
        
        data = []
        for news in news_list:
            media_html = ''
            if news.media:
                if news.is_video:
                    media_html = f'''
                        <video style="width: 100px; height: 60px; object-fit: cover;">
                            <source src="{news.media.url}" type="video/mp4">
                        </video>
                    '''
                else:
                    media_html = f'<img src="{news.media.url}" alt="{news.title}" style="width: 100px; height: 60px; object-fit: cover; border-radius: 5px;">'
            else:
                media_html = '<span class="text-muted">No media</span>'
            
            data.append({
                'id': news.id,
                'title': news.title,
                'media': media_html,
                'created_at': news.created_at.strftime('%Y-%m-%d %H:%M') if news.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('news', {news.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('news', {news.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_news_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_memos_data(request):
    """Get memos data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        memos = Memo.objects.all()
        
        if search_value:
            memos = memos.filter(
                Q(title__icontains=search_value)
            )
        
        total_records = Memo.objects.count()
        filtered_records = memos.count()
        
        memos = memos.order_by('-created_at')[start:start + length]
        
        data = []
        for memo in memos:
            file_html = ''
            if memo.file:
                file_html = f'''
                    <a href="{memo.file.url}" target="_blank" class="btn btn-sm btn-info">
                        <i class="fas fa-download"></i> Download
                    </a>
                '''
            else:
                file_html = '<span class="text-muted">No file</span>'
            
            data.append({
                'id': memo.id,
                'title': memo.title,
                'file': file_html,
                'created_at': memo.created_at.strftime('%Y-%m-%d %H:%M') if memo.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('memo', {memo.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('memo', {memo.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_memos_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_reels_data(request):
    """Get reels data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        reels = Reel.objects.all()
        
        if search_value:
            reels = reels.filter(
                Q(title__icontains=search_value)
            )
        
        total_records = Reel.objects.count()
        filtered_records = reels.count()
        
        reels = reels.order_by('-created_at')[start:start + length]
        
        data = []
        for reel in reels:
            video_html = ''
            if reel.video:
                video_html = f'''
                    <video style="width: 100px; height: 60px; object-fit: cover;">
                        <source src="{reel.video.url}" type="video/mp4">
                    </video>
                '''
            else:
                video_html = '<span class="text-muted">No video</span>'
            
            data.append({
                'id': reel.id,
                'title': reel.title,
                'video': video_html,
                'created_at': reel.created_at.strftime('%Y-%m-%d %H:%M') if reel.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('reel', {reel.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('reel', {reel.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_reels_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_hostels_data(request):
    """Get hostels data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        hostels = Hostel.objects.all()
        
        if search_value:
            hostels = hostels.filter(
                Q(name__icontains=search_value) |
                Q(location__icontains=search_value) |
                Q(description__icontains=search_value)
            )
        
        total_records = Hostel.objects.count()
        filtered_records = hostels.count()
        
        hostels = hostels.order_by('-created_at')[start:start + length]
        
        data = []
        for hostel in hostels:
            status_html = ''
            if hostel.is_verified:
                status_html = '<span class="badge bg-success">Verified</span>'
            else:
                status_html = '<span class="badge bg-warning">Pending</span>'
            
            if not hostel.is_active:
                status_html = '<span class="badge bg-danger">Inactive</span>'
            
            data.append({
                'id': hostel.id,
                'name': hostel.name,
                'location': hostel.location,
                'rooms': f'{hostel.available_rooms}/{hostel.total_rooms}',
                'price_range': f'${hostel.min_price} - ${hostel.max_price}',
                'status': status_html,
                'created_at': hostel.created_at.strftime('%Y-%m-%d %H:%M') if hostel.created_at else '',
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('hostel', {hostel.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('hostel', {hostel.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                    <button class="btn btn-info btn-sm btn-action" onclick="viewDetails('hostel', {hostel.id})">
                        <i class="fas fa-eye"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_hostels_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_posts_data(request):
    """Get religious posts data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        posts = Post.objects.all()
        
        if search_value:
            posts = posts.filter(
                Q(content__icontains=search_value) |
                Q(user__username__icontains=search_value)
            )
        
        total_records = Post.objects.count()
        filtered_records = posts.count()
        
        posts = posts.order_by('-created_at')[start:start + length]
        
        data = []
        for post in posts:
            content_preview = post.content[:100] + '...' if len(post.content) > 100 else post.content
            image_html = f'<img src="{post.image.url}" style="width: 50px; height: 50px; object-fit: cover;" />' if post.image else '<span class="text-muted">No image</span>'
            
            data.append({
                'id': post.id,
                'user': post.user.username,
                'religion': post.religion.title if post.religion else 'N/A',
                'content': content_preview,
                'image': image_html,
                'likes': post.like_count(),
                'comments': post.comment_count(),
                'created_at': post.created_at.strftime('%Y-%m-%d %H:%M'),
                'actions': f'''
                    <button class="btn btn-info btn-sm btn-action" onclick="viewDetails('post', {post.id})">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('post', {post.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_posts_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_events_data(request):
    """Get events data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        events = Event.objects.all()
        
        if search_value:
            events = events.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value) |
                Q(location__icontains=search_value)
            )
        
        total_records = Event.objects.count()
        filtered_records = events.count()
        
        events = events.order_by('start_time')[start:start + length]
        
        data = []
        for event in events:
            status = ''
            if event.is_upcoming():
                status = '<span class="badge bg-success">Upcoming</span>'
            elif event.is_ongoing():
                status = '<span class="badge bg-primary">Ongoing</span>'
            else:
                status = '<span class="badge bg-secondary">Past</span>'
            
            data.append({
                'id': event.id,
                'title': event.title,
                'religion': event.religion.title,
                'type': event.get_event_type_display(),
                'location': event.location,
                'start_time': event.start_time.strftime('%Y-%m-%d %H:%M'),
                'attendees': event.attendee_count(),
                'status': status,
                'actions': f'''
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('event', {event.id})">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('event', {event.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_events_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_marketplace_products_data(request):
    """Get marketplace products data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        products = MarketplaceProduct.objects.all()
        
        if search_value:
            products = products.filter(
                Q(title__icontains=search_value) |
                Q(description__icontains=search_value) |
                Q(location__icontains=search_value)
            )
        
        total_records = MarketplaceProduct.objects.count()
        filtered_records = products.count()
        
        products = products.order_by('-created_at')[start:start + length]
        
        data = []
        for product in products:
            image_html = ''
            main_image = product.images.filter(is_main=True).first()
            if main_image:
                image_html = f'<img src="{main_image.image.url}" style="width: 50px; height: 50px; object-fit: cover;" />'
            else:
                first_image = product.images.first()
                if first_image:
                    image_html = f'<img src="{first_image.image.url}" style="width: 50px; height: 50px; object-fit: cover;" />'
                else:
                    image_html = '<span class="text-muted">No image</span>'
            
            status = '<span class="badge bg-success">Available</span>' if not product.is_sold else '<span class="badge bg-danger">Sold</span>'
            
            data.append({
                'id': str(product.id),
                'title': product.title,
                'seller': product.seller.username,
                'category': product.category.name if product.category else 'N/A',
                'price': f'Ksh {product.price}',
                'condition': product.get_condition_display(),
                'location': product.location,
                'views': product.views,
                'status': status,
                'created_at': product.created_at.strftime('%Y-%m-%d %H:%M'),
                'actions': f'''
                    <button class="btn btn-info btn-sm btn-action" onclick="viewDetails('marketplace_product', '{product.id}')">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-danger btn-sm btn-action" onclick="deleteItem('marketplace_product', '{product.id}')">
                        <i class="fas fa-trash"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_marketplace_products_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

@login_required
def get_bookings_data(request):
    """Get hostel bookings data for DataTables"""
    try:
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        
        bookings = Booking.objects.all()
        
        if search_value:
            bookings = bookings.filter(
                Q(booking_id__icontains=search_value) |
                Q(visitor_name__icontains=search_value) |
                Q(visitor_email__icontains=search_value) |
                Q(room__hostel__name__icontains=search_value)
            )
        
        total_records = Booking.objects.count()
        filtered_records = bookings.count()
        
        bookings = bookings.order_by('-created_at')[start:start + length]
        
        data = []
        for booking in bookings:
            status_color = booking.get_status_color()
            payment_color = booking.get_payment_status_color()
            
            status_html = f'<span class="badge bg-{status_color}">{booking.get_status_display()}</span>'
            payment_html = f'<span class="badge bg-{payment_color}">{booking.get_payment_status_display()}</span>'
            
            data.append({
                'id': str(booking.booking_id),
                'booking_id': str(booking.booking_id)[:8] + '...',
                'user': booking.user.username,
                'hostel': booking.room.hostel.name,
                'room': f'Room {booking.room.room_number}',
                'check_in': booking.check_in_date.strftime('%Y-%m-%d'),
                'check_out': booking.check_out_date.strftime('%Y-%m-%d'),
                'total_amount': f'${booking.total_amount}',
                'status': status_html,
                'payment_status': payment_html,
                'created_at': booking.created_at.strftime('%Y-%m-%d %H:%M'),
                'actions': f'''
                    <button class="btn btn-info btn-sm btn-action" onclick="viewDetails('booking', '{booking.booking_id}')">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-warning btn-sm btn-action" onclick="editItem('booking', '{booking.booking_id}')">
                        <i class="fas fa-edit"></i>
                    </button>
                '''
            })
        
        return JsonResponse({
            'draw': draw,
            'recordsTotal': total_records,
            'recordsFiltered': filtered_records,
            'data': data
        })
        
    except Exception as e:
        print(f"Error in get_bookings_data: {str(e)}")
        return JsonResponse({
            'draw': 1,
            'recordsTotal': 0,
            'recordsFiltered': 0,
            'data': []
        }, status=500)

# ================== CRUD OPERATIONS ==================

@login_required
@csrf_exempt
def manage_user(request, user_id=None):
    """Create or update user"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        # Return form for adding/editing
        if user_id:
            user = get_object_or_404(User, id=user_id)
            data = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name or '',
                'last_name': user.last_name or '',
                'is_staff': user.is_staff,
                'is_active': user.is_active,
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            # Return empty form for adding
            return JsonResponse({'success': True, 'form': 'user'})
    
    elif request.method == 'POST':
        try:
            # Check if it's form data or JSON
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST.dict()
            
            if user_id:
                user = get_object_or_404(User, id=user_id)
                form = AdminRegistrationForm(data, instance=user)
            else:
                form = AdminRegistrationForm(data)
            
            if form.is_valid():
                user = form.save(commit=False)
                if 'password' in data and data['password']:
                    user.set_password(data['password'])
                user.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'User saved successfully!',
                    'user_id': user.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_user: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_religion(request, item_id=None):
    """Create or update religion"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            religion = get_object_or_404(Religion, id=item_id)
            data = {
                'id': religion.id,
                'title': religion.title,
                'description': religion.description or '',
                'denomination': religion.denomination or '',
                'is_active': religion.is_active,
                'icon_url': religion.icon.url if religion.icon else '',
                'cover_image_url': religion.cover_image.url if religion.cover_image else '',
                'primary_color': religion.primary_color,
                'secondary_color': religion.secondary_color,
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'religion'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                religion = get_object_or_404(Religion, id=item_id)
                form = ReligionForm(request.POST, request.FILES, instance=religion)
            else:
                form = ReligionForm(request.POST, request.FILES)
            
            if form.is_valid():
                religion = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Religion saved successfully!',
                    'item_id': religion.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_religion: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_music(request, item_id=None):
    """Create or update music"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            music = get_object_or_404(Music, id=item_id)
            data = {
                'id': music.id,
                'title': music.title,
                'description': music.description or '',
                'audio_url': music.audio_file.url if music.audio_file else '',
                'audio_filename': music.audio_file.name if music.audio_file else '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'music'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                music = get_object_or_404(Music, id=item_id)
                form = MusicForm(request.POST, request.FILES, instance=music)
            else:
                form = MusicForm(request.POST, request.FILES)
            
            if form.is_valid():
                music = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Music saved successfully!',
                    'item_id': music.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_music: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_politics(request, item_id=None):
    """Create or update politics"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            politics = get_object_or_404(Politics, id=item_id)
            data = {
                'id': politics.id,
                'title': politics.title,
                'description': politics.description or '',
                'party': politics.party or '',
                'file_url': politics.file.url if politics.file else '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'politics'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                politics = get_object_or_404(Politics, id=item_id)
                form = PoliticsForm(request.POST, request.FILES, instance=politics)
            else:
                form = PoliticsForm(request.POST, request.FILES)
            
            if form.is_valid():
                politics = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Politics saved successfully!',
                    'item_id': politics.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_politics: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_ad(request, item_id=None):
    """Create or update advertisement"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            ad = get_object_or_404(Advertisement, id=item_id)
            data = {
                'id': ad.id,
                'title': ad.title,
                'description': ad.description or '',
                'link': ad.link or '',
                'active': ad.active,
                'image_url': ad.image.url if ad.image else '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            # Return form template for new ad
            form = AdvertisementForm()
            # Make created_at not required
            if 'created_at' in form.fields:
                form.fields['created_at'].required = False
            form_html = render_to_string('admin/forms/ad_form.html', {'form': form}, request=request)
            return JsonResponse({'success': True, 'form_html': form_html})
    
    elif request.method == 'POST':
        try:
            print(f"POST data: {request.POST}")
            print(f"FILES: {request.FILES}")
            
            if item_id:
                ad = get_object_or_404(Advertisement, id=item_id)
                form = AdvertisementForm(request.POST, request.FILES, instance=ad)
            else:
                form = AdvertisementForm(request.POST, request.FILES)
            
            # Make created_at not required before validation
            if 'created_at' in form.fields:
                form.fields['created_at'].required = False
            
            if form.is_valid():
                ad = form.save(commit=False)
                # Set created_at to now if it's a new ad
                if not item_id and not ad.created_at:
                    ad.created_at = timezone.now()
                ad.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Advertisement saved successfully!',
                    'item_id': ad.id
                })
            else:
                print(f"Form errors: {form.errors}")
                # Return detailed error information
                errors_dict = {}
                for field, error_list in form.errors.items():
                    errors_dict[field] = error_list
                
                return JsonResponse({
                    'success': False,
                    'errors': errors_dict,
                    'error_messages': list(form.errors.values())
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_ad: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_news(request, item_id=None):
    """Create or update news"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            news = get_object_or_404(News, id=item_id)
            data = {
                'id': news.id,
                'title': news.title,
                'media_url': news.media.url if news.media else '',
                'is_video': news.is_video,
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'news'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                news = get_object_or_404(News, id=item_id)
                form = NewsForm(request.POST, request.FILES, instance=news)
            else:
                form = NewsForm(request.POST, request.FILES)
            
            if form.is_valid():
                news = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'News saved successfully!',
                    'item_id': news.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_news: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_memo(request, item_id=None):
    """Create or update memo"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            memo = get_object_or_404(Memo, id=item_id)
            data = {
                'id': memo.id,
                'title': memo.title,
                'file_url': memo.file.url if memo.file else '',
                'is_pdf': memo.is_pdf,
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'memo'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                memo = get_object_or_404(Memo, id=item_id)
                form = MemoForm(request.POST, request.FILES, instance=memo)
            else:
                form = MemoForm(request.POST, request.FILES)
            
            if form.is_valid():
                memo = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Memo saved successfully!',
                    'item_id': memo.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_memo: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_reel(request, item_id=None):
    """Create or update reel"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            reel = get_object_or_404(Reel, id=item_id)
            data = {
                'id': reel.id,
                'title': reel.title,
                'video_url': reel.video.url if reel.video else '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'reel'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                reel = get_object_or_404(Reel, id=item_id)
                form = ReelForm(request.POST, request.FILES, instance=reel)
            else:
                form = ReelForm(request.POST, request.FILES)
            
            if form.is_valid():
                reel = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Reel saved successfully!',
                    'item_id': reel.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_reel: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_hostel(request, item_id=None):
    """Create or update hostel"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            hostel = get_object_or_404(Hostel, id=item_id)
            data = {
                'id': hostel.id,
                'name': hostel.name,
                'description': hostel.description or '',
                'location': hostel.location or '',
                'contact_phone': hostel.contact_phone or '',
                'contact_email': hostel.contact_email or '',
                'amenities': hostel.amenities or '',
                'rules': hostel.rules or '',
                'min_price': float(hostel.min_price) if hostel.min_price else 0,
                'max_price': float(hostel.max_price) if hostel.max_price else 0,
                'is_verified': hostel.is_verified,
                'is_active': hostel.is_active,
                'featured': hostel.featured,
                'main_image_url': hostel.get_main_image_url,
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'hostel'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                hostel = get_object_or_404(Hostel, id=item_id)
                form = HostelForm(request.POST, request.FILES, instance=hostel)
            else:
                form = HostelForm(request.POST, request.FILES)
            
            if form.is_valid():
                hostel = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Hostel saved successfully!',
                    'item_id': hostel.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_hostel: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_event(request, item_id=None):
    """Create or update event"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            event = get_object_or_404(Event, id=item_id)
            data = {
                'id': event.id,
                'title': event.title,
                'description': event.description or '',
                'religion_id': event.religion.id if event.religion else '',
                'event_type': event.event_type,
                'location': event.location or '',
                'start_time': event.start_time.strftime('%Y-%m-%dT%H:%M') if event.start_time else '',
                'end_time': event.end_time.strftime('%Y-%m-%dT%H:%M') if event.end_time else '',
                'is_virtual': event.is_virtual,
                'virtual_link': event.virtual_link or '',
                'image_url': event.image.url if event.image else '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'event'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                event = get_object_or_404(Event, id=item_id)
                form = EventForm(request.POST, request.FILES, instance=event)
            else:
                form = EventForm(request.POST, request.FILES)
            
            if form.is_valid():
                event = form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Event saved successfully!',
                    'item_id': event.id
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_event: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

@login_required
@csrf_exempt
def manage_marketplace_product(request, item_id=None):
    """Create or update marketplace product"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'GET':
        if item_id:
            product = get_object_or_404(MarketplaceProduct, id=item_id)
            data = {
                'id': str(product.id),
                'title': product.title,
                'description': product.description or '',
                'category_id': product.category.id if product.category else '',
                'price': float(product.price) if product.price else 0,
                'condition': product.condition,
                'location': product.location or '',
                'size': product.size or '',
                'weight': float(product.weight) if product.weight else None,
                'dimensions': product.dimensions or '',
            }
            return JsonResponse({'success': True, 'data': data})
        else:
            return JsonResponse({'success': True, 'form': 'marketplace_product'})
    
    elif request.method == 'POST':
        try:
            if item_id:
                product = get_object_or_404(MarketplaceProduct, id=item_id)
                form = MarketplaceProductForm(request.POST, instance=product)
            else:
                form = MarketplaceProductForm(request.POST)
            
            if form.is_valid():
                product = form.save(commit=False)
                if not item_id:  # New product
                    product.seller = request.user
                product.save()
                return JsonResponse({
                    'success': True,
                    'message': 'Product saved successfully!',
                    'item_id': str(product.id)
                })
            else:
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Error in manage_marketplace_product: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

# ================== DELETE OPERATIONS ==================

@login_required
def delete_user(request, user_id):
    """Delete a user"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        user = get_object_or_404(User, id=user_id)
        if user == request.user:
            return JsonResponse({'error': 'Cannot delete yourself'}, status=400)
        
        username = user.username
        user.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'User "{username}" deleted successfully!'
            })
        else:
            messages.success(request, f'User "{username}" deleted successfully!')
            return redirect('admin_panel')
            
    except Exception as e:
        print(f"Error deleting user: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting user: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_religion(request, item_id):
    """Delete a religion"""
    try:
        religion = get_object_or_404(Religion, id=item_id)
        title = religion.title
        religion.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Religion "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Religion "{title}" deleted successfully!')
            return redirect('admin_panel')
            
    except Exception as e:
        print(f"Error deleting religion: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting religion: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_music(request, item_id):
    """Delete a music item"""
    try:
        music = get_object_or_404(Music, id=item_id)
        title = music.title
        music.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Music "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Music "{title}" deleted successfully!')
            return redirect('admin_panel')
            
    except Exception as e:
        print(f"Error deleting music: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting music: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_politics(request, item_id):
    """Delete a politics item"""
    try:
        politics = get_object_or_404(Politics, id=item_id)
        title = politics.title
        politics.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Politics "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Politics "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting politics: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting politics: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_ad(request, item_id):
    """Delete an advertisement"""
    try:
        ad = get_object_or_404(Advertisement, id=item_id)
        title = ad.title
        ad.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Advertisement "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Advertisement "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting ad: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting ad: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_news(request, item_id):
    """Delete a news item"""
    try:
        news = get_object_or_404(News, id=item_id)
        title = news.title
        news.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'News "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'News "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting news: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting news: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_memo(request, item_id):
    """Delete a memo"""
    try:
        memo = get_object_or_404(Memo, id=item_id)
        title = memo.title
        memo.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Memo "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Memo "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting memo: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting memo: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_reel(request, item_id):
    """Delete a reel"""
    try:
        reel = get_object_or_404(Reel, id=item_id)
        title = reel.title
        reel.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Reel "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Reel "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting reel: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting reel: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_hostel(request, item_id):
    """Delete a hostel"""
    try:
        hostel = get_object_or_404(Hostel, id=item_id)
        name = hostel.name
        hostel.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Hostel "{name}" deleted successfully!'
            })
        else:
            messages.success(request, f'Hostel "{name}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting hostel: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting hostel: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_post(request, item_id):
    """Delete a post"""
    try:
        post = get_object_or_404(Post, id=item_id)
        user = post.user.username
        post.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Post by "{user}" deleted successfully!'
            })
        else:
            messages.success(request, f'Post by "{user}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting post: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting post: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_event(request, item_id):
    """Delete an event"""
    try:
        event = get_object_or_404(Event, id=item_id)
        title = event.title
        event.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Event "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Event "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting event: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting event: {str(e)}')
            return redirect('admin_panel')

@login_required
def delete_marketplace_product(request, item_id):
    """Delete a marketplace product"""
    try:
        product = get_object_or_404(MarketplaceProduct, id=item_id)
        title = product.title
        product.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Product "{title}" deleted successfully!'
            })
        else:
            messages.success(request, f'Product "{title}" deleted successfully!')
            return redirect('admin_panel')
    except Exception as e:
        print(f"Error deleting marketplace product: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error deleting product: {str(e)}')
            return redirect('admin_panel')

# ================== BULK OPERATIONS ==================

@login_required
@csrf_exempt
def bulk_delete(request):
    """Bulk delete items"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            model_type = data.get('model_type')
            item_ids = data.get('item_ids', [])
            
            model_map = {
                'user': User,
                'religion': Religion,
                'politics': Politics,
                'music': Music,
                'ad': Advertisement,
                'news': News,
                'memo': Memo,
                'reel': Reel,
                'hostel': Hostel,
                'post': Post,
                'event': Event,
                'marketplace_product': MarketplaceProduct,
            }
            
            if model_type not in model_map:
                return JsonResponse({'error': 'Invalid model type'}, status=400)
            
            ModelClass = model_map[model_type]
            
            # For users, don't allow deleting self
            if model_type == 'user':
                item_ids = [id for id in item_ids if id != request.user.id]
            
            items = ModelClass.objects.filter(id__in=item_ids)
            count = items.count()
            
            # Delete items
            deleted_count = 0
            for item in items:
                # For users, skip if trying to delete self
                if model_type == 'user' and item.id == request.user.id:
                    continue
                item.delete()
                deleted_count += 1
            
            return JsonResponse({
                'success': True,
                'message': f'✅ Successfully deleted {deleted_count} items.',
                'count': deleted_count
            })
            
        except Exception as e:
            print(f"Error in bulk delete: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

# ================== DASHBOARD STATS ==================

@login_required
def admin_dashboard_stats(request):
    """Get statistics for the admin dashboard"""
    # Calculate time ranges
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    stats = {
        'users': {
            'total': User.objects.count(),
            'admins': User.objects.filter(is_staff=True).count(),
            'new_today': User.objects.filter(date_joined__date=today).count(),
            'new_week': User.objects.filter(date_joined__date__gte=week_ago).count(),
        },
        'content': {
            'religions': Religion.objects.count(),
            'politics': Politics.objects.count(),
            'music': Music.objects.count(),
            'ads': Advertisement.objects.count(),
            'news': News.objects.count(),
            'memos': Memo.objects.count(),
            'reels': Reel.objects.count(),
            'hostels': Hostel.objects.count(),
            'posts': Post.objects.count(),
            'events': Event.objects.count(),
            'scriptures': Scripture.objects.count(),
        },
        'activity': {
            'confessions': Confession.objects.count(),
            'reports': Report.objects.filter(status='pending').count(),
            'active_ads': Advertisement.objects.filter(active=True).count(),
            'verified_hostels': Hostel.objects.filter(is_verified=True).count(),
            'bookings': Booking.objects.count(),
            'marketplace_products': MarketplaceProduct.objects.count(),
            'marketplace_orders': MarketplaceOrder.objects.count(),
        },
        'recent_activity': {
            'last_week_additions': {
                'religions': Religion.objects.filter(created_at__date__gte=week_ago).count(),
                'politics': Politics.objects.filter(created_at__date__gte=week_ago).count(),
                'news': News.objects.filter(created_at__date__gte=week_ago).count(),
                'music': Music.objects.filter(created_at__date__gte=week_ago).count(),
                'posts': Post.objects.filter(created_at__date__gte=week_ago).count(),
                'events': Event.objects.filter(created_at__date__gte=week_ago).count(),
                'marketplace_products': MarketplaceProduct.objects.filter(created_at__date__gte=week_ago).count(),
                'bookings': Booking.objects.filter(created_at__date__gte=week_ago).count(),
            }
        }
    }
    
    return JsonResponse({'success': True, 'stats': stats})

# ================== DETAIL VIEWS ==================

@login_required
def view_item_details(request, model_type, item_id):
    """View detailed information about an item"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    model_map = {
        'user': User,
        'religion': Religion,
        'politics': Politics,
        'music': Music,
        'ad': Advertisement,
        'news': News,
        'memo': Memo,
        'reel': Reel,
        'hostel': Hostel,
        'post': Post,
        'event': Event,
        'marketplace_product': MarketplaceProduct,
        'booking': Booking,
    }
    
    if model_type not in model_map:
        return JsonResponse({'error': 'Invalid model type'}, status=400)
    
    ModelClass = model_map[model_type]
    
    try:
        if model_type == 'marketplace_product':
            item = get_object_or_404(ModelClass, id=item_id)
        elif model_type == 'booking':
            item = get_object_or_404(ModelClass, booking_id=item_id)
        else:
            item = get_object_or_404(ModelClass, id=item_id)
        
        # Prepare data based on model type
        data = {'id': item.id if hasattr(item, 'id') else str(item.booking_id)}
        
        if model_type == 'user':
            data.update({
                'username': item.username,
                'email': item.email,
                'first_name': item.first_name or 'N/A',
                'last_name': item.last_name or 'N/A',
                'is_staff': 'Yes' if item.is_staff else 'No',
                'is_active': 'Active' if item.is_active else 'Inactive',
                'date_joined': item.date_joined.strftime('%Y-%m-%d %H:%M') if item.date_joined else 'N/A',
                'last_login': item.last_login.strftime('%Y-%m-%d %H:%M') if item.last_login else 'Never',
                'groups': ', '.join([g.name for g in item.groups.all()]) or 'None',
                'permissions': ', '.join([p.name for p in item.user_permissions.all()]) or 'None',
            })
        elif model_type == 'religion':
            data.update({
                'title': item.title,
                'description': item.description or 'No description',
                'denomination': item.denomination or 'N/A',
                'followers': item.get_followers(),
                'is_active': 'Active' if item.is_active else 'Inactive',
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M') if item.created_at else 'N/A',
                'primary_color': item.primary_color,
                'secondary_color': item.secondary_color,
                'icon_url': item.icon.url if item.icon else None,
                'cover_image_url': item.cover_image.url if item.cover_image else None,
            })
        elif model_type == 'hostel':
            data.update({
                'name': item.name,
                'description': item.description or 'No description',
                'location': item.location,
                'contact_phone': item.contact_phone or 'N/A',
                'contact_email': item.contact_email or 'N/A',
                'amenities': item.amenities or 'No amenities listed',
                'rules': item.rules or 'No rules listed',
                'min_price': f'${item.min_price}',
                'max_price': f'${item.max_price}',
                'total_rooms': item.total_rooms,
                'available_rooms': item.available_rooms,
                'average_rating': item.average_rating,
                'review_count': item.review_count,
                'is_verified': 'Yes' if item.is_verified else 'No',
                'is_active': 'Active' if item.is_active else 'Inactive',
                'featured': 'Yes' if item.featured else 'No',
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M') if item.created_at else 'N/A',
                'landlord': item.landlord.username if item.landlord else 'No landlord assigned',
            })
        elif model_type == 'booking':
            data.update({
                'booking_id': str(item.booking_id),
                'user': item.user.username,
                'hostel': item.room.hostel.name,
                'room': f'Room {item.room.room_number} ({item.room.get_room_type_display()})',
                'check_in_date': item.check_in_date.strftime('%Y-%m-%d'),
                'check_out_date': item.check_out_date.strftime('%Y-%m-%d'),
                'duration_months': item.duration_months,
                'monthly_rate': f'${item.monthly_rate}',
                'security_deposit': f'${item.security_deposit}',
                'total_amount': f'${item.total_amount}',
                'amount_paid': f'${item.amount_paid}',
                'remaining_amount': f'${item.remaining_amount()}',
                'status': item.get_status_display(),
                'payment_status': item.get_payment_status_display(),
                'visitor_name': item.visitor_name,
                'visitor_phone': item.visitor_phone or 'N/A',
                'visitor_email': item.visitor_email or 'N/A',
                'special_requests': item.special_requests or 'None',
                'schedule_visit': 'Yes' if item.schedule_visit else 'No',
                'visit_date': item.visit_date.strftime('%Y-%m-%d %H:%M') if item.visit_date else 'N/A',
                'visit_confirmed': 'Yes' if item.visit_confirmed else 'No',
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M'),
            })
        elif model_type == 'marketplace_product':
            data.update({
                'title': item.title,
                'description': item.description or 'No description',
                'seller': item.seller.username,
                'category': item.category.name if item.category else 'Uncategorized',
                'price': f'Ksh {item.price}',
                'condition': item.get_condition_display(),
                'location': item.location,
                'is_sold': 'Yes' if item.is_sold else 'No',
                'views': item.views,
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M'),
                'size': item.size or 'N/A',
                'weight': f'{item.weight} kg' if item.weight else 'N/A',
                'dimensions': item.dimensions or 'N/A',
            })
        # Add more model types as needed...
        
        return JsonResponse({'success': True, 'data': data})
        
    except Exception as e:
        print(f"Error viewing details for {model_type}: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

# ================== EXPORT FUNCTIONS ==================

@login_required
def export_data(request, model_type):
    """Export data as CSV or JSON"""
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    format_type = request.GET.get('format', 'json')
    
    model_map = {
        'users': User,
        'religions': Religion,
        'politics': Politics,
        'music': Music,
        'ads': Advertisement,
        'news': News,
        'memos': Memo,
        'reels': Reel,
        'hostels': Hostel,
        'posts': Post,
        'events': Event,
        'bookings': Booking,
        'marketplace_products': MarketplaceProduct,
    }
    
    if model_type not in model_map:
        return JsonResponse({'error': 'Invalid model type'}, status=400)
    
    ModelClass = model_map[model_type]
    items = ModelClass.objects.all()
    
    if format_type == 'csv':
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{model_type}.csv"'
        
        writer = csv.writer(response)
        
        # Write headers based on model type
        if model_type == 'users':
            writer.writerow(['ID', 'Username', 'Email', 'First Name', 'Last Name', 'Is Staff', 'Is Active', 'Date Joined', 'Last Login'])
            for item in items:
                writer.writerow([
                    item.id,
                    item.username,
                    item.email,
                    item.first_name or '',
                    item.last_name or '',
                    'Yes' if item.is_staff else 'No',
                    'Active' if item.is_active else 'Inactive',
                    item.date_joined.strftime('%Y-%m-%d %H:%M') if item.date_joined else '',
                    item.last_login.strftime('%Y-%m-%d %H:%M') if item.last_login else ''
                ])
        elif model_type == 'religions':
            writer.writerow(['ID', 'Title', 'Description', 'Denomination', 'Followers', 'Is Active', 'Created At'])
            for item in items:
                writer.writerow([
                    item.id,
                    item.title,
                    item.description[:200] if item.description else '',
                    item.denomination or '',
                    item.get_followers(),
                    'Active' if item.is_active else 'Inactive',
                    item.created_at.strftime('%Y-%m-%d %H:%M') if item.created_at else ''
                ])
        # Add more model types as needed...
        
        return response
    
    else:  # JSON format
        data = []
        for item in items:
            if model_type == 'users':
                data.append({
                    'id': item.id,
                    'username': item.username,
                    'email': item.email,
                    'first_name': item.first_name or '',
                    'last_name': item.last_name or '',
                    'is_staff': item.is_staff,
                    'is_active': item.is_active,
                    'date_joined': item.date_joined.strftime('%Y-%m-%d %H:%M') if item.date_joined else None,
                    'last_login': item.last_login.strftime('%Y-%m-%d %H:%M') if item.last_login else None,
                })
            elif model_type == 'religions':
                data.append({
                    'id': item.id,
                    'title': item.title,
                    'description': item.description or '',
                    'denomination': item.denomination or '',
                    'followers': item.get_followers(),
                    'is_active': item.is_active,
                    'created_at': item.created_at.strftime('%Y-%m-%d %H:%M') if item.created_at else None,
                })
            # Add more model types as needed...
        
        return JsonResponse({'success': True, 'data': data})

# ================== SYSTEM MAINTENANCE ==================

@login_required
def system_maintenance(request):
    """Perform system maintenance tasks"""
    if not (request.user.is_superuser):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        try:
            action = request.POST.get('action')
            
            if action == 'clear_cache':
                from django.core.cache import cache
                cache.clear()
                messages.success(request, 'Cache cleared successfully!')
                
            elif action == 'cleanup_old_data':
                # Cleanup old data (example: delete logs older than 30 days)
                cutoff_date = timezone.now() - timedelta(days=30)
                
                # Delete old visitor logs
                old_logs = VisitorLog.objects.filter(visited_at__lt=cutoff_date)
                old_logs_count = old_logs.count()
                old_logs.delete()
                
                # Cleanup expired class schedules
                ClassSchedule.cleanup_expired()
                
                messages.success(request, f'Cleanup completed! Deleted {old_logs_count} old logs.')
                
            elif action == 'recalculate_stats':
                # Recalculate all statistics
                for hostel in Hostel.objects.all():
                    hostel.save()  # This triggers recalculation
                
                PoliticalStat.get_current_stats()
                
                messages.success(request, 'Statistics recalculated successfully!')
                
            else:
                messages.error(request, 'Invalid action specified.')
                
            return redirect('admin_panel')
            
        except Exception as e:
            print(f"Error in system maintenance: {str(e)}")
            messages.error(request, f'Error: {str(e)}')
            return redirect('admin_panel')
    
    return render(request, 'admin_maintenance.html')