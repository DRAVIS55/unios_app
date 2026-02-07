from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseBadRequest
from django.db.models import Q, Count
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import json
import base64
from .models import *
from .forms import *

def religion_home(request):
    """Single page application for religion platform"""
    current_religion = None
    user_pref = None
    
    if request.user.is_authenticated:
        try:
            user_pref = UserReligionPreference.objects.get(user=request.user)
            current_religion = user_pref.current_religion
        except UserReligionPreference.DoesNotExist:
            # Create default preference if doesn't exist
            user_pref = UserReligionPreference.objects.create(user=request.user)
    
    if not current_religion:
        current_religion = Religion.objects.filter(is_active=True).first()
    
    active_religions = Religion.objects.filter(is_active=True)
    
    context = {
        'religions': active_religions,
        'current_religion': current_religion,
        'user_pref': user_pref,
    }
    
    if current_religion:
        try:
            context['daily_motivation'] = DailyMotivation.objects.filter(
                religion=current_religion,
                date=timezone.now().date()
            ).first()
        except:
            context['daily_motivation'] = None
            
        context.update({
            'recent_scriptures': Scripture.objects.filter(
                religion=current_religion
            ).order_by('-created_at')[:5],
            'upcoming_events': Event.objects.filter(
                religion=current_religion,
                start_time__gte=timezone.now()
            ).order_by('start_time')[:5],
            'recent_posts': Post.objects.filter(
                religion=current_religion
            ).select_related('user').prefetch_related('likes', 'comments').order_by('-created_at')[:10],
        })
    else:
        context.update({
            'daily_motivation': None,
            'recent_scriptures': Scripture.objects.none(),
            'upcoming_events': Event.objects.none(),
            'recent_posts': Post.objects.none(),
        })
    
    return render(request, 'religion/home.html', context)

