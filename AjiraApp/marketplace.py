from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib import messages
import json
from .models import *
from .forms import *

def get_user_profile(user):
    try:
        profile = MarketplaceUserProfile.objects.get(user=user)
    except MarketplaceUserProfile.DoesNotExist:
        # Create a default profile if it doesn't exist
        profile = MarketplaceUserProfile.objects.create(
            user=user,
            user_type='buyer',
            is_verified=False
        )
    return profile

# ================ SINGLE PAGE VIEWS ================

class MarketplaceHomeView(View):
    """Main SPA view - serves the single HTML page"""
    def get(self, request):
        return render(request, 'marketplace/index.html')

# ================ API VIEWS ================

class MarketplaceHomeAPI(View):
    def get(self, request):
        categories = MarketplaceCategory.objects.annotate(
            product_count=Count('marketplaceproduct')
        )[:8].values('id', 'name', 'slug', 'icon_class', 'product_count')
        
        featured_products = MarketplaceProduct.objects.filter(
            is_sold=False
        ).select_related('seller', 'category').prefetch_related('images')[:12]
        
        product_list = []
        for product in featured_products:
            main_image = product.images.filter(is_main=True).first()
            product_list.append({
                'id': str(product.id),
                'title': product.title,
                'price': str(product.price),
                'condition': product.get_condition_display(),
                'location': product.location,
                'views': product.views,
                'image_url': main_image.image.url if main_image else '',
                'seller_name': product.seller.username,
                'seller_id': product.seller.id,
                'is_sold': product.is_sold
            })
        
        return JsonResponse({
            'categories': list(categories),
            'featured_products': product_list
        })

class MarketplaceProductListAPI(View):
    def get(self, request):
        queryset = MarketplaceProduct.objects.filter(is_sold=False).select_related(
            'seller', 'category'
        ).prefetch_related('images')
        
        search_query = request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(location__icontains=search_query)
            )
        
        category_slug = request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        products = []
        for product in queryset[:100]:  # Limit to 100 products for performance
            main_image = product.images.filter(is_main=True).first()
            products.append({
                'id': str(product.id),
                'title': product.title,
                'price': str(product.price),
                'condition': product.get_condition_display(),
                'location': product.location,
                'views': product.views,
                'image_url': main_image.image.url if main_image else '',
                'seller_name': product.seller.username,
                'seller_id': product.seller.id,
                'is_sold': product.is_sold
            })
        
        return JsonResponse({'products': products})

class MarketplaceProductDetailAPI(View):
    def get(self, request, pk):
        try:
            product = MarketplaceProduct.objects.get(id=pk)
            product.increment_views()
            
            images = []
            for img in product.images.all():
                images.append({
                    'image_url': img.image.url if img.image else '',
                    'is_main': img.is_main
                })
            
            seller_profile = get_user_profile(product.seller)
            
            data = {
                'id': str(product.id),
                'title': product.title,
                'description': product.description,
                'price': str(product.price),
                'condition': product.get_condition_display(),
                'location': product.location,
                'views': product.views,
                'created_at': product.created_at.isoformat(),
                'category': product.category.name if product.category else '',
                'seller_id': product.seller.id,
                'seller_name': product.seller.username,
                'seller_avatar': seller_profile.profile_image.url if seller_profile and seller_profile.profile_image else '',
                'images': images,
                'is_sold': product.is_sold
            }
            
            return JsonResponse(data)
        except MarketplaceProduct.DoesNotExist:
            return JsonResponse({'error': 'Product not found'}, status=404)

class MarketplaceCategoryListAPI(View):
    def get(self, request):
        categories = MarketplaceCategory.objects.annotate(
            product_count=Count('marketplaceproduct')
        ).values('id', 'name', 'slug', 'icon_class', 'description', 'product_count')
        
        return JsonResponse({'categories': list(categories)})

