# serializers.py - Updated to reference correct models
from django.urls import reverse
from rest_framework import serializers
from .models import *
import uuid
from django.db.models import Count

# ===============================
# USER SERIALIZERS
# ===============================

class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    initials = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name', 'initials']
        read_only_fields = ['id', 'username', 'email']
    
    def get_full_name(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name if name else obj.username
    
    def get_initials(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        if name:
            return ''.join([part[0].upper() for part in name.split() if part])[:2]
        return obj.username[:2].upper()

# ===============================
# HOSTEL MODELS SERIALIZERS
# ===============================

# Media Serializers
class HostelMediaSerializer(serializers.ModelSerializer):
    media_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    is_image = serializers.SerializerMethodField()
    is_video = serializers.SerializerMethodField()
    is_youtube = serializers.SerializerMethodField()
    media_type_display = serializers.CharField(source='get_media_type_display', read_only=True)
    
    class Meta:
        model = HostelMedia
        fields = ['id', 'media_type', 'media_type_display', 'media_url', 'thumbnail_url', 
                 'title', 'description', 'file_size', 'is_featured', 'display_order',
                 'is_image', 'is_video', 'is_youtube', 'created_at']
    
    def get_media_url(self, obj):
        return obj.get_media_url
    
    def get_thumbnail_url(self, obj):
        return obj.get_thumbnail_url
    
    def get_file_size(self, obj):
        if obj.file and hasattr(obj.file, 'size'):
            return obj.file.size
        return 0
    
    def get_is_image(self, obj):
        return obj.is_image()
    
    def get_is_video(self, obj):
        return obj.is_video()
    
    def get_is_youtube(self, obj):
        return obj.media_type == 'youtube'

class RoomMediaSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    
    class Meta:
        model = RoomMedia
        fields = ['id', 'image_url', 'thumbnail_url', 'caption', 'is_primary',
                 'display_order', 'file_size', 'created_at']
    
    def get_image_url(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return obj.image.url
        return None
    
    def get_thumbnail_url(self, obj):
        # For compatibility - same as image_url
        return self.get_image_url(obj)
    
    def get_file_size(self, obj):
        if obj.image and hasattr(obj.image, 'size'):
            return obj.image.size
        return 0

# Room Serializers
class SimpleRoomSerializer(serializers.ModelSerializer):
    room_type_display = serializers.CharField(source='get_room_type_display', read_only=True)
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    primary_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Room
        fields = ['id', 'room_number', 'room_type', 'room_type_display', 
                 'price_per_month', 'is_available', 'hostel_name', 'primary_image']
    
    def get_primary_image(self, obj):
        primary_media = obj.media.filter(is_primary=True).first()
        if primary_media and primary_media.image:
            return primary_media.image.url
        return None

class EnhancedRoomSerializer(serializers.ModelSerializer):
    media = RoomMediaSerializer(many=True, read_only=True)
    hostel_info = serializers.SerializerMethodField()
    room_type_display = serializers.CharField(source='get_room_type_display', read_only=True)
    total_price = serializers.SerializerMethodField()
    features_list = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    is_occupied = serializers.SerializerMethodField()
    
    class Meta:
        model = Room
        fields = ['id', 'room_number', 'room_type', 'room_type_display',
                 'title', 'description', 'size_sqft', 'capacity', 'beds',
                 'has_bathroom', 'has_kitchen', 'has_ac', 'has_wifi',
                 'has_tv', 'has_balcony', 'price_per_month', 'security_deposit',
                 'total_price', 'utilities_included', 'is_available',
                 'is_occupied', 'available_from', 'floor', 'wing', 'directions',
                 'media', 'hostel_info', 'features_list', 'primary_image',
                 'created_at', 'updated_at']
    
    def get_hostel_info(self, obj):
        return {
            'id': obj.hostel.id,
            'name': obj.hostel.name,
            'location': obj.hostel.location,
            'contact_phone': obj.hostel.contact_phone,
            'contact_email': obj.hostel.contact_email,
        }
    
    def get_total_price(self, obj):
        return obj.total_price
    
    def get_features_list(self, obj):
        return obj.get_features_list()
    
    def get_primary_image(self, obj):
        primary_media = obj.media.filter(is_primary=True).first()
        if primary_media and primary_media.image:
            return primary_media.image.url
        return None
    
    def get_is_occupied(self, obj):
        return obj.is_occupied

class RoomSerializer(EnhancedRoomSerializer):
    """Backward compatibility alias"""
    pass

# Hostel Serializers
class SimpleHostelSerializer(serializers.ModelSerializer):
    landlord_info = serializers.SerializerMethodField()
    main_image_url = serializers.SerializerMethodField()
    min_price = serializers.SerializerMethodField()
    max_price = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    available_rooms = serializers.SerializerMethodField()
    amenities_list = serializers.SerializerMethodField()
    
    class Meta:
        model = Hostel
        fields = ['id', 'name', 'description', 'location', 'main_image_url',
                 'landlord_info', 'min_price', 'max_price', 'average_rating',
                 'review_count', 'total_rooms', 'available_rooms', 'amenities_list',
                 'is_verified', 'featured', 'contact_phone', 'contact_email',
                 'created_at']
    
    def get_landlord_info(self, obj):
        if obj.landlord:
            return {
                'id': obj.landlord.id,
                'username': obj.landlord.username,
                'name': f"{obj.landlord.first_name} {obj.landlord.last_name}".strip() or obj.landlord.username,
            }
        return None
    
    def get_main_image_url(self, obj):
        return obj.get_main_image_url
    
    def get_min_price(self, obj):
        return float(obj.min_price)
    
    def get_max_price(self, obj):
        return float(obj.max_price)
    
    def get_average_rating(self, obj):
        return float(obj.average_rating)
    
    def get_review_count(self, obj):
        return obj.review_count
    
    def get_available_rooms(self, obj):
        return obj.available_rooms
    
    def get_amenities_list(self, obj):
        return obj.get_amenities_list()

class EnhancedHostelSerializer(serializers.ModelSerializer):
    landlord_info = UserSerializer(source='landlord', read_only=True)
    media_items = HostelMediaSerializer(many=True, read_only=True)
    rooms = EnhancedRoomSerializer(many=True, read_only=True)
    reviews_summary = serializers.SerializerMethodField()
    rating_distribution = serializers.SerializerMethodField()
    amenities_list = serializers.SerializerMethodField()
    main_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Hostel
        fields = ['id', 'name', 'description', 'location', 'latitude', 'longitude',
                 'contact_phone', 'contact_email', 'amenities', 'amenities_list',
                 'rules', 'main_image', 'main_image_url', 'landlord_info',
                 'min_price', 'max_price', 'average_rating', 'review_count',
                 'total_rooms', 'available_rooms', 'is_verified', 'is_active',
                 'featured', 'media_items', 'rooms', 'reviews_summary',
                 'rating_distribution', 'created_at', 'updated_at']
    
    def get_reviews_summary(self, obj):
        reviews = obj.reviews.filter(is_approved=True)
        return {
            'total': reviews.count(),
            'average': float(obj.average_rating),
            'would_recommend': reviews.filter(would_recommend=True).count(),
            'verified': reviews.filter(is_verified=True).count()
        }
    
    def get_rating_distribution(self, obj):
        from django.db.models import Count
        distribution = {str(i): 0 for i in range(1, 6)}
        rating_counts = obj.reviews.filter(is_approved=True).values('rating').annotate(count=Count('rating'))
        for rc in rating_counts:
            distribution[str(rc['rating'])] = rc['count']
        return distribution
    
    def get_amenities_list(self, obj):
        return obj.get_amenities_list()
    
    def get_main_image_url(self, obj):
        return obj.get_main_image_url

class HostelSerializer(EnhancedHostelSerializer):
    """Backward compatibility alias"""
    rooms_count = serializers.SerializerMethodField()
    available_rooms_count = serializers.SerializerMethodField()
    
    class Meta(EnhancedHostelSerializer.Meta):
        fields = EnhancedHostelSerializer.Meta.fields + ['rooms_count', 'available_rooms_count']
    
    def get_rooms_count(self, obj):
        return obj.total_rooms
    
    def get_available_rooms_count(self, obj):
        return obj.available_rooms

class HostelDetailSerializer(HostelSerializer):
    """Extended hostel serializer with detailed information"""
    pass

# Booking Serializers
class SimpleBookingSerializer(serializers.ModelSerializer):
    booking_id = serializers.UUIDField(format='hex_verbose')
    room_info = serializers.SerializerMethodField()
    hostel_info = serializers.SerializerMethodField()
    user_info = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    status_color = serializers.SerializerMethodField()
    payment_status_color = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = Booking
        fields = ['booking_id', 'room_info', 'hostel_info', 'user_info',
                 'check_in_date', 'check_out_date', 'duration_months',
                 'monthly_rate', 'security_deposit', 'total_amount',
                 'amount_paid', 'remaining_amount', 'status', 'status_display',
                 'status_color', 'payment_status', 'payment_status_display',
                 'payment_status_color', 'visitor_name', 'visitor_phone',
                 'visitor_email', 'special_requests', 'schedule_visit',
                 'visit_date', 'visit_confirmed', 'is_active', 'created_at']
    
    def get_room_info(self, obj):
        return {
            'id': obj.room.id,
            'room_number': obj.room.room_number,
            'room_type': obj.room.get_room_type_display(),
            'price_per_month': float(obj.room.price_per_month),
        }
    
    def get_hostel_info(self, obj):
        return {
            'id': obj.room.hostel.id,
            'name': obj.room.hostel.name,
            'location': obj.room.hostel.location,
            'contact_phone': obj.room.hostel.contact_phone,
        }
    
    def get_user_info(self, obj):
        return {
            'id': obj.user.id,
            'username': obj.user.username,
            'email': obj.user.email,
            'name': f"{obj.user.first_name} {obj.user.last_name}".strip() or obj.user.username,
        }
    
    def get_status_color(self, obj):
        return obj.get_status_color
    
    def get_payment_status_color(self, obj):
        return obj.get_payment_status_color
    
    def get_remaining_amount(self, obj):
        return float(obj.remaining_amount)
    
    def get_is_active(self, obj):
        return obj.is_active

class EnhancedBookingSerializer(serializers.ModelSerializer):
    booking_id = serializers.UUIDField(format='hex_verbose')
    user_info = UserSerializer(source='user', read_only=True)
    room_info = EnhancedRoomSerializer(source='room', read_only=True)
    hostel_info = SimpleHostelSerializer(source='room.hostel', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    status_color = serializers.SerializerMethodField()
    payment_status_color = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    unread_messages = serializers.SerializerMethodField()
    
    class Meta:
        model = Booking
        fields = ['booking_id', 'user_info', 'room_info', 'hostel_info',
                 'check_in_date', 'check_out_date', 'duration_months',
                 'monthly_rate', 'security_deposit', 'total_amount',
                 'amount_paid', 'remaining_amount', 'status', 'status_display',
                 'status_color', 'payment_status', 'payment_status_display',
                 'payment_status_color', 'visitor_name', 'visitor_phone',
                 'visitor_email', 'special_requests', 'schedule_visit',
                 'visit_date', 'visit_confirmed', 'admin_notes', 'is_active',
                 'unread_messages', 'created_at', 'updated_at']
    
    def get_status_color(self, obj):
        return obj.get_status_color
    
    def get_payment_status_color(self, obj):
        return obj.get_payment_status_color
    
    def get_remaining_amount(self, obj):
        return float(obj.remaining_amount)
    
    def get_is_active(self, obj):
        return obj.is_active
    
    def get_unread_messages(self, obj):
        # This would need to be calculated in the view
        return obj.messages.filter(is_read=False).exclude(sender=obj.user).count()

class BookingSerializer(EnhancedBookingSerializer):
    """Backward compatibility alias"""
    pass

class LandlordBookingSerializer(BookingSerializer):
    user_details = UserSerializer(source='user', read_only=True)

# Message Serializers
class EnhancedMessageSerializer(serializers.ModelSerializer):
    sender_info = UserSerializer(source='sender', read_only=True)
    recipient_info = UserSerializer(source='recipient', read_only=True)
    sender_is_landlord = serializers.SerializerMethodField()
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)
    attachment_url = serializers.SerializerMethodField()
    attachment_name = serializers.SerializerMethodField()
    attachment_size = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()
    
    class Meta:
        model = BookingMessage
        fields = ['id', 'sender_info', 'recipient_info', 'sender_is_landlord',
                 'message_type', 'message_type_display', 'subject', 'content',
                 'attachment', 'attachment_url', 'attachment_name',
                 'attachment_size', 'is_read', 'is_important', 'created_at',
                 'time_ago']
    
    def get_sender_is_landlord(self, obj):
        return obj.sender == obj.booking.room.hostel.landlord
    
    def get_attachment_url(self, obj):
        if obj.attachment and hasattr(obj.attachment, 'url'):
            return obj.attachment.url
        return None
    
    def get_attachment_name(self, obj):
        if obj.attachment:
            return obj.attachment.name.split('/')[-1]
        return None
    
    def get_attachment_size(self, obj):
        if obj.attachment and hasattr(obj.attachment, 'size'):
            return obj.attachment.size
        return 0
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        days = delta.days
        hours = delta.seconds // 3600
        minutes = (delta.seconds % 3600) // 60
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        elif minutes > 0:
            return f"{minutes}m ago"
        else:
            return "Just now"

class MessageSerializer(EnhancedMessageSerializer):
    """Backward compatibility alias"""
    pass

# Review Serializers
class ReviewSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_initials = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()
    pros_list = serializers.SerializerMethodField()
    cons_list = serializers.SerializerMethodField()
    
    class Meta:
        model = Review
        fields = ['id', 'user', 'user_name', 'user_initials', 'rating',
                 'cleanliness', 'location', 'value', 'amenities', 'average_rating',
                 'title', 'comment', 'pros', 'pros_list', 'cons', 'cons_list',
                 'would_recommend', 'is_verified', 'is_approved', 'is_featured',
                 'created_at', 'time_ago']
    
    def get_user_initials(self, obj):
        name = f"{obj.user.first_name} {obj.user.last_name}".strip()
        if name:
            return ''.join([part[0].upper() for part in name.split() if part])[:2]
        return obj.user.username[:2].upper()
    
    def get_average_rating(self, obj):
        return float(obj.average_rating)
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        days = delta.days
        hours = delta.seconds // 3600
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        else:
            return "Today"
    
    def get_pros_list(self, obj):
        if obj.pros:
            return [item.strip() for item in obj.pros.split(',') if item.strip()]
        return []
    
    def get_cons_list(self, obj):
        if obj.cons:
            return [item.strip() for item in obj.cons.split(',') if item.strip()]
        return []

class EnhancedReviewSerializer(ReviewSerializer):
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    booking_info = serializers.SerializerMethodField()
    
    class Meta(ReviewSerializer.Meta):
        fields = ReviewSerializer.Meta.fields + ['hostel_name', 'booking_info']
    
    def get_booking_info(self, obj):
        if obj.booking:
            return {
                'booking_id': str(obj.booking.booking_id),
                'check_in': obj.booking.check_in_date.isoformat() if obj.booking.check_in_date else None,
                'check_out': obj.booking.check_out_date.isoformat() if obj.booking.check_out_date else None,
            }
        return None

# Notification Serializers
class EnhancedNotificationSerializer(serializers.ModelSerializer):
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    icon = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()
    related_object = serializers.SerializerMethodField()
    
    class Meta:
        model = HostelNotification
        fields = ['id', 'notification_type', 'notification_type_display',
                 'title', 'content', 'data', 'icon', 'is_read', 'is_archived',
                 'related_object', 'created_at', 'time_ago']
    
    def get_icon(self, obj):
        return obj.get_icon()
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        days = delta.days
        hours = delta.seconds // 3600
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        else:
            return "Today"
    
    def get_related_object(self, obj):
        data = {}
        if obj.booking:
            data['booking'] = {
                'id': str(obj.booking.booking_id),
                'room': f"Room {obj.booking.room.room_number}",
                'hostel': obj.booking.room.hostel.name,
            }
        if obj.message:
            data['message'] = {
                'id': obj.message.id,
                'sender': obj.message.sender.username,
            }
        if obj.review:
            data['review'] = {
                'id': obj.review.id,
                'rating': obj.review.rating,
            }
        return data

class NotificationSerializer(EnhancedNotificationSerializer):
    """Backward compatibility alias"""
    pass

# ===============================
# MARKETPLACE SERIALIZERS
# ===============================

class MarketplaceUserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = MarketplaceUserProfile
        fields = ['user', 'user_type', 'is_verified', 'phone_number', 
                 'profile_image', 'bio', 'full_name', 'date_verified', 
                 'created_at', 'updated_at']
    
    def get_full_name(self, obj):
        return obj.full_name

class MarketplaceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketplaceCategory
        fields = ['id', 'name', 'description', 'icon_class', 'slug']

class MarketplaceProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = MarketplaceProductImage
        fields = ['id', 'image', 'image_url', 'is_main', 'created_at']
    
    def get_image_url(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return obj.image.url
        return None

class MarketplaceProductVideoSerializer(serializers.ModelSerializer):
    video_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    
    class Meta:
        model = MarketplaceProductVideo
        fields = ['id', 'video', 'video_url', 'thumbnail', 'thumbnail_url', 'created_at']
    
    def get_video_url(self, obj):
        if obj.video and hasattr(obj.video, 'url'):
            return obj.video.url
        return None
    
    def get_thumbnail_url(self, obj):
        if obj.thumbnail and hasattr(obj.thumbnail, 'url'):
            return obj.thumbnail.url
        return None

class SimpleMarketplaceProductSerializer(serializers.ModelSerializer):
    seller_info = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    
    class Meta:
        model = MarketplaceProduct
        fields = ['id', 'title', 'price', 'condition', 'location', 
                 'is_sold', 'seller_info', 'primary_image', 'created_at', 'views']
    
    def get_seller_info(self, obj):
        return {
            'id': obj.seller.id,
            'username': obj.seller.username,
            'name': f"{obj.seller.first_name} {obj.seller.last_name}".strip() or obj.seller.username,
        }
    
    def get_primary_image(self, obj):
        primary = obj.images.filter(is_main=True).first()
        if primary and primary.image:
            return primary.image.url
        return None

class MarketplaceProductSerializer(serializers.ModelSerializer):
    seller_info = MarketplaceUserProfileSerializer(source='get_seller_profile', read_only=True)
    images = MarketplaceProductImageSerializer(many=True, read_only=True)
    videos = MarketplaceProductVideoSerializer(many=True, read_only=True)
    category_info = MarketplaceCategorySerializer(source='category', read_only=True)
    
    class Meta:
        model = MarketplaceProduct
        fields = ['id', 'seller', 'seller_info', 'category', 'category_info',
                 'title', 'description', 'price', 'condition', 'location',
                 'is_sold', 'created_at', 'updated_at', 'views',
                 'size', 'weight', 'dimensions',
                 'images', 'videos']

class MarketplaceOrderSerializer(serializers.ModelSerializer):
    product_info = SimpleMarketplaceProductSerializer(source='product', read_only=True)
    buyer_info = UserSerializer(source='buyer', read_only=True)
    seller_info = UserSerializer(source='seller', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = MarketplaceOrder
        fields = ['id', 'product', 'product_info', 'buyer', 'buyer_info',
                 'seller', 'seller_info', 'quantity', 'total_price',
                 'status', 'status_display', 'shipping_address',
                 'phone_number', 'notes', 'created_at', 'updated_at']

class MarketplaceMessageSerializer(serializers.ModelSerializer):
    sender_info = UserSerializer(source='sender', read_only=True)
    receiver_info = UserSerializer(source='receiver', read_only=True)
    time_ago = serializers.SerializerMethodField()
    
    class Meta:
        model = MarketplaceMessage
        fields = ['id', 'sender', 'sender_info', 'receiver', 'receiver_info',
                 'order', 'message_type', 'content', 'is_read', 
                 'time_ago', 'created_at']
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        days = delta.days
        hours = delta.seconds // 3600
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        else:
            return "Today"

class MarketplaceReviewSerializer(serializers.ModelSerializer):
    reviewer_info = UserSerializer(source='reviewer', read_only=True)
    reviewed_user_info = UserSerializer(source='reviewed_user', read_only=True)
    
    class Meta:
        model = MarketplaceReview
        fields = ['id', 'order', 'reviewer', 'reviewer_info',
                 'reviewed_user', 'reviewed_user_info', 'rating',
                 'comment', 'created_at']

# ===============================
# CHAT & MESSAGING SERIALIZERS
# ===============================

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    is_online = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    
    class Meta:
        model = UserProfile
        fields = ['user', 'bio', 'avatar', 'avatar_url', 'online_status',
                 'last_seen', 'is_online', 'theme_preference',
                 'notification_enabled', 'passwordless', 'created_at']
    
    def get_is_online(self, obj):
        return obj.is_online()
    
    def get_avatar_url(self, obj):
        if obj.avatar and hasattr(obj.avatar, 'url'):
            return obj.avatar.url
        return f"https://ui-avatars.com/api/?name={obj.user.username}&background=random&color=fff"

class ChatRoomSerializer(serializers.ModelSerializer):
    creator_info = UserSerializer(source='creator', read_only=True)
    members_info = UserSerializer(many=True, source='members', read_only=True)
    member_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatRoom
        fields = ['room_id', 'name', 'room_type', 'description',
                 'creator', 'creator_info', 'members', 'members_info',
                 'member_count', 'is_public', 'last_message',
                 'created_at', 'updated_at']
    
    def get_member_count(self, obj):
        return obj.get_member_count()
    
    def get_last_message(self, obj):
        last_msg = obj.messages.order_by('-created_at').first()
        if last_msg:
            return {
                'content': last_msg.content[:100],
                'sender': last_msg.sender.username,
                'time_ago': self._get_time_ago(last_msg.created_at)
            }
        return None
    
    def _get_time_ago(self, created_at):
        from django.utils import timezone
        delta = timezone.now() - created_at
        days = delta.days
        hours = delta.seconds // 3600
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        else:
            return "Just now"

class MessageChatSerializer(serializers.ModelSerializer):
    sender_info = UserSerializer(source='sender', read_only=True)
    room_info = ChatRoomSerializer(source='room', read_only=True)
    file_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    file_size_display = serializers.SerializerMethodField()
    mentions_info = UserSerializer(many=True, source='mentions', read_only=True)
    reply_to_info = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = ['message_id', 'room', 'room_info', 'sender', 'sender_info',
                 'content', 'message_type', 'file', 'file_url', 'file_size',
                 'file_size_display', 'thumbnail', 'thumbnail_url',
                 'mentions', 'mentions_info', 'reply_to', 'reply_to_info',
                 'is_edited', 'is_deleted', 'time_ago', 'created_at', 'updated_at']
    
    def get_file_url(self, obj):
        if obj.file and hasattr(obj.file, 'url'):
            return obj.file.url
        return None
    
    def get_thumbnail_url(self, obj):
        if obj.thumbnail and hasattr(obj.thumbnail, 'url'):
            return obj.thumbnail.url
        return None
    
    def get_file_size_display(self, obj):
        return obj.get_file_size_display()
    
    def get_reply_to_info(self, obj):
        if obj.reply_to:
            return {
                'id': obj.reply_to.message_id,
                'sender': obj.reply_to.sender.username,
                'content': obj.reply_to.content[:100]
            }
        return None
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        days = delta.days
        hours = delta.seconds // 3600
        
        if days > 0:
            return f"{days}d ago"
        elif hours > 0:
            return f"{hours}h ago"
        else:
            return "Just now"

class ReactionSerializer(serializers.ModelSerializer):
    user_info = UserSerializer(source='user', read_only=True)
    reaction_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Reaction
        fields = ['id', 'message', 'user', 'user_info', 'reaction_type',
                 'reaction_display', 'created_at']
    
    def get_reaction_display(self, obj):
        return obj.REACTION_TYPES_DICT.get(obj.reaction_type, obj.reaction_type)

# ===============================
# RELIGION & POLITICS SERIALIZERS
# ===============================

class ReligionSerializer(serializers.ModelSerializer):
    followers_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Religion
        fields = ['id', 'title', 'description', 'denomination', 'icon',
                 'cover_image', 'primary_color', 'secondary_color',
                 'is_active', 'followers_count', 'created_at']
    
    def get_followers_count(self, obj):
        return obj.get_followers_count()

class ScriptureSerializer(serializers.ModelSerializer):
    religion_info = ReligionSerializer(source='religion', read_only=True)
    like_count = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()
    
    class Meta:
        model = Scripture
        fields = ['id', 'religion', 'religion_info', 'title', 'content',
                 'category', 'chapter', 'verse', 'tags', 'audio_url',
                 'like_count', 'excerpt', 'created_by', 'created_at']
    
    def get_like_count(self, obj):
        return obj.like_count()
    
    def get_excerpt(self, obj):
        return obj.get_excerpt()

class EventSerializer(serializers.ModelSerializer):
    religion_info = ReligionSerializer(source='religion', read_only=True)
    attendee_count = serializers.SerializerMethodField()
    formatted_date = serializers.SerializerMethodField()
    is_upcoming = serializers.SerializerMethodField()
    is_ongoing = serializers.SerializerMethodField()
    
    class Meta:
        model = Event
        fields = ['id', 'religion', 'religion_info', 'title', 'description',
                 'event_type', 'location', 'start_time', 'end_time', 'image',
                 'is_virtual', 'virtual_link', 'attendee_count',
                 'formatted_date', 'is_upcoming', 'is_ongoing',
                 'created_by', 'created_at']
    
    def get_attendee_count(self, obj):
        return obj.attendee_count()
    
    def get_formatted_date(self, obj):
        return obj.get_formatted_date()
    
    def get_is_upcoming(self, obj):
        return obj.is_upcoming()
    
    def get_is_ongoing(self, obj):
        return obj.is_ongoing()

class PoliticalPostSerializer(serializers.ModelSerializer):
    user_info = UserSerializer(source='user', read_only=True)
    media_url = serializers.SerializerMethodField()
    fundraising_percentage = serializers.SerializerMethodField()
    is_image = serializers.SerializerMethodField()
    is_video = serializers.SerializerMethodField()
    
    class Meta:
        model = PoliticalPost
        fields = ['id', 'user', 'user_info', 'title', 'description',
                 'content_type', 'location_type', 'party', 'file', 'file_url',
                 'is_fundraiser', 'fundraising_goal', 'funds_raised',
                 'fundraising_percentage', 'support_count', 'comment_count',
                 'is_approved', 'is_image', 'is_video', 'created_at', 'updated_at']
    
    def get_media_url(self, obj):
        return obj.get_media_url
    
    def get_fundraising_percentage(self, obj):
        return float(obj.fundraising_percentage)
    
    def get_is_image(self, obj):
        return obj.is_image
    
    def get_is_video(self, obj):
        return obj.is_video

# ===============================
# OTHER MODELS SERIALIZERS
# ===============================

class ConfessionSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Confession
        fields = ['id', 'content', 'image', 'image_url', 'emoji', 'created_at']
    
    def get_image_url(self, obj):
        return obj.get_image_url()

class TimetableEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = TimetableEntry
        fields = ['id', 'course_code', 'unit_code', 'unit_name', 'year',
                 'day', 'time', 'room']

class AdvertisementSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Advertisement
        fields = ['id', 'title', 'description', 'link', 'image', 'image_url',
                 'active', 'created_at']
    
    def get_image_url(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            return obj.image.url
        return None

class FoodSerializer(serializers.ModelSerializer):
    images = serializers.SerializerMethodField()
    options = serializers.SerializerMethodField()
    
    class Meta:
        model = Food
        fields = ['id', 'name', 'description', 'price', 'images', 'options', 'created_at']
    
    def get_images(self, obj):
        return [image.image.url for image in obj.images.all()] if obj.images.exists() else []
    
    def get_options(self, obj):
        return [option.option for option in obj.options.all()] if obj.options.exists() else []

# ===============================
# FORM SERIALIZERS (for API forms)
# ===============================

class HostelFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hostel
        fields = ['name', 'description', 'location', 'latitude', 'longitude',
                 'contact_phone', 'contact_email', 'amenities', 'rules',
                 'main_image']
    
    def validate_amenities(self, value):
        # Ensure amenities is not too long
        if len(value) > 1000:
            raise serializers.ValidationError("Amenities list is too long (max 1000 characters)")
        return value
    
    def validate_rules(self, value):
        # Ensure rules is not too long
        if len(value) > 2000:
            raise serializers.ValidationError("Rules are too long (max 2000 characters)")
        return value

class RoomFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['room_number', 'room_type', 'title', 'description',
                 'size_sqft', 'capacity', 'beds', 'has_bathroom',
                 'has_kitchen', 'has_ac', 'has_wifi', 'has_tv',
                 'has_balcony', 'price_per_month', 'security_deposit',
                 'utilities_included', 'is_available', 'available_from',
                 'floor', 'wing', 'directions']
    
    def validate_price_per_month(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative")
        return value
    
    def validate_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError("Capacity must be at least 1")
        return value

class BookingFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ['check_in_date', 'check_out_date', 'duration_months',
                 'visitor_name', 'visitor_phone', 'visitor_email', 
                 'special_requests', 'schedule_visit', 'visit_date']
    
    def validate(self, data):
        if data['check_in_date'] >= data['check_out_date']:
            raise serializers.ValidationError({
                'check_out_date': 'Check-out date must be after check-in date'
            })
        
        from django.utils import timezone
        if data['check_in_date'] < timezone.now().date():
            raise serializers.ValidationError({
                'check_in_date': 'Check-in date cannot be in the past'
            })
        
        return data

class ReviewFormSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['rating', 'cleanliness', 'location', 'value', 'amenities',
                 'title', 'comment', 'pros', 'cons', 'would_recommend']
    
    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value

# ===============================
# SEARCH & FILTER SERIALIZERS
# ===============================

class HostelSearchSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    min_price = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    max_price = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)
    room_type = serializers.CharField(required=False, allow_blank=True)
    amenities = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    order_by = serializers.ChoiceField(
        choices=['price_asc', 'price_desc', 'rating', 'newest', '-created_at'],
        required=False,
        default='-created_at'
    )
    page = serializers.IntegerField(required=False, default=1, min_value=1)
    per_page = serializers.IntegerField(required=False, default=12, min_value=1, max_value=100)

class BookingFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Booking.STATUS_CHOICES,
        required=False,
        allow_blank=True
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    page = serializers.IntegerField(required=False, default=1, min_value=1)
    per_page = serializers.IntegerField(required=False, default=10, min_value=1, max_value=50)

# ===============================
# STATISTICS & UTILITY SERIALIZERS
# ===============================

class HostelStatsSerializer(serializers.Serializer):
    total_hostels = serializers.IntegerField()
    total_rooms = serializers.IntegerField()
    available_rooms = serializers.IntegerField()
    total_bookings = serializers.IntegerField()
    pending_bookings = serializers.IntegerField()
    confirmed_bookings = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        fields = ['total_hostels', 'total_rooms', 'available_rooms',
                 'total_bookings', 'pending_bookings', 'confirmed_bookings',
                 'revenue']

class LandlordDashboardSerializer(serializers.Serializer):
    stats = HostelStatsSerializer()
    recent_bookings = EnhancedBookingSerializer(many=True)
    recent_messages = EnhancedMessageSerializer(many=True)
    hostels = SimpleHostelSerializer(many=True)
    
    class Meta:
        fields = ['stats', 'recent_bookings', 'recent_messages', 'hostels']

class PaginationSerializer(serializers.Serializer):
    page = serializers.IntegerField()
    per_page = serializers.IntegerField()
    total_items = serializers.IntegerField()
    total_pages = serializers.IntegerField()
    has_next = serializers.BooleanField()
    has_previous = serializers.BooleanField()

class SuccessResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField(default=True)
    message = serializers.CharField(required=False, allow_blank=True)
    data = serializers.DictField(required=False)

class ErrorResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField(default=False)
    error = serializers.CharField()
    message = serializers.CharField(required=False, allow_blank=True)
    errors = serializers.DictField(required=False)