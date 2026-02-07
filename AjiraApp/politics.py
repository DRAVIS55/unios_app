from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.conf import settings
import json
from decimal import Decimal
from .models import (
    PoliticalPost, PoliticalLeader, PostSupport, 
    Donation, PoliticalComment, PoliticalStat
)
from .forms import (
    CampusPoliticalPostForm, CampusPoliticalSupportForm,
    CampusPoliticalDonationForm, CampusPoliticalCommentForm,
    CampusPoliticalLeaderForm, CampusPoliticalRegistrationForm,
    CampusPoliticalLoginForm
)

# Main page view
def campus_political_platform(request):
    """Main platform page"""
    return render(request, 'politics/index.html')


# API Views
@require_GET
def api_posts_politics(request):
    """API endpoint to get posts with filtering"""
    location_type = request.GET.get('location_type', 'all')
    content_type = request.GET.get('content_type', 'all')
    is_fundraiser = request.GET.get('is_fundraiser', 'false').lower() == 'true'
    page = int(request.GET.get('page', 1))
    
    # Build queryset
    posts = PoliticalPost.objects.filter(is_approved=True)
    
    if location_type != 'all':
        posts = posts.filter(location_type=location_type)
    
    if content_type != 'all':
        posts = posts.filter(content_type=content_type)
    
    if is_fundraiser:
        posts = posts.filter(is_fundraiser=True)
    
    # Pagination
    paginator = Paginator(posts, 12)  # 12 posts per page
    page_obj = paginator.get_page(page)
    
    # Prepare response data
    posts_data = []
    for post in page_obj:
        # Get file URL safely as string
        if post.file and hasattr(post.file, 'url'):
            # Use request.build_absolute_uri to get full URL
            file_url = request.build_absolute_uri(post.file.url)
        else:
            file_url = None
        
        # Get fundraising percentage safely
        if hasattr(post, 'fundraising_percentage'):
            fundraising_percentage = float(post.fundraising_percentage) 
        else:
            fundraising_percentage = 0.0
        
        posts_data.append({
            'id': post.id,
            'title': post.title,
            'description': post.description,
            'user': post.user.username,
            'content_type': post.content_type,
            'location_type': post.location_type,
            'party': post.party,
            'file_url': file_url,  # Now a string or None
            'is_fundraiser': post.is_fundraiser,
            'fundraising_goal': float(post.fundraising_goal) if post.fundraising_goal else 0.0,
            'funds_raised': float(post.funds_raised) if post.funds_raised else 0.0,
            'fundraising_percentage': fundraising_percentage,
            'support_count': post.support_count,
            'comment_count': post.comment_count,
            'created_at': post.created_at.strftime('%b %d, %Y %I:%M %p'),
            'is_image': post.is_image() if hasattr(post, 'is_image') and callable(post.is_image) else False,
            'is_video': post.is_video() if hasattr(post, 'is_video') and callable(post.is_video) else False,
        })
    
    return JsonResponse({
        'success': True,
        'posts': posts_data,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'current_page': page_obj.number,
        'total_pages': paginator.num_pages,
    })

@require_GET
def api_leaders_politics(request):
    """API endpoint to get leaders"""
    leaders = PoliticalLeader.objects.filter(is_active=True).order_by('-support_count')
    
    leaders_data = []
    for leader in leaders:
        # Get avatar URL safely as string
        if leader.avatar and hasattr(leader.avatar, 'url'):
            avatar_url = request.build_absolute_uri(leader.avatar.url)
        else:
            avatar_url = None
        
        leaders_data.append({
            'id': leader.id,
            'name': leader.name,
            'position': leader.position,
            'bio': leader.bio,
            'avatar_url': avatar_url,  # Now a string or None
            'party': leader.party,
            'support_count': leader.support_count,
            'total_funds_raised': float(leader.total_funds_raised) if leader.total_funds_raised else 0.0,
        })
    
    return JsonResponse({
        'success': True,
        'leaders': leaders_data,
    })


