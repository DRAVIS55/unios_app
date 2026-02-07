# views.py - Updated with all chat functionality

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q, Count, Max, F, Subquery, OuterRef
from django.utils import timezone
from django.core.paginator import Paginator
from django.core.cache import cache
from django.forms.models import model_to_dict
from django.core.files.base import ContentFile
from django.db import transaction
import json
import uuid
import os
from datetime import datetime, timedelta
from decimal import Decimal
import mimetypes
from PIL import Image
import io
import time

from .models import *

# ================== AUTHENTICATION ==================
@csrf_exempt
def api_login(request):
    """API login endpoint"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                
                # Update user profile
                profile, created = UserProfile.objects.get_or_create(user=user)
                profile.online_status = True
                profile.last_seen = timezone.now()
                profile.save()
                
                return JsonResponse({
                    'status': 'success',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                    }
                })
            return JsonResponse({'status': 'error', 'message': 'Invalid credentials'}, status=401)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)

@csrf_exempt
@login_required
def api_logout(request):
    """API logout endpoint"""
    if request.method == 'POST':
        # Update user profile
        profile = getattr(request.user, 'profile', None)
        if profile:
            profile.online_status = False
            profile.save()
        
        logout(request)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=405)

# ================== MAIN CHAT VIEW ==================
@login_required
@ensure_csrf_cookie
def chat_dashboard(request):
    """Main chat dashboard"""
    context = {
        'user': request.user,
    }
    return render(request, 'Chat.html', context)

# ================== ROOM MANAGEMENT ==================
@login_required
def get_user_rooms(request):
    """Get all rooms for current user"""
    try:
        # Get rooms where user is a member
        rooms = ChatRoom.objects.filter(members=request.user).annotate(
            unread_count=Count('messages', filter=Q(messages__read_by=request.user) & Q(messages__is_deleted=False)),
            last_message_time=Max('messages__created_at')
        ).order_by('-updated_at')
        
        rooms_data = []
        for room in rooms:
            # Get last message preview
            last_message = room.messages.filter(is_deleted=False).last()
            
            room_data = {
                'id': str(room.room_id),
                'name': room.name,
                'type': room.room_type,
                'description': room.description,
                'is_public': room.is_public,
                'member_count': room.members.count(),
                'unread_count': room.unread_count or 0,
                'last_activity': room.last_message_time.isoformat() if room.last_message_time else room.updated_at.isoformat(),
                'created_at': room.created_at.isoformat(),
            }
            
            # For private chats, get the other user
            if room.room_type == 'private':
                other_user = room.members.exclude(id=request.user.id).first()
                if other_user:
                    room_data['name'] = other_user.username
                    room_data['other_user'] = {
                        'id': other_user.id,
                        'username': other_user.username,
                    }
            
            rooms_data.append(room_data)
        
        return JsonResponse({'rooms': rooms_data})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def create_room(request):
    """Create a new chat room"""
    try:
        name = request.POST.get('name', '').strip()
        room_type = request.POST.get('room_type', 'private')
        description = request.POST.get('description', '')
        is_public = request.POST.get('is_public', 'false') == 'true'
        member_ids = request.POST.getlist('members[]', [])
        
        if not name and room_type != 'private':
            return JsonResponse({'error': 'Room name is required'}, status=400)
        
        with transaction.atomic():
            # For private chats, check if room already exists between users
            if room_type == 'private' and len(member_ids) == 1:
                other_user_id = member_ids[0]
                try:
                    other_user = User.objects.get(id=other_user_id)
                    
                    # Check for existing private room
                    existing_room = ChatRoom.objects.filter(
                        room_type='private',
                        members=request.user
                    ).filter(
                        members=other_user
                    ).first()
                    
                    if existing_room:
                        return JsonResponse({
                            'status': 'success',
                            'room': {
                                'id': str(existing_room.room_id),
                                'name': other_user.username,
                                'type': 'private',
                                'description': f'Private chat with {other_user.username}',
                                'is_public': False,
                                'member_count': 2,
                            },
                            'message': 'Room already exists'
                        })
                    
                    # Create private room with both users' names
                    name = f"Private: {request.user.username} & {other_user.username}"
                    
                except User.DoesNotExist:
                    return JsonResponse({'error': 'User not found'}, status=404)
            
            # Create room
            room = ChatRoom.objects.create(
                name=name,
                room_type=room_type,
                description=description,
                is_public=is_public,
                creator=request.user,
            )
            
            # Add creator as member
            room.members.add(request.user)
            
            # Add other members
            for user_id in member_ids:
                try:
                    user = User.objects.get(id=user_id)
                    if user != request.user:
                        room.members.add(user)
                        
                        # Create notification for invited users
                        Notification.objects.create(
                            user=user,
                            notification_type='system',
                            title=f'Invited to {room.name}',
                            message=f'{request.user.username} invited you to join {room.name}',
                            related_user=request.user,
                            related_room=room,
                        )
                except User.DoesNotExist:
                    pass
            
            # Create system message
            Message.objects.create(
                room=room,
                sender=request.user,
                content=f'Chat created by {request.user.username}',
                message_type='system',
            )
        
        return JsonResponse({
            'status': 'success',
            'room': {
                'id': str(room.room_id),
                'name': room.name,
                'type': room.room_type,
                'description': room.description,
                'is_public': room.is_public,
                'member_count': room.members.count(),
                'created_at': room.created_at.isoformat(),
            }
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== MESSAGE MANAGEMENT ==================
@login_required
def get_messages(request, room_id):
    """Get messages for a room with pagination"""
    try:
        room = ChatRoom.objects.get(room_id=room_id)
        
        # Check if user is member of room
        if not room.is_public and not room.members.filter(id=request.user.id).exists():
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 50))
        
        messages = room.messages.filter(is_deleted=False).select_related(
            'sender', 'reply_to', 'reply_to__sender'
        ).prefetch_related('mentions', 'reactions', 'read_by').order_by('-created_at')
        
        # Paginate
        paginator = Paginator(messages, limit)
        page_obj = paginator.get_page(page)
        
        # Mark messages as read
        unread_messages = room.messages.filter(is_deleted=False).exclude(read_by=request.user)
        for msg in unread_messages[:100]:  # Limit to 100 at a time
            msg.read_by.add(request.user)
        
        messages_data = []
        for msg in reversed(page_obj.object_list):  # Reverse for chronological order
            # Get reactions grouped by type
            reactions_data = {}
            for reaction in msg.reactions.all():
                if reaction.reaction_type not in reactions_data:
                    reactions_data[reaction.reaction_type] = {
                        'type': reaction.reaction_type,
                        'emoji': Reaction.REACTION_TYPES_DICT.get(reaction.reaction_type, ''),
                        'count': 0,
                        'users': []
                    }
                reactions_data[reaction.reaction_type]['count'] += 1
                reactions_data[reaction.reaction_type]['users'].append({
                    'id': reaction.user.id,
                    'username': reaction.user.username
                })
            
            messages_data.append({
                'id': str(msg.message_id),
                'room_id': str(room.room_id),
                'sender': {
                    'id': msg.sender.id,
                    'username': msg.sender.username,
                    'avatar': msg.sender.profile.avatar.url if hasattr(msg.sender, 'profile') and msg.sender.profile.avatar else None,
                },
                'content': msg.content,
                'message_type': msg.message_type,
                'file_url': msg.file.url if msg.file else None,
                'thumbnail_url': msg.thumbnail.url if msg.thumbnail else None,
                'file_name': os.path.basename(msg.file.name) if msg.file else None,
                'file_size': msg.file_size,
                'file_size_display': msg.get_file_size_display(),
                'mentions': [{'id': u.id, 'username': u.username} for u in msg.mentions.all()],
                'reply_to': {
                    'id': str(msg.reply_to.message_id) if msg.reply_to else None,
                    'sender': msg.reply_to.sender.username if msg.reply_to else None,
                    'content': msg.reply_to.content[:100] if msg.reply_to else None,
                } if msg.reply_to else None,
                'reactions': list(reactions_data.values()),
                'is_edited': msg.is_edited,
                'is_deleted': msg.is_deleted,
                'created_at': msg.created_at.isoformat(),
                'timestamp': msg.created_at.strftime('%H:%M'),
                'is_own': msg.sender == request.user,
                'is_read': msg.read_by.filter(id=request.user.id).exists(),
            })
        
        return JsonResponse({
            'messages': messages_data,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
            'page': page_obj.number,
            'total_pages': paginator.num_pages,
            'total_messages': paginator.count,
        })
        
    except ChatRoom.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def send_message(request, room_id):
    """Send a message to a room"""
    try:
        room = ChatRoom.objects.get(room_id=room_id)
        
        # Check if user is member
        if not room.is_public and not room.members.filter(id=request.user.id).exists():
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        # Get message data
        content = request.POST.get('content', '').strip()
        message_type = request.POST.get('message_type', 'text')
        reply_to_id = request.POST.get('reply_to')
        
        # Handle file upload
        file = request.FILES.get('file')
        
        if not content and not file:
            return JsonResponse({'error': 'Message cannot be empty'}, status=400)
        
        with transaction.atomic():
            # Handle reply
            reply_to = None
            if reply_to_id:
                try:
                    reply_to = Message.objects.get(message_id=reply_to_id)
                except Message.DoesNotExist:
                    pass
            
            # Create message
            message = Message.objects.create(
                room=room,
                sender=request.user,
                content=content,
                message_type=message_type,
                reply_to=reply_to,
            )
            
            # Handle file upload
            if file:
                message.file = file
                message.file_size = file.size
                
                # Generate thumbnail for images
                if message_type == 'image':
                    try:
                        img = Image.open(file)
                        img.thumbnail((300, 300))
                        
                        # Save thumbnail
                        thumb_io = io.BytesIO()
                        if img.mode in ('RGBA', 'LA'):
                            background = Image.new('RGB', img.size, (255, 255, 255))
                            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else img)
                            img = background
                        
                        img.save(thumb_io, format='JPEG', quality=85)
                        message.thumbnail.save(
                            f"thumb_{file.name}",
                            ContentFile(thumb_io.getvalue()),
                            save=False
                        )
                    except Exception as e:
                        print(f"Error creating thumbnail: {e}")
                
                message.save()
            
            # Extract mentions
            import re
            mention_pattern = r'@(\w+)'
            mentions = re.findall(mention_pattern, content)
            for username in mentions:
                try:
                    user = User.objects.get(username=username)
                    message.mentions.add(user)
                    
                    # Create notification for mention
                    if user != request.user:
                        Notification.objects.create(
                            user=user,
                            notification_type='mention',
                            title=f"You were mentioned by {request.user.username}",
                            message=f"{request.user.username} mentioned you in {room.name}: {content[:100]}",
                            related_user=request.user,
                            related_message=message,
                            related_room=room,
                        )
                except User.DoesNotExist:
                    pass
            
            # Update room's updated timestamp
            room.updated_at = timezone.now()
            room.save()
            
            # Create notifications for other members (except sender)
            for member in room.members.exclude(id=request.user.id):
                if member != request.user:
                    Notification.objects.create(
                        user=member,
                        notification_type='message',
                        title=f"New message in {room.name}",
                        message=f"{request.user.username}: {content[:100] if content else 'Sent a file'}",
                        related_user=request.user,
                        related_message=message,
                        related_room=room,
                    )
        
        # Return message data
        return JsonResponse({
            'status': 'success',
            'message': {
                'id': str(message.message_id),
                'sender': {
                    'id': request.user.id,
                    'username': request.user.username,
                    'avatar': request.user.profile.avatar.url if hasattr(request.user, 'profile') and request.user.profile.avatar else None,
                },
                'content': message.content,
                'message_type': message.message_type,
                'file_url': message.file.url if message.file else None,
                'thumbnail_url': message.thumbnail.url if message.thumbnail else None,
                'file_name': os.path.basename(message.file.name) if message.file else None,
                'created_at': message.created_at.isoformat(),
                'timestamp': message.created_at.strftime('%H:%M'),
            }
        })
        
    except ChatRoom.DoesNotExist:
        return JsonResponse({'error': 'Room not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def react_to_message(request, message_id):
    """Add/remove reaction to a message"""
    try:
        message = Message.objects.get(message_id=message_id)
        reaction_type = request.POST.get('reaction_type')
        
        if reaction_type not in dict(Reaction.REACTION_TYPES):
            return JsonResponse({'error': 'Invalid reaction type'}, status=400)
        
        # Check if user already reacted with this type
        existing_reaction = Reaction.objects.filter(
            message=message,
            user=request.user,
            reaction_type=reaction_type
        ).first()
        
        if existing_reaction:
            # Remove reaction
            existing_reaction.delete()
            action = 'removed'
        else:
            # Remove any other reaction from same user
            Reaction.objects.filter(message=message, user=request.user).delete()
            # Add new reaction
            Reaction.objects.create(
                message=message,
                user=request.user,
                reaction_type=reaction_type
            )
            action = 'added'
            
            # Create notification for reaction
            if message.sender != request.user:
                Notification.objects.create(
                    user=message.sender,
                    notification_type='reaction',
                    title=f"{request.user.username} reacted to your message",
                    message=f"{request.user.username} reacted with {Reaction.REACTION_TYPES_DICT[reaction_type]} to your message",
                    related_user=request.user,
                    related_message=message,
                )
        
        # Get updated reactions
        reactions = message.reactions.values('reaction_type').annotate(
            count=Count('id'),
        ).order_by('-count')
        
        reactions_data = []
        for r in reactions:
            reactions_data.append({
                'type': r['reaction_type'],
                'emoji': Reaction.REACTION_TYPES_DICT.get(r['reaction_type'], ''),
                'count': r['count'],
            })
        
        return JsonResponse({
            'status': 'success',
            'action': action,
            'reactions': reactions_data,
        })
        
    except Message.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def edit_message(request, message_id):
    """Edit a message"""
    try:
        message = Message.objects.get(message_id=message_id)
        
        # Check if user owns the message
        if message.sender != request.user:
            return JsonResponse({'error': 'Cannot edit other users messages'}, status=403)
        
        new_content = request.POST.get('content', '').strip()
        if not new_content and not message.file:
            return JsonResponse({'error': 'Content cannot be empty'}, status=400)
        
        message.content = new_content
        message.is_edited = True
        message.updated_at = timezone.now()
        message.save()
        
        return JsonResponse({
            'status': 'success',
            'message': {
                'id': str(message.message_id),
                'content': message.content,
                'is_edited': message.is_edited,
                'updated_at': message.updated_at.isoformat(),
            }
        })
        
    except Message.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def delete_message(request, message_id):
    """Soft delete a message"""
    try:
        message = Message.objects.get(message_id=message_id)
        
        # Check if user owns the message or is admin
        if message.sender != request.user and not request.user.is_staff:
            return JsonResponse({'error': 'Cannot delete other users messages'}, status=403)
        
        message.is_deleted = True
        message.content = '[Message deleted]'
        if message.file:
            message.file.delete(save=False)
            message.file = None
        message.save()
        
        return JsonResponse({'status': 'success'})
        
    except Message.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== USER MANAGEMENT ==================
@login_required
def search_users(request):
    """Search for users"""
    query = request.GET.get('q', '').strip()
    limit = int(request.GET.get('limit', 20))
    
    if not query or len(query) < 1:
        return JsonResponse({'users': []})
    
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(email__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query)
    ).exclude(id=request.user.id).select_related('profile')[:limit]
    
    users_data = []
    for user in users:
        users_data.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'avatar': user.profile.avatar.url if hasattr(user, 'profile') and user.profile.avatar else None,
            'is_online': user.profile.is_online() if hasattr(user, 'profile') else False,
            'last_seen': user.profile.last_seen.isoformat() if hasattr(user, 'profile') and user.profile.last_seen else None,
        })
    
    return JsonResponse({'users': users_data})

@login_required
def get_online_users(request):
    """Get currently online users"""
    online_users = User.objects.filter(
        profile__online_status=True
    ).exclude(id=request.user.id).select_related('profile')
    
    users_data = []
    for user in online_users:
        users_data.append({
            'id': user.id,
            'username': user.username,
            'avatar': user.profile.avatar.url if user.profile.avatar else None,
            'last_seen': user.profile.last_seen.isoformat(),
        })
    
    return JsonResponse({'online_users': users_data})

@login_required
def get_user_profile(request):
    """Get current user profile"""
    profile = getattr(request.user, 'profile', None)
    if not profile:
        profile = UserProfile.objects.create(user=request.user)
    
    return JsonResponse({
        'user': {
            'id': request.user.id,
            'username': request.user.username,
            'email': request.user.email,
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'date_joined': request.user.date_joined.isoformat(),
        },
        'profile': {
            'bio': profile.bio,
            'avatar': profile.avatar.url if profile.avatar else None,
            'online_status': profile.online_status,
            'is_online': profile.is_online(),
            'last_seen': profile.last_seen.isoformat(),
            'theme_preference': profile.theme_preference,
            'notification_enabled': profile.notification_enabled,
            'created_at': profile.created_at.isoformat(),
        }
    })

@login_required
@require_POST
@csrf_exempt
def update_profile(request):
    """Update user profile"""
    profile = getattr(request.user, 'profile', None)
    if not profile:
        profile = UserProfile.objects.create(user=request.user)
    
    try:
        # Update fields
        if 'bio' in request.POST:
            profile.bio = request.POST['bio']
        
        if 'theme_preference' in request.POST:
            profile.theme_preference = request.POST['theme_preference']
        
        if 'notification_enabled' in request.POST:
            profile.notification_enabled = request.POST['notification_enabled'] == 'true'
        
        # Handle avatar upload
        avatar = request.FILES.get('avatar')
        if avatar:
            # Validate image
            try:
                img = Image.open(avatar)
                img.verify()
                
                # Resize if too large
                img = Image.open(avatar)
                if img.size[0] > 500 or img.size[1] > 500:
                    img.thumbnail((500, 500))
                    
                    # Save resized image
                    thumb_io = io.BytesIO()
                    if img.mode in ('RGBA', 'LA'):
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else img)
                        img = background
                    
                    img.save(thumb_io, format='JPEG', quality=90)
                    profile.avatar.save(
                        f"avatar_{request.user.id}.jpg",
                        ContentFile(thumb_io.getvalue()),
                        save=False
                    )
                else:
                    profile.avatar = avatar
                    
            except Exception as e:
                return JsonResponse({'error': f'Invalid image: {str(e)}'}, status=400)
        
        profile.save()
        
        return JsonResponse({
            'status': 'success',
            'profile': {
                'bio': profile.bio,
                'avatar': profile.avatar.url if profile.avatar else None,
                'theme_preference': profile.theme_preference,
                'notification_enabled': profile.notification_enabled,
            }
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== FRIEND SYSTEM ==================
@login_required
@require_POST
@csrf_exempt
def send_friend_request(request):
    """Send friend request to another user"""
    try:
        user_id = request.POST.get('user_id')
        
        try:
            to_user = User.objects.get(id=user_id)
            
            if to_user == request.user:
                return JsonResponse({'error': 'Cannot send friend request to yourself'}, status=400)
            
            # Check if relationship already exists
            existing = UserRelationship.objects.filter(
                Q(from_user=request.user, to_user=to_user) |
                Q(from_user=to_user, to_user=request.user)
            ).first()
            
            if existing:
                if existing.relationship_type == 'friend':
                    return JsonResponse({'error': 'Already friends'}, status=400)
                elif existing.relationship_type == 'blocked':
                    return JsonResponse({'error': 'User is blocked'}, status=403)
                elif existing.relationship_type == 'pending':
                    return JsonResponse({'error': 'Friend request already sent'}, status=400)
            
            # Create friend request
            relationship = UserRelationship.objects.create(
                from_user=request.user,
                to_user=to_user,
                relationship_type='pending'
            )
            
            # Create notification
            Notification.objects.create(
                user=to_user,
                notification_type='friend_request',
                title='New Friend Request',
                message=f'{request.user.username} sent you a friend request',
                related_user=request.user,
            )
            
            return JsonResponse({'status': 'success'})
            
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def respond_friend_request(request):
    """Accept or reject friend request"""
    try:
        request_id = request.POST.get('request_id')
        action = request.POST.get('action')  # 'accept' or 'reject'
        
        try:
            relationship = UserRelationship.objects.get(id=request_id, to_user=request.user)
            
            if action == 'accept':
                relationship.relationship_type = 'friend'
                relationship.save()
                
                # Create notification for requester
                Notification.objects.create(
                    user=relationship.from_user,
                    notification_type='friend_accept',
                    title='Friend Request Accepted',
                    message=f'{request.user.username} accepted your friend request',
                    related_user=request.user,
                )
                
            elif action == 'reject':
                relationship.delete()
            else:
                return JsonResponse({'error': 'Invalid action'}, status=400)
            
            return JsonResponse({'status': 'success'})
            
        except UserRelationship.DoesNotExist:
            return JsonResponse({'error': 'Friend request not found'}, status=404)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def get_friends(request):
    """Get user's friends"""
    try:
        friendships = UserRelationship.objects.filter(
            Q(from_user=request.user, relationship_type='friend') |
            Q(to_user=request.user, relationship_type='friend')
        ).select_related('from_user', 'to_user', 'from_user__profile', 'to_user__profile')
        
        friends = []
        for friendship in friendships:
            if friendship.from_user == request.user:
                friend = friendship.to_user
            else:
                friend = friendship.from_user
            
            profile = getattr(friend, 'profile', None)
            friends.append({
                'id': friend.id,
                'username': friend.username,
                'avatar': profile.avatar.url if profile and profile.avatar else None,
                'is_online': profile.is_online() if profile else False,
                'last_seen': profile.last_seen.isoformat() if profile else None,
            })
        
        return JsonResponse({'friends': friends})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== NOTIFICATION SYSTEM ==================