class MarketplaceCategoryProductsAPI(View):
    def get(self, request, slug):
        try:
            category = MarketplaceCategory.objects.get(slug=slug)
            products = MarketplaceProduct.objects.filter(
                category=category,
                is_sold=False
            ).select_related('seller').prefetch_related('images')
            
            product_list = []
            for product in products:
                main_image = product.images.filter(is_main=True).first()
                product_list.append({
                    'id': str(product.id),
                    'title': product.title,
                    'price': str(product.price),
                    'condition': product.get_condition_display(),
                    'location': product.location,
                    'views': product.views,
                    'image_url': main_image.image.url if main_image else '',
                    'seller_name': product.seller.username,
                    'is_sold': product.is_sold
                })
            
            return JsonResponse({
                'category': {
                    'id': category.id,
                    'name': category.name,
                    'description': category.description,
                    'slug': category.slug
                },
                'products': product_list
            })
        except MarketplaceCategory.DoesNotExist:
            return JsonResponse({'error': 'Category not found'}, status=404)

@method_decorator(csrf_exempt, name='dispatch')
class MarketplaceLoginAPI(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                profile = get_user_profile(user)
                
                return JsonResponse({
                    'success': True,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'is_staff': user.is_staff
                    },
                    'profile': {
                        'user_type': profile.user_type,
                        'is_verified': profile.is_verified
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid username or password'
                }, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON'
            }, status=400)