@csrf_exempt
@require_POST
def api_login_politics(request):
    """API endpoint for login"""
    try:
        data = json.loads(request.body)
        username = data.get('username')
        password = data.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return JsonResponse({
                'success': True,
                'username': user.username,
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Invalid credentials'
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
@require_POST
def api_register_politics(request):
    """API endpoint for registration"""
    try:
        data = json.loads(request.body)
        form = CampusPoliticalRegistrationForm(data)
        
        if form.is_valid():
            user = form.save()
            login(request, user)
            return JsonResponse({
                'success': True,
                'username': user.username,
            })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@csrf_exempt
@login_required
@require_POST
def api_create_post_politics(request):
    """API endpoint to create a post"""
    try:
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'Authentication required',
                'error_type': 'authentication'
            })
        
        # Create form data
        minimal_data = {
            'title': request.POST.get('title', ''),
            'description': request.POST.get('description', ''),
            'content_type': request.POST.get('content_type', 'text'),
            'location_type': request.POST.get('location_type', 'campus'),
            'party': request.POST.get('party', ''),
            'is_fundraiser': request.POST.get('is_fundraiser', 'false').lower() in ['true', '1', 'yes'],
            'fundraising_goal': request.POST.get('fundraising_goal', '0') or '0'
        }
        
        # Create and validate form
        form = CampusPoliticalPostForm(minimal_data, request.FILES)
        
        if not form.is_valid():
            return JsonResponse({
                'success': False,
                'errors': form.errors.get_json_data(),
                'error_type': 'form_validation'
            })
        
        # Save the form
        post = form.save(commit=False)
        post.user = request.user
        
        # Set default values
        post.support_count = 0
        post.comment_count = 0
        post.is_approved = True
        post.funds_raised = Decimal('0.00')
        
        # Handle file if present
        if request.FILES and 'file' in request.FILES:
            post.file = request.FILES['file']
        
        # Save the post
        post.save()
        
        # Update stats
        stats = PoliticalStat.get_current_stats()
        stats.total_posts = PoliticalPost.objects.filter(is_approved=True).count()
        stats.save()
        
        return JsonResponse({
            'success': True,
            'post_id': post.id,
            'message': 'Post created successfully'
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
@csrf_exempt
@login_required
@require_POST
def api_support_politics(request):
    """API endpoint to add support to post or leader"""
    try:
        data = json.loads(request.body)
        support_type = data.get('support_type')
        
        if support_type == 'post':
            post_id = data.get('post_id')
            post = get_object_or_404(PoliticalPost, id=post_id)
            
            # Check if already supported
            existing_support = PostSupport.objects.filter(
                user=request.user, 
                post=post
            ).first()
            
            if existing_support:
                return JsonResponse({
                    'success': True,
                    'created': False,
                    'message': 'Already supported'
                })
            
            # Create support
            support = PostSupport.objects.create(
                user=request.user,
                support_type='post',
                post=post,
                message=data.get('message', '')
            )
            
            # Update post support count
            post.support_count += 1
            post.save()
            
        elif support_type == 'leader':
            leader_id = data.get('leader_id')
            leader = get_object_or_404(PoliticalLeader, id=leader_id)
            
            # Check if already supported
            existing_support = PostSupport.objects.filter(
                user=request.user, 
                leader=leader
            ).first()
            
            if existing_support:
                return JsonResponse({
                    'success': True,
                    'created': False,
                    'message': 'Already supported'
                })
            
            # Create support
            support = PostSupport.objects.create(
                user=request.user,
                support_type='leader',
                leader=leader,
                message=data.get('message', '')
            )
            
            # Update leader support count
            leader.support_count += 1
            leader.save()
        
        else:
            return JsonResponse({
                'success': False,
                'error': 'Invalid support type'
            })
        
        # Update stats
        stats = PoliticalStat.get_current_stats()
        stats.total_supports = PostSupport.objects.count()
        stats.save()
        
        return JsonResponse({
            'success': True,
            'created': True,
            'message': 'Support added successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
@login_required
@require_POST
def api_donate_politics(request):
    """API endpoint to make a donation"""
    try:
        data = json.loads(request.body)
        fundraiser_id = data.get('fundraiser_id')
        amount = float(data.get('amount', 0))
        
        post = get_object_or_404(PoliticalPost, id=fundraiser_id, is_fundraiser=True)
        
        # Create donation
        donation = Donation.objects.create(
            user=request.user,
            post=post,
            amount=amount,
            message=data.get('message', ''),
            anonymous=data.get('anonymous', False)
        )
        
        # Update post funds
        post.funds_raised = Decimal(amount) + post.funds_raised
        post.save()
        
        # Update leader funds if post has a leader
        if hasattr(post.user, 'political_leader'):
            leader = post.user.political_leader
            leader.total_funds_raised += amount
            leader.save()
        
        # Update stats
        stats = PoliticalStat.get_current_stats()
        stats.total_funds_raised = PoliticalPost.objects.aggregate(
            total=Sum('funds_raised')
        )['total'] or 0.00
        stats.total_donations = Donation.objects.count()
        stats.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Donation of ${amount:.2f} successful'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_GET
def api_comments_politics(request, post_id):
    """API endpoint to get comments for a post"""
    post = get_object_or_404(PoliticalPost, id=post_id)
    comments = PoliticalComment.objects.filter(post=post, is_approved=True)
    
    comments_data = []
    for comment in comments:
        comments_data.append({
            'id': comment.id,
            'user': comment.user.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%b %d, %Y %I:%M %p'),
        })
    
    return JsonResponse({
        'success': True,
        'comments': comments_data,
    })


@csrf_exempt
@login_required
@require_POST
def api_add_comment_politics(request, post_id):
    """API endpoint to add a comment"""
    try:
        post = get_object_or_404(PoliticalPost, id=post_id)
        data = json.loads(request.body)
        content = data.get('content', '').strip()
        
        if content:
            comment = PoliticalComment.objects.create(
                post=post,
                user=request.user,
                content=content
            )
            
            # Update post comment count
            post.comment_count += 1
            post.save()
            
            return JsonResponse({
                'success': True,
                'comment_id': comment.id,
                'message': 'Comment added successfully'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Comment content is required'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_GET
def api_statistics_politics(request):
    """API endpoint to get statistics"""
    stats = PoliticalStat.get_current_stats()
    
    return JsonResponse({
        'success': True,
        'total_posts': stats.total_posts,
        'total_leaders': stats.total_leaders,
        'total_funds': float(stats.total_funds_raised) if stats.total_funds_raised else 0.0,
        'total_supports': stats.total_supports,
        'total_donations': stats.total_donations,
    })


@login_required
def api_user_info_politics(request):
    """Get current user info"""
    if request.user.is_authenticated:
        return JsonResponse({
            'success': True,
            'username': request.user.username,
            'email': request.user.email,
            'is_authenticated': True
        })
    return JsonResponse({
        'success': True,
        'is_authenticated': False
    })


@login_required
@require_POST
def api_logout_politics(request):
    """API endpoint for logout"""
    logout(request)
    return JsonResponse({
        'success': True,
        'message': 'Logged out successfully'
    })


@csrf_exempt
@login_required
@require_POST
def api_update_leader_profile_politics(request):
    """Update or create leader profile"""
    try:
        leader, created = PoliticalLeader.objects.get_or_create(user=request.user)
        form = CampusPoliticalLeaderForm(request.POST, request.FILES, instance=leader)
        
        if form.is_valid():
            form.save()
            
            # Update stats
            stats = PoliticalStat.get_current_stats()
            stats.total_leaders = PoliticalLeader.objects.filter(is_active=True).count()
            stats.save()
            
            return JsonResponse({
                'success': True,
                'created': created,
                'message': 'Leader profile updated successfully'
            })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })



# Helper function to check authentication for AJAX requests
def check_auth_ajax_politics(request):
    """Check if user is authenticated for AJAX requests"""
    return JsonResponse({
        'is_authenticated': request.user.is_authenticated,
        'username': request.user.username if request.user.is_authenticated else None
    })