@login_required
def get_notifications(request):
    """Get user notifications"""
    try:
        unread_only = request.GET.get('unread_only', 'false') == 'true'
        limit = int(request.GET.get('limit', 50))
        
        notifications = request.user.notifications.all()
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        notifications = notifications.order_by('-created_at')[:limit]
        
        notifications_data = []
        for notif in notifications:
            notifications_data.append({
                'id': notif.id,
                'type': notif.notification_type,
                'title': notif.title,
                'message': notif.message,
                'related_user': {
                    'id': notif.related_user.id,
                    'username': notif.related_user.username,
                } if notif.related_user else None,
                'related_room': {
                    'id': str(notif.related_room.room_id),
                    'name': notif.related_room.name,
                } if notif.related_room else None,
                'is_read': notif.is_read,
                'created_at': notif.created_at.isoformat(),
                'timestamp': notif.created_at.strftime('%H:%M'),
            })
        
        return JsonResponse({'notifications': notifications_data})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def mark_notification_read(request, notification_id):
    """Mark notification as read"""
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        return JsonResponse({'status': 'success'})
    except Notification.DoesNotExist:
        return JsonResponse({'error': 'Notification not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@require_POST
@csrf_exempt
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    try:
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== REPORT SYSTEM ==================
@login_required
@require_POST
@csrf_exempt
def submit_report(request):
    """Submit a report"""
    try:
        report_type = request.POST.get('report_type')
        description = request.POST.get('description', '').strip()
        reported_user_id = request.POST.get('reported_user_id')
        reported_message_id = request.POST.get('reported_message_id')
        evidence = request.FILES.get('evidence')
        screenshots = request.FILES.get('screenshots')
        
        if not description:
            return JsonResponse({'error': 'Description is required'}, status=400)
        
        # Validate report type
        if report_type not in dict(Report.REPORT_TYPES):
            return JsonResponse({'error': 'Invalid report type'}, status=400)
        
        # Get reported user if provided
        reported_user = None
        if reported_user_id:
            try:
                reported_user = User.objects.get(id=reported_user_id)
            except User.DoesNotExist:
                pass
        
        # Get reported message if provided
        reported_message = None
        if reported_message_id:
            try:
                reported_message = Message.objects.get(message_id=reported_message_id)
            except Message.DoesNotExist:
                pass
        
        # Create report
        report = Report.objects.create(
            reporter=request.user,
            reported_user=reported_user,
            reported_message=reported_message,
            report_type=report_type,
            description=description,
            evidence=evidence,
            screenshots=screenshots,
        )
        
        return JsonResponse({
            'status': 'success',
            'report_id': str(report.report_id),
            'message': 'Report submitted successfully. Our team will review it.',
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def get_user_reports(request):
    """Get reports submitted by user"""
    try:
        reports = Report.objects.filter(reporter=request.user).order_by('-created_at')
        
        reports_data = []
        for report in reports:
            reports_data.append({
                'id': str(report.report_id),
                'type': report.get_report_type_display(),
                'description': report.description,
                'status': report.get_status_display(),
                'admin_notes': report.admin_notes,
                'created_at': report.created_at.isoformat(),
                'updated_at': report.updated_at.isoformat(),
            })
        
        return JsonResponse({'reports': reports_data})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== SYSTEM STATS ==================
@login_required
def get_system_stats(request):
    """Get system statistics"""
    try:
        # Get or create today's stats
        today = timezone.now().date()
        stats, created = SystemStats.objects.get_or_create(
            recorded_at__date=today,
            defaults={
                'total_messages': Message.objects.count(),
                'total_users': User.objects.count(),
                'total_files': Message.objects.filter(file__isnull=False).count(),
                'total_storage_used': sum(
                    msg.file_size for msg in Message.objects.filter(file__isnull=False)
                ),
            }
        )
        
        # Update if not created
        if not created:
            stats.total_messages = Message.objects.count()
            stats.total_users = User.objects.count()
            stats.total_files = Message.objects.filter(file__isnull=False).count()
            stats.total_storage_used = sum(
                msg.file_size for msg in Message.objects.filter(file__isnull=False)
            )
            stats.save()
        
        # Get online users count
        online_count = User.objects.filter(profile__online_status=True).count()
        
        # Get recent activity
        recent_messages = Message.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).count()
        
        return JsonResponse({
            'stats': {
                'total_messages': stats.total_messages,
                'total_users': stats.total_users,
                'total_files': stats.total_files,
                'total_storage_used': stats.total_storage_used,
                'storage_display': stats.get_storage_display(),
                'online_users': online_count,
                'recent_messages_24h': recent_messages,
                'recorded_at': stats.recorded_at.isoformat(),
            }
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== FILE UPLOAD ==================
@login_required
@require_POST
@csrf_exempt
def upload_file(request):
    """Upload a file and return URL"""
    try:
        if 'file' not in request.FILES:
            return JsonResponse({'error': 'No file provided'}, status=400)
        
        file = request.FILES['file']
        
        # Validate file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if file.size > max_size:
            return JsonResponse({'error': 'File too large (max 10MB)'}, status=400)
        
        # Validate file type
        allowed_types = [
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'application/pdf',
            'text/plain',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/zip',
            'audio/mpeg', 'audio/wav',
            'video/mp4', 'video/webm',
        ]
        
        if file.content_type not in allowed_types:
            return JsonResponse({'error': 'File type not allowed'}, status=400)
        
        # Save file
        import os
        from django.core.files.storage import default_storage
        
        # Create unique filename
        ext = os.path.splitext(file.name)[1]
        filename = f"uploads/{timezone.now().strftime('%Y/%m/%d')}/{uuid.uuid4()}{ext}"
        
        saved_path = default_storage.save(filename, file)
        file_url = default_storage.url(saved_path)
        
        return JsonResponse({
            'status': 'success',
            'file_url': file_url,
            'file_name': file.name,
            'file_size': file.size,
            'file_type': file.content_type,
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# ================== WEBSOCKET/SSE ENDPOINTS ==================
import json
import time

from django.http import StreamingHttpResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404

from .models import ChatRoom, Message


@login_required
def message_stream(request, room_id):
    """
    Server-Sent Events (SSE) stream for real-time chat updates
    """

    def event_stream():
        last_id = 0

        try:
            # Get chat room
            room = get_object_or_404(ChatRoom, room_id=room_id)

            # Check access permissions
            if not room.is_public and not room.members.filter(id=request.user.id).exists():
                error_payload = {"error": "Access denied"}
                yield f"data: {json.dumps(error_payload)}\n\n"
                return

            while True:
                # Fetch new messages
                new_messages = (
                    Message.objects
                    .filter(
                        room=room,
                        id__gt=last_id,
                        is_deleted=False
                    )
                    .select_related("sender")
                    .order_by("id")[:10]
                )

                if new_messages:
                    last_id = new_messages.last().id

                    for message in new_messages:
                        payload = {
                            "type": "new_message",
                            "message": {
                                "id": str(message.message_id),
                                "sender": {
                                    "id": message.sender.id,
                                    "username": message.sender.username,
                                },
                                "content": message.content,
                                "message_type": message.message_type,
                                "created_at": message.created_at.isoformat(),
                            }
                        }

                        # SSE-compliant format
                        yield f"data: {json.dumps(payload)}\n\n"

                # Prevent CPU overuse
                time.sleep(1)

        except GeneratorExit:
            # Client disconnected cleanly
            return

        except Exception as e:
            error_payload = {"error": str(e)}
            yield f"data: {json.dumps(error_payload)}\n\n"

    response = StreamingHttpResponse(
        streaming_content=event_stream(),
        content_type="text/event-stream"
    )

    # Required SSE headers
    response["Cache-Control"] = "no-cache"
    response["Connection"] = "keep-alive"
    response["X-Accel-Buffering"] = "no"

    return response