@method_decorator(csrf_exempt, name='dispatch')
class MarketplaceRegisterAPI(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            # Validate data
            if not all(k in data for k in ['username', 'email', 'phone_number', 'user_type', 'password1', 'password2']):
                return JsonResponse({
                    'success': False,
                    'error': 'Missing required fields'
                }, status=400)
            
            if User.objects.filter(username=data['username']).exists():
                return JsonResponse({
                    'success': False,
                    'error': 'Username already exists'
                }, status=400)
            
            if User.objects.filter(email=data['email']).exists():
                return JsonResponse({
                    'success': False,
                    'error': 'Email already registered'
                }, status=400)
            
            if data['password1'] != data['password2']:
                return JsonResponse({
                    'success': False,
                    'error': 'Passwords do not match'
                }, status=400)
            
            # Create user
            user = User.objects.create_user(
                username=data['username'],
                email=data['email'],
                password=data['password1']
            )
            
            # Create profile
            profile = MarketplaceUserProfile.objects.create(
                user=user,
                phone_number=data['phone_number'],
                user_type=data['user_type'],
                is_verified=False
            )
            
            # Auto-login
            login(request, user)
            
            return JsonResponse({
                'success': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'profile': {
                    'user_type': profile.user_type,
                    'is_verified': profile.is_verified
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON'
            }, status=400)

class MarketplaceAuthStatusAPI(View):
    def get(self, request):
        if request.user.is_authenticated:
            profile = get_user_profile(request.user)
            return JsonResponse({
                'is_authenticated': True,
                'user': {
                    'id': request.user.id,
                    'username': request.user.username,
                    'email': request.user.email,
                    'is_staff': request.user.is_staff
                },
                'profile': {
                    'user_type': profile.user_type,
                    'is_verified': profile.is_verified
                }
            })
        else:
            return JsonResponse({'is_authenticated': False})

@method_decorator(login_required, name='dispatch')
class MarketplaceLogoutAPI(View):
    def post(self, request):
        logout(request)
        return JsonResponse({'success': True})

@method_decorator(login_required, name='dispatch')
class MarketplaceDashboardAPI(View):
    def get(self, request):
        user = request.user
        profile = get_user_profile(user)
        
        stats = []
        messages = []
        orders = []
        
        if profile.user_type == 'seller' or user.is_staff:
            # Seller stats
            products_count = MarketplaceProduct.objects.filter(seller=user).count()
            sold_products = MarketplaceProduct.objects.filter(seller=user, is_sold=True).count()
            total_sales = MarketplaceOrder.objects.filter(
                seller=user, 
                status__in=['confirmed', 'shipped', 'delivered']
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            stats.extend([
                {'icon': 'fas fa-box', 'value': products_count, 'label': 'Products Listed'},
                {'icon': 'fas fa-check-circle', 'value': sold_products, 'label': 'Products Sold'},
                {'icon': 'fas fa-money-bill-wave', 'value': f'Ksh {total_sales}', 'label': 'Total Sales'},
            ])
            
            # Recent orders
            recent_orders = MarketplaceOrder.objects.filter(seller=user).order_by('-created_at')[:5]
            orders = [{
                'id': order.id,
                'product_title': order.product.title,
                'status': order.status,
                'status_display': order.get_status_display()
            } for order in recent_orders]
            
        else:
            # Buyer stats
            orders_placed = MarketplaceOrder.objects.filter(buyer=user).count()
            total_spent = MarketplaceOrder.objects.filter(buyer=user).aggregate(
                total=Sum('total_price'))['total'] or 0
            
            stats.extend([
                {'icon': 'fas fa-shopping-cart', 'value': orders_placed, 'label': 'Orders Placed'},
                {'icon': 'fas fa-money-bill-wave', 'value': f'Ksh {total_spent}', 'label': 'Total Spent'},
            ])
            
            # Recent orders
            recent_orders = MarketplaceOrder.objects.filter(buyer=user).order_by('-created_at')[:5]
            orders = [{
                'id': order.id,
                'product_title': order.product.title,
                'status': order.status,
                'status_display': order.get_status_display()
            } for order in recent_orders]
        
        # Messages
        recent_messages = MarketplaceMessage.objects.filter(
            receiver=user
        ).select_related('sender').order_by('-created_at')[:5]
        
        messages = [{
            'sender': msg.sender.username,
            'preview': msg.content[:50] + '...' if len(msg.content) > 50 else msg.content
        } for msg in recent_messages]
        
        # General stats
        unread_messages = MarketplaceMessage.objects.filter(
            receiver=user, 
            is_read=False
        ).count()
        
        stats.append({'icon': 'fas fa-comments', 'value': unread_messages, 'label': 'Unread Messages'})
        
        return JsonResponse({
            'stats': stats,
            'recent_orders': orders,
            'recent_messages': messages
        })

@method_decorator(login_required, name='dispatch')
class MarketplaceProfileAPI(View):
    def get(self, request):
        profile = get_user_profile(request.user)
        
        return JsonResponse({
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
            'phone_number': profile.phone_number,
            'bio': profile.bio,
            'user_type': profile.user_type,
            'user_type_display': profile.get_user_type_display(),
            'is_verified': profile.is_verified,
            'profile_image': profile.profile_image.url if profile.profile_image else None
        })
    
    def post(self, request):
        profile = get_user_profile(request.user)
        
        # Update User model
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')
        user.save()
        
        # Update Profile
        profile.phone_number = request.POST.get('phone_number', '')
        profile.bio = request.POST.get('bio', '')
        
        if 'profile_image' in request.FILES:
            profile.profile_image = request.FILES['profile_image']
        
        profile.save()
        
        return JsonResponse({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        })

@method_decorator(login_required, name='dispatch')
class MarketplaceMyProductsAPI(View):
    def get(self, request):
        products = MarketplaceProduct.objects.filter(seller=request.user).order_by('-created_at')
        
        product_list = []
        for product in products:
            main_image = product.images.filter(is_main=True).first()
            product_list.append({
                'id': str(product.id),
                'title': product.title,
                'price': str(product.price),
                'condition': product.get_condition_display(),
                'location': product.location,
                'views': product.views,
                'image_url': main_image.image.url if main_image else '',
                'is_sold': product.is_sold
            })
        
        return JsonResponse({'products': product_list})

@method_decorator(login_required, name='dispatch')
class MarketplaceMyOrdersAPI(View):
    def get(self, request):
        profile = get_user_profile(request.user)
        
        if profile.user_type == 'seller':
            orders = MarketplaceOrder.objects.filter(seller=request.user).order_by('-created_at')
        else:
            orders = MarketplaceOrder.objects.filter(buyer=request.user).order_by('-created_at')
        
        order_list = []
        for order in orders:
            order_list.append({
                'id': str(order.id),
                'product_title': order.product.title,
                'total_price': str(order.total_price),
                'status': order.status,
                'status_display': order.get_status_display(),
                'created_at': order.created_at.isoformat()
            })
        
        return JsonResponse({'orders': order_list})

@method_decorator(login_required, name='dispatch')
class MarketplaceMessagesAPI(View):
    def get(self, request):
        user = request.user
        
        # Get all conversations
        conversations = {}
        
        # Get all messages involving the user
        messages_list = MarketplaceMessage.objects.filter(
            Q(sender=user) | Q(receiver=user)
        ).select_related('sender', 'receiver', 'order').order_by('-created_at')
        
        # Group by other user
        for msg in messages_list:
            other_user = msg.receiver if msg.sender == user else msg.sender
            if other_user.id not in conversations:
                conversations[other_user.id] = {
                    'user': {
                        'id': other_user.id,
                        'username': other_user.username
                    },
                    'last_message': {
                        'content': msg.content,
                        'created_at': msg.created_at.isoformat()
                    },
                    'unread_count': 0,
                    'selected': False
                }
            
            if msg.receiver == user and not msg.is_read:
                conversations[other_user.id]['unread_count'] += 1
        
        # Check if a specific user is selected
        selected_user_id = request.GET.get('user_id')
        if selected_user_id:
            for conv in conversations.values():
                if str(conv['user']['id']) == selected_user_id:
                    conv['selected'] = True
                    break
        
        return JsonResponse({
            'conversations': list(conversations.values())
        })

@method_decorator(login_required, name='dispatch')
class MarketplaceConversationAPI(View):
    def get(self, request, user_id):
        try:
            other_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
        
        # Get messages between current user and other user
        messages = MarketplaceMessage.objects.filter(
            Q(sender=request.user, receiver=other_user) |
            Q(sender=other_user, receiver=request.user)
        ).order_by('created_at')
        
        # Mark messages as read
        messages.filter(receiver=request.user, is_read=False).update(is_read=True)
        
        message_list = []
        for msg in messages:
            message_list.append({
                'id': msg.id,
                'sender_id': msg.sender.id,
                'content': msg.content,
                'created_at': msg.created_at.isoformat()
            })
        
        # Get product info if it's an order conversation
        product_title = None
        if messages.exists() and messages.first().order:
            product_title = messages.first().order.product.title
        
        return JsonResponse({
            'messages': message_list,
            'other_user': {
                'id': other_user.id,
                'username': other_user.username
            },
            'product_title': product_title
        })

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class MarketplaceSendMessageAPI(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            receiver_id = data.get('receiver_id')
            content = data.get('content')
            
            if not receiver_id or not content:
                return JsonResponse({'success': False, 'error': 'Missing required fields'}, status=400)
            
            try:
                receiver = User.objects.get(id=receiver_id)
            except User.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Receiver not found'}, status=404)
            
            # Create message
            message = MarketplaceMessage.objects.create(
                sender=request.user,
                receiver=receiver,
                content=content,
                message_type='general'
            )
            
            return JsonResponse({
                'success': True,
                'message': {
                    'id': message.id,
                    'created_at': message.created_at.isoformat()
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)

@method_decorator(login_required, name='dispatch')
class MarketplaceMarkConversationReadAPI(View):
    def post(self, request, user_id):
        try:
            other_user = User.objects.get(id=user_id)
            
            # Mark all unread messages from this user as read
            MarketplaceMessage.objects.filter(
                sender=other_user,
                receiver=request.user,
                is_read=False
            ).update(is_read=True)
            
            return JsonResponse({'success': True})
            
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)

@method_decorator(login_required, name='dispatch')
class MarketplaceUnreadMessageCountAPI(View):
    def get(self, request):
        count = MarketplaceMessage.objects.filter(
            receiver=request.user,
            is_read=False
        ).count()
        
        return JsonResponse({'count': count})

@method_decorator(login_required, name='dispatch')
class MarketplaceRecentMessagesAPI(View):
    def get(self, request):
        messages = MarketplaceMessage.objects.filter(
            receiver=request.user
        ).select_related('sender').order_by('-created_at')[:10]
        
        message_list = []
        for msg in messages:
            message_list.append({
                'id': msg.id,
                'sender': msg.sender.username,
                'sender_id': msg.sender.id,
                'preview': msg.content[:50] + '...' if len(msg.content) > 50 else msg.content,
                'time': msg.created_at.strftime('%H:%M'),
                'unread': not msg.is_read
            })
        
        return JsonResponse({'messages': message_list})

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class MarketplaceProductCreateAPI(View):
    def post(self, request):
        try:
            # Check if user is verified
            profile = get_user_profile(request.user)
            if not profile.is_verified and not request.user.is_staff:
                return JsonResponse({
                    'success': False,
                    'error': 'You must be verified to upload products'
                }, status=403)
            
            # Create product
            product = MarketplaceProduct.objects.create(
                seller=request.user,
                title=request.POST.get('title'),
                description=request.POST.get('description'),
                price=request.POST.get('price'),
                condition=request.POST.get('condition'),
                location=request.POST.get('location'),
                category_id=request.POST.get('category')
            )
            
            # Handle images
            images = request.FILES.getlist('images')
            for i, image in enumerate(images[:5]):  # Limit to 5 images
                MarketplaceProductImage.objects.create(
                    product=product,
                    image=image,
                    is_main=(i == 0)  # First image is main
                )
            
            return JsonResponse({
                'success': True,
                'product_id': str(product.id)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)

# ================ LEGACY VIEWS (For backward compatibility) ================

@method_decorator(csrf_exempt, name='dispatch')
class MarketplaceProductSearchAPI(View):
    def get(self, request):
        query = request.GET.get('q', '')
        category_id = request.GET.get('category_id')
        
        products = MarketplaceProduct.objects.filter(is_sold=False)
        
        if query:
            products = products.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query)
            )
        
        if category_id:
            products = products.filter(category_id=category_id)
        
        products = products.select_related('seller', 'category').prefetch_related('images')[:20]
        
        data = []
        for product in products:
            main_image = product.images.filter(is_main=True).first()
            image_url = main_image.image.url if main_image else ''
            
            data.append({
                'id': str(product.id),
                'title': product.title,
                'price': str(product.price),
                'condition': product.get_condition_display(),
                'location': product.location,
                'image_url': image_url,
                'url': f"/marketplace/products/{product.id}/"
            })
        
        return JsonResponse({'products': data})

@login_required
def marketplace_mark_message_read(request, message_id):
    try:
        message = MarketplaceMessage.objects.get(id=message_id, receiver=request.user)
        message.is_read = True
        message.save()
        return JsonResponse({'success': True})
    except MarketplaceMessage.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)

# ================ ORDER APIs ================

@method_decorator(login_required, name='dispatch')
class MarketplaceOrderCreateAPI(View):
    def post(self, request, product_id):
        try:
            product = MarketplaceProduct.objects.get(id=product_id, is_sold=False)
        except MarketplaceProduct.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Product not found or already sold'}, status=404)
        
        try:
            data = json.loads(request.body)
            
            order = MarketplaceOrder.objects.create(
                product=product,
                buyer=request.user,
                seller=product.seller,
                quantity=data.get('quantity', 1),
                shipping_address=data.get('shipping_address', ''),
                phone_number=data.get('phone_number', ''),
                notes=data.get('notes', ''),
                total_price=product.price * data.get('quantity', 1)
            )
            
            # Create initial message
            MarketplaceMessage.objects.create(
                sender=request.user,
                receiver=product.seller,
                order=order,
                message_type='order',
                content=f"Order #{order.id} has been placed for {product.title}"
            )
            
            return JsonResponse({
                'success': True,
                'order_id': str(order.id)
            })
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

@method_decorator(login_required, name='dispatch')
class MarketplaceOrderDetailAPI(View):
    def get(self, request, order_id):
        try:
            order = MarketplaceOrder.objects.get(id=order_id)
            
            # Ensure only buyer, seller, or admin can view
            if not (request.user == order.buyer or request.user == order.seller or request.user.is_staff):
                return JsonResponse({'error': 'Not authorized'}, status=403)
            
            messages_list = MarketplaceMessage.objects.filter(order=order).order_by('created_at')
            
            messages_data = []
            for msg in messages_list:
                messages_data.append({
                    'id': msg.id,
                    'sender_id': msg.sender.id,
                    'sender_name': msg.sender.username,
                    'content': msg.content,
                    'created_at': msg.created_at.isoformat(),
                    'message_type': msg.message_type
                })
            
            return JsonResponse({
                'order': {
                    'id': str(order.id),
                    'product_title': order.product.title,
                    'product_id': str(order.product.id),
                    'buyer_name': order.buyer.username,
                    'seller_name': order.seller.username,
                    'quantity': order.quantity,
                    'total_price': str(order.total_price),
                    'status': order.status,
                    'status_display': order.get_status_display(),
                    'shipping_address': order.shipping_address,
                    'phone_number': order.phone_number,
                    'notes': order.notes,
                    'created_at': order.created_at.isoformat()
                },
                'messages': messages_data
            })
            
        except MarketplaceOrder.DoesNotExist:
            return JsonResponse({'error': 'Order not found'}, status=404)

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class MarketplaceUpdateOrderStatusAPI(View):
    def post(self, request, order_id):
        try:
            order = MarketplaceOrder.objects.get(id=order_id)
        except MarketplaceOrder.DoesNotExist:
            return JsonResponse({'error': 'Order not found'}, status=404)
        
        # Only seller or admin can update status
        if not (request.user == order.seller or request.user.is_staff):
            return JsonResponse({'error': 'Not authorized'}, status=403)
        
        try:
            data = json.loads(request.body)
            new_status = data.get('status')
            
            if new_status in dict(MarketplaceOrder.STATUS_CHOICES):
                order.status = new_status
                order.save()
                
                # Update product status if delivered
                if new_status == 'delivered':
                    order.product.is_sold = True
                    order.product.save()
                
                # Create status update message
                MarketplaceMessage.objects.create(
                    sender=request.user,
                    receiver=order.buyer,
                    order=order,
                    message_type='order',
                    content=f"Order status updated to {order.get_status_display()}"
                )
                
                return JsonResponse({
                    'success': True, 
                    'status': new_status,
                    'status_display': order.get_status_display()
                })
            
            return JsonResponse({'error': 'Invalid status'}, status=400)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)

# ================ VERIFICATION API ================

@method_decorator(login_required, name='dispatch')
class MarketplaceVerificationRequestAPI(View):
    def post(self, request):
        profile = get_user_profile(request.user)
        
        if 'document' in request.FILES:
            document = request.FILES['document']
            profile.verification_document = document
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Verification document submitted. Admin will review it.'
            })
        
        return JsonResponse({
            'success': False,
            'error': 'No document provided'
        }, status=400)