# API Endpoints
@csrf_exempt
@login_required
def api_switch_religion(request, religion_id):
    """API to switch current religion"""
    if request.method == 'POST':
        try:
            religion = get_object_or_404(Religion, id=religion_id, is_active=True)
            user_pref, created = UserReligionPreference.objects.get_or_create(user=request.user)
            user_pref.switch_religion(religion)
            
            return JsonResponse({
                'status': 'success',
                'message': f'Switched to {religion.title}',
                'religion': {
                    'id': religion.id,
                    'title': religion.title,
                    'denomination': religion.denomination,
                    'followers_count': religion.get_followers_count(),
                    'icon_url': religion.icon.url if religion.icon else None,
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
def api_get_all_religions(request):
    """API to get all active religions"""
    religions = Religion.objects.filter(is_active=True)
    religions_data = []
    for religion in religions:
        religions_data.append({
            'id': religion.id,
            'title': religion.title,
            'denomination': religion.denomination,
            'description': religion.description,
            'icon_url': religion.icon.url if religion.icon else None,
            'primary_color': religion.primary_color,
            'secondary_color': religion.secondary_color,
            'followers_count': religion.get_followers_count()
        })
    
    return JsonResponse({
        'status': 'success',
        'religions': religions_data
    })

@csrf_exempt
@login_required
def api_follow_religion(request, religion_id):
    """API to follow/unfollow religion"""
    if request.method == 'POST':
        try:
            religion = get_object_or_404(Religion, id=religion_id, is_active=True)
            user_pref, created = UserReligionPreference.objects.get_or_create(user=request.user)
            
            # Check if already following
            is_following = religion in user_pref.followed_religions.all()
            
            if is_following:
                user_pref.unfollow_religion(religion)
                is_following = False
            else:
                user_pref.follow_religion(religion)
                is_following = True
            
            return JsonResponse({
                'status': 'success',
                'is_following': is_following,
                'followers_count': religion.get_followers_count(),
                'message': f'{"Following" if is_following else "Unfollowed"} {religion.title}'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_create_post(request):
    """API to create a new post - FIXED for image upload"""
    if request.method == 'POST':
        try:
            # Handle both JSON and form-data
            if request.content_type == 'application/json':
                data = json.loads(request.body.decode('utf-8'))
                religion_id = data.get('religion_id')
                content = data.get('content', '').strip()
                emoji = data.get('emoji', '')
                
                religion = get_object_or_404(Religion, id=religion_id, is_active=True)
                
                post = Post.objects.create(
                    religion=religion,
                    user=request.user,
                    content=content,
                    emoji=emoji
                )
                
                # Handle base64 image if present
                image_data = data.get('image_data')
                if image_data:
                    # Decode base64 image
                    format, imgstr = image_data.split(';base64,')
                    ext = format.split('/')[-1]
                    data = ContentFile(base64.b64decode(imgstr), name=f'post_{post.id}.{ext}')
                    post.image.save(f'post_{post.id}.{ext}', data, save=True)
                
            else:  # multipart/form-data
                religion_id = request.POST.get('religion_id')
                content = request.POST.get('content', '').strip()
                emoji = request.POST.get('emoji', '')
                
                if not content:
                    return JsonResponse({'status': 'error', 'message': 'Content is required'})
                
                religion = get_object_or_404(Religion, id=religion_id, is_active=True)
                
                post = Post.objects.create(
                    religion=religion,
                    user=request.user,
                    content=content,
                    emoji=emoji
                )
                
                # Handle image upload if present
                if 'image' in request.FILES:
                    post.image = request.FILES['image']
                    post.save()
            
            return JsonResponse({
                'status': 'success',
                'post': {
                    'id': post.id,
                    'content': post.content,
                    'emoji': post.emoji,
                    'user': {
                        'username': post.user.username,
                        'initial': post.user.username[0].upper() if post.user.username else 'U'
                    },
                    'created_at': post.created_at.strftime('%b %d, %Y %I:%M %p'),
                    'like_count': 0,
                    'comment_count': 0,
                    'image_url': post.image.url if post.image else None
                },
                'message': 'Post created successfully'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_like_post(request, post_id):
    """API to like/unlike a post"""
    if request.method == 'POST':
        try:
            post = get_object_or_404(Post, id=post_id)
            
            if post.likes.filter(id=request.user.id).exists():
                post.likes.remove(request.user)
                liked = False
            else:
                post.likes.add(request.user)
                liked = True
            
            return JsonResponse({
                'status': 'success',
                'liked': liked,
                'like_count': post.like_count(),
                'message': f'Post {"liked" if liked else "unliked"}'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_add_comment(request, post_id):
    """API to add comment to post"""
    if request.method == 'POST':
        try:
            post = get_object_or_404(Post, id=post_id)
            data = json.loads(request.body)
            content = data.get('content', '').strip()
            emoji = data.get('emoji', '')
            
            if not content:
                return JsonResponse({'status': 'error', 'message': 'Comment content is required'})
            
            comment = Comment.objects.create(
                post=post,
                user=request.user,
                content=content,
                emoji=emoji
            )
            
            return JsonResponse({
                'status': 'success',
                'comment': {
                    'id': comment.id,
                    'content': comment.content,
                    'emoji': comment.emoji,
                    'user': comment.user.username,
                    'created_at': comment.created_at.strftime('%b %d, %Y %I:%M %p'),
                    'like_count': 0
                },
                'message': 'Comment added successfully'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_like_comment(request, comment_id):
    """API to like/unlike comment"""
    if request.method == 'POST':
        try:
            comment = get_object_or_404(Comment, id=comment_id)
            
            if comment.likes.filter(id=request.user.id).exists():
                comment.likes.remove(request.user)
                liked = False
            else:
                comment.likes.add(request.user)
                liked = True
            
            return JsonResponse({
                'status': 'success',
                'liked': liked,
                'like_count': comment.like_count(),
                'message': f'Comment {"liked" if liked else "unliked"}'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_attend_event(request, event_id):
    """API to attend/unattend event"""
    if request.method == 'POST':
        try:
            event = get_object_or_404(Event, id=event_id)
            
            if event.attendees.filter(id=request.user.id).exists():
                event.attendees.remove(request.user)
                attending = False
            else:
                event.attendees.add(request.user)
                attending = True
            
            return JsonResponse({
                'status': 'success',
                'attending': attending,
                'attendee_count': event.attendee_count(),
                'message': f'{"Attending" if attending else "Not attending"} event'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_like_scripture(request, scripture_id):
    """API to like/unlike scripture"""
    if request.method == 'POST':
        try:
            scripture = get_object_or_404(Scripture, id=scripture_id)
            
            if scripture.likes.filter(id=request.user.id).exists():
                scripture.likes.remove(request.user)
                liked = False
            else:
                scripture.likes.add(request.user)
                liked = True
            
            return JsonResponse({
                'status': 'success',
                'liked': liked,
                'like_count': scripture.like_count(),
                'message': f'Scripture {"liked" if liked else "unliked"}'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

def api_get_scripture_detail(request, scripture_id):
    """API to get scripture detail"""
    try:
        scripture = get_object_or_404(Scripture, id=scripture_id)
        
        return JsonResponse({
            'status': 'success',
            'scripture': {
                'id': scripture.id,
                'title': scripture.title,
                'content': scripture.content,
                'category': scripture.get_category_display(),
                'category_code': scripture.category,
                'chapter': scripture.chapter,
                'verse': scripture.verse,
                'tags': scripture.tags,
                'audio_url': scripture.audio_url,
                'religion': {
                    'id': scripture.religion.id,
                    'title': scripture.religion.title
                },
                'likes': scripture.like_count(),
                'is_liked': scripture.is_liked_by(request.user) if request.user.is_authenticated else False,
                'created_at': scripture.created_at.strftime('%b %d, %Y %I:%M %p'),
                'created_by': scripture.created_by.username if scripture.created_by else 'Unknown'
            }
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

# Data fetching APIs
def api_get_scriptures(request, religion_id):
    """API to fetch scriptures with filtering"""
    try:
        page = int(request.GET.get('page', 1))
        category = request.GET.get('category', '')
        search = request.GET.get('search', '')
        per_page = 10
        
        if religion_id and religion_id != 'all':
            scriptures = Scripture.objects.filter(religion_id=religion_id)
        else:
            scriptures = Scripture.objects.all()
        
        if category:
            scriptures = scriptures.filter(category=category)
        
        if search:
            scriptures = scriptures.filter(
                Q(title__icontains=search) |
                Q(content__icontains=search) |
                Q(tags__icontains=search)
            )
        
        paginator = Paginator(scriptures.order_by('-created_at'), per_page)
        page_obj = paginator.get_page(page)
        
        scriptures_data = []
        for scripture in page_obj:
            scriptures_data.append({
                'id': scripture.id,
                'title': scripture.title,
                'content': scripture.content[:200] + '...' if len(scripture.content) > 200 else scripture.content,
                'full_content': scripture.content,
                'category': scripture.get_category_display(),
                'category_code': scripture.category,
                'religion': {
                    'id': scripture.religion.id,
                    'title': scripture.religion.title
                },
                'likes': scripture.like_count(),
                'is_liked': scripture.is_liked_by(request.user) if request.user.is_authenticated else False,
                'created_at': scripture.created_at.strftime('%b %d, %Y'),
                'tags': scripture.tags.split(',') if scripture.tags else [],
                'chapter': scripture.chapter,
                'verse': scripture.verse
            })
        
        return JsonResponse({
            'status': 'success',
            'scriptures': scriptures_data,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
            'page': page,
            'total_pages': paginator.num_pages,
            'total_count': paginator.count
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

def api_get_all_scriptures(request):
    """API to get all scriptures"""
    return api_get_scriptures(request, 'all')

def api_get_events(request, religion_id):
    """API to fetch events with filtering"""
    try:
        page = int(request.GET.get('page', 1))
        event_type = request.GET.get('type', '')
        date_filter = request.GET.get('date_filter', 'upcoming')
        per_page = 10
        
        if religion_id and religion_id != 'all':
            events = Event.objects.filter(religion_id=religion_id)
        else:
            events = Event.objects.all()
        
        if event_type:
            events = events.filter(event_type=event_type)
        
        now = timezone.now()
        if date_filter == 'past':
            events = events.filter(end_time__lt=now)
        elif date_filter == 'ongoing':
            events = events.filter(start_time__lte=now, end_time__gte=now)
        else:  # upcoming
            events = events.filter(start_time__gte=now)
        
        paginator = Paginator(events.order_by('start_time'), per_page)
        page_obj = paginator.get_page(page)
        
        events_data = []
        for event in page_obj:
            events_data.append({
                'id': event.id,
                'title': event.title,
                'description': event.description[:150] + '...' if len(event.description) > 150 else event.description,
                'full_description': event.description,
                'event_type': event.get_event_type_display(),
                'event_type_code': event.event_type,
                'location': event.location,
                'start_time': event.start_time.strftime('%b %d, %Y %I:%M %p'),
                'end_time': event.end_time.strftime('%b %d, %Y %I:%M %p'),
                'is_virtual': event.is_virtual,
                'virtual_link': event.virtual_link,
                'attendees': event.attendee_count(),
                'is_attending': event.is_attending(request.user) if request.user.is_authenticated else False,
                'religion': {
                    'id': event.religion.id,
                    'title': event.religion.title
                },
                'image_url': event.image.url if event.image else None,
                'created_by': event.created_by.username if event.created_by else 'Unknown'
            })
        
        return JsonResponse({
            'status': 'success',
            'events': events_data,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
            'page': page,
            'total_pages': paginator.num_pages,
            'total_count': paginator.count
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

def api_get_all_events(request):
    """API to get all events"""
    return api_get_events(request, 'all')

def api_get_posts(request, religion_id):
    """API to fetch posts"""
    try:
        page = int(request.GET.get('page', 1))
        per_page = 10
        
        if religion_id and religion_id != 'all':
            posts = Post.objects.filter(religion_id=religion_id)
        else:
            posts = Post.objects.all()
        
        paginator = Paginator(posts.order_by('-created_at'), per_page)
        page_obj = paginator.get_page(page)
        
        posts_data = []
        for post in page_obj:
            posts_data.append({
                'id': post.id,
                'content': post.content,
                'emoji': post.emoji,
                'user': {
                    'username': post.user.username,
                    'initial': post.user.username[0].upper() if post.user.username else 'U'
                },
                'religion': {
                    'id': post.religion.id,
                    'title': post.religion.title
                },
                'likes': post.like_count(),
                'is_liked': post.likes.filter(id=request.user.id).exists() if request.user.is_authenticated else False,
                'comments': post.comment_count(),
                'created_at': post.created_at.strftime('%b %d, %Y %I:%M %p'),
                'image_url': post.image.url if post.image else None,
                'comments_list': [{
                    'id': comment.id,
                    'content': comment.content,
                    'emoji': comment.emoji,
                    'user': comment.user.username,
                    'likes': comment.like_count(),
                    'is_liked': comment.likes.filter(id=request.user.id).exists() if request.user.is_authenticated else False,
                    'created_at': comment.created_at.strftime('%b %d, %Y %I:%M %p')
                } for comment in post.comments.all()[:3]]
            })
        
        return JsonResponse({
            'status': 'success',
            'posts': posts_data,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
            'page': page,
            'total_pages': paginator.num_pages,
            'total_count': paginator.count
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

def api_get_daily_motivation(request, religion_id):
    """API to get daily motivation"""
    try:
        date_str = request.GET.get('date', '')
        
        if date_str:
            try:
                date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                date = timezone.now().date()
        else:
            date = timezone.now().date()
        
        religion = get_object_or_404(Religion, id=religion_id, is_active=True)
        motivation = DailyMotivation.objects.filter(religion=religion, date=date).first()
        
        if motivation:
            data = {
                'id': motivation.id,
                'title': motivation.title,
                'content': motivation.content,
                'author': motivation.author,
                'date': motivation.date.strftime('%b %d, %Y'),
                'formatted_date': motivation.date.strftime('%B %d, %Y'),
                'image_url': motivation.image.url if motivation.image else None
            }
        else:
            data = None
        
        # Get previous and next dates
        prev_date = (date - timezone.timedelta(days=1)).strftime('%Y-%m-%d')
        next_date = (date + timezone.timedelta(days=1)).strftime('%Y-%m-%d')
        
        return JsonResponse({
            'status': 'success',
            'motivation': data,
            'current_date': date.strftime('%Y-%m-%d'),
            'formatted_current_date': date.strftime('%B %d, %Y'),
            'prev_date': prev_date,
            'next_date': next_date
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

def api_get_daily_history(request, religion_id):
    """API to get daily motivation history"""
    try:
        religion = get_object_or_404(Religion, id=religion_id, is_active=True)
        history = DailyMotivation.objects.filter(
            religion=religion
        ).order_by('-date')[:6]
        
        history_data = []
        for day in history:
            history_data.append({
                'id': day.id,
                'title': day.title,
                'excerpt': day.get_excerpt(),
                'date': day.date.strftime('%Y-%m-%d'),
                'formatted_date': day.date.strftime('%b %d')
            })
        
        return JsonResponse({
            'status': 'success',
            'history': history_data
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

def api_get_religion_stats(request, religion_id):
    """API to get religion statistics"""
    try:
        religion = get_object_or_404(Religion, id=religion_id, is_active=True)
        
        stats = {
            'scriptures_count': Scripture.objects.filter(religion=religion).count(),
            'events_count': Event.objects.filter(religion=religion).count(),
            'posts_count': Post.objects.filter(religion=religion).count(),
            'followers_count': religion.get_followers_count(),
            'daily_motivations': DailyMotivation.objects.filter(religion=religion).count(),
            'is_following': False
        }
        
        if request.user.is_authenticated:
            try:
                user_pref = UserReligionPreference.objects.get(user=request.user)
                stats['is_following'] = religion in user_pref.followed_religions.all()
            except UserReligionPreference.DoesNotExist:
                pass
        
        return JsonResponse({
            'status': 'success',
            'religion': {
                'id': religion.id,
                'title': religion.title,
                'denomination': religion.denomination,
                'description': religion.description,
                'primary_color': religion.primary_color,
                'secondary_color': religion.secondary_color,
                'icon_url': religion.icon.url if religion.icon else None,
                'cover_url': religion.cover_image.url if religion.cover_image else None
            },
            'stats': stats
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@csrf_exempt
@login_required
def api_create_scripture(request):
    """API to create scripture"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            religion_id = data.get('religion_id')
            title = data.get('title', '').strip()
            content = data.get('content', '').strip()
            category = data.get('category', 'daily')
            
            if not title or not content:
                return JsonResponse({'status': 'error', 'message': 'Title and content are required'})
            
            religion = get_object_or_404(Religion, id=religion_id, is_active=True)
            
            scripture = Scripture.objects.create(
                religion=religion,
                title=title,
                content=content,
                category=category,
                chapter=data.get('chapter', ''),
                verse=data.get('verse', ''),
                tags=data.get('tags', ''),
                audio_url=data.get('audio_url', ''),
                created_by=request.user
            )
            
            return JsonResponse({
                'status': 'success',
                'scripture': {
                    'id': scripture.id,
                    'title': scripture.title,
                    'content': scripture.content,
                    'category': scripture.get_category_display(),
                    'category_code': scripture.category,
                    'created_at': scripture.created_at.strftime('%b %d, %Y %I:%M %p'),
                    'likes': 0
                },
                'message': 'Scripture created successfully'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@csrf_exempt
@login_required
def api_create_event(request):
    """API to create event"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            religion_id = data.get('religion_id')
            title = data.get('title', '').strip()
            description = data.get('description', '').strip()
            event_type = data.get('event_type', 'worship')
            location = data.get('location', '').strip()
            start_time = data.get('start_time')
            end_time = data.get('end_time')
            
            if not title or not description or not location or not start_time or not end_time:
                return JsonResponse({'status': 'error', 'message': 'All fields are required'})
            
            religion = get_object_or_404(Religion, id=religion_id, is_active=True)
            
            event = Event.objects.create(
                religion=religion,
                title=title,
                description=description,
                event_type=event_type,
                location=location,
                start_time=timezone.datetime.fromisoformat(start_time.replace('Z', '+00:00')),
                end_time=timezone.datetime.fromisoformat(end_time.replace('Z', '+00:00')),
                is_virtual=data.get('is_virtual', False),
                virtual_link=data.get('virtual_link', ''),
                created_by=request.user
            )
            
            return JsonResponse({
                'status': 'success',
                'event': {
                    'id': event.id,
                    'title': event.title,
                    'description': event.description,
                    'event_type': event.get_event_type_display(),
                    'event_type_code': event.event_type,
                    'start_time': event.start_time.strftime('%b %d, %Y %I:%M %p'),
                    'location': event.location,
                    'attendees': 0,
                    'is_attending': False
                },
                'message': 'Event created successfully'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})