# ================ CATEGORY VIEW (For backward compatibility) ================

class MarketplaceCategoryView(ListView):
    model = MarketplaceProduct
    template_name = 'marketplace/category_products.html'
    context_object_name = 'products'
    paginate_by = 12
    
    def get_queryset(self):
        self.category = get_object_or_404(MarketplaceCategory, slug=self.kwargs['slug'])
        return MarketplaceProduct.objects.filter(
            category=self.category,
            is_sold=False
        ).select_related('seller').prefetch_related('images')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context

# ================ PRODUCT UPDATE API ================

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class MarketplaceProductUpdateAPI(View):
    def post(self, request, pk):
        try:
            product = MarketplaceProduct.objects.get(id=pk)
            
            if product.seller != request.user and not request.user.is_staff:
                return JsonResponse({
                    'success': False,
                    'error': 'You can only edit your own products.'
                }, status=403)
            
            # Update product fields
            product.title = request.POST.get('title', product.title)
            product.description = request.POST.get('description', product.description)
            product.price = request.POST.get('price', product.price)
            product.condition = request.POST.get('condition', product.condition)
            product.location = request.POST.get('location', product.location)
            
            if 'category' in request.POST:
                product.category_id = request.POST.get('category')
            
            product.save()
            
            # Handle image updates if provided
            if 'images' in request.FILES:
                # Delete existing images (optional - you might want to keep them)
                product.images.all().delete()
                
                images = request.FILES.getlist('images')
                for i, image in enumerate(images[:5]):
                    MarketplaceProductImage.objects.create(
                        product=product,
                        image=image,
                        is_main=(i == 0)
                    )
            
            return JsonResponse({
                'success': True,
                'product_id': str(product.id)
            })
            
        except MarketplaceProduct.DoesNotExist:
            return JsonResponse({'error': 'Product not found'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)