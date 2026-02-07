from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import *

# ===============================
# Custom Admin Configurations
# ===============================

class YouTubeTokenAdmin(admin.ModelAdmin):
    list_display = ('id', '__str__')
    readonly_fields = ('token', 'refresh_token', 'token_uri', 'client_id', 'client_secret', 'scopes')

class ConfessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'truncated_content', 'emoji', 'created_at', 'has_image')
    list_filter = ('created_at', 'emoji')
    search_fields = ('content',)
    readonly_fields = ('created_at', 'image_preview')
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'
    
    def has_image(self, obj):
        return bool(obj.image)
    has_image.boolean = True
    has_image.short_description = 'Has Image'
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 200px;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image Preview'

class ReligionAdmin(admin.ModelAdmin):
    list_display = ('title', 'denomination', 'followers_count', 'is_active', 'created_at')
    list_filter = ('is_active', 'denomination', 'created_at')
    search_fields = ('title', 'description', 'denomination')
    readonly_fields = ('created_at', 'followers_count_display', 'icon_preview', 'cover_preview')
    
    def followers_count(self, obj):
        return obj.get_followers_count()
    followers_count.short_description = 'Followers'
    
    def followers_count_display(self, obj):
        return obj.get_followers_count()
    followers_count_display.short_description = 'Number of Followers'
    
    def icon_preview(self, obj):
        if obj.icon:
            return format_html('<img src="{}" width="50" height="50" />', obj.icon.url)
        return "No icon"
    icon_preview.short_description = 'Icon Preview'
    
    def cover_preview(self, obj):
        if obj.cover_image:
            return format_html('<img src="{}" width="200" style="max-height: 100px;" />', obj.cover_image.url)
        return "No cover image"
    cover_preview.short_description = 'Cover Preview'

class ScriptureAdmin(admin.ModelAdmin):
    list_display = ('title', 'religion', 'category', 'chapter', 'verse', 'like_count', 'created_at')
    list_filter = ('category', 'religion', 'created_at')
    search_fields = ('title', 'content', 'tags', 'chapter', 'verse')
    readonly_fields = ('created_at', 'like_count_display')
    
    def like_count(self, obj):
        return obj.like_count()
    like_count.short_description = 'Likes'
    
    def like_count_display(self, obj):
        return obj.like_count()
    like_count_display.short_description = 'Number of Likes'

class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'religion', 'event_type', 'location', 'start_time', 'end_time', 'attendee_count', 'event_status', 'image_preview')
    list_filter = ('event_type', 'religion', 'start_time', 'is_virtual')
    search_fields = ('title', 'description', 'location')
    readonly_fields = ('created_at', 'attendee_count_display', 'event_status_display', 'image_preview_field')
    
    def attendee_count(self, obj):
        return obj.attendee_count()
    attendee_count.short_description = 'Attendees'
    
    def event_status(self, obj):
        if obj.is_upcoming():
            return 'Upcoming'
        elif obj.is_ongoing():
            return 'Ongoing'
        else:
            return 'Past'
    event_status.short_description = 'Status'
    
    def attendee_count_display(self, obj):
        return obj.attendee_count()
    attendee_count_display.short_description = 'Number of Attendees'
    
    def event_status_display(self, obj):
        if obj.is_upcoming():
            return 'Upcoming'
        elif obj.is_ongoing():
            return 'Ongoing'
        else:
            return 'Past'
    event_status_display.short_description = 'Status'
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def image_preview_field(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.image.url)
        return "No image"
    image_preview_field.short_description = 'Image Preview'

class DailyMotivationAdmin(admin.ModelAdmin):
    list_display = ('title', 'religion', 'date', 'is_featured', 'created_at', 'image_preview')
    list_filter = ('religion', 'date', 'is_featured')
    search_fields = ('title', 'content', 'author')
    readonly_fields = ('created_at', 'image_preview_field')
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def image_preview_field(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.image.url)
        return "No image"
    image_preview_field.short_description = 'Image Preview'

class PostAdmin(admin.ModelAdmin):
    list_display = ('truncated_content', 'user', 'religion', 'like_count', 'comment_count', 'created_at', 'image_preview')
    list_filter = ('religion', 'created_at', 'comments_enabled')
    search_fields = ('content', 'user__username')
    readonly_fields = ('created_at', 'updated_at', 'like_count_display', 'comment_count_display', 'image_preview_field')
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'
    
    def like_count(self, obj):
        return obj.like_count()
    like_count.short_description = 'Likes'
    
    def comment_count(self, obj):
        return obj.comment_count()
    comment_count.short_description = 'Comments'
    
    def like_count_display(self, obj):
        return obj.like_count()
    like_count_display.short_description = 'Number of Likes'
    
    def comment_count_display(self, obj):
        return obj.comment_count()
    comment_count_display.short_description = 'Number of Comments'
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def image_preview_field(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.image.url)
        return "No image"
    image_preview_field.short_description = 'Image Preview'

class CommentAdmin(admin.ModelAdmin):
    list_display = ('truncated_content', 'user', 'post', 'like_count', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('content', 'user__username')
    readonly_fields = ('created_at', 'like_count_display')
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'
    
    def like_count(self, obj):
        return obj.like_count()
    like_count.short_description = 'Likes'
    
    def like_count_display(self, obj):
        return obj.like_count()
    like_count_display.short_description = 'Number of Likes'

class UserReligionPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'current_religion', 'followed_religions_count', 'notifications_enabled', 'updated_at')
    list_filter = ('notifications_enabled', 'daily_motivation_notification', 'event_reminders')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at', 'followed_religions_list')
    filter_horizontal = ('followed_religions',)
    
    def followed_religions_count(self, obj):
        return obj.followed_religions.count()
    followed_religions_count.short_description = 'Followed Religions'
    
    def followed_religions_list(self, obj):
        return ", ".join([religion.title for religion in obj.followed_religions.all()])
    followed_religions_list.short_description = 'List of Followed Religions'

class PoliticsAdmin(admin.ModelAdmin):
    list_display = ('title', 'party', 'created_at', 'file_preview')
    list_filter = ('party', 'created_at')
    search_fields = ('title', 'description', 'party')
    readonly_fields = ('created_at', 'file_link')
    
    def file_preview(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank">📄 View File</a>', obj.file.url)
        return "No file"
    file_preview.short_description = 'File'
    
    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank">Download File</a>', obj.file.url)
        return "No file"
    file_link.short_description = 'File Download'

class PoliticalPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'content_type', 'location_type', 'party', 'is_fundraiser', 'support_count', 'is_approved', 'created_at', 'media_preview')
    list_filter = ('content_type', 'location_type', 'party', 'is_fundraiser', 'is_approved', 'created_at')
    search_fields = ('title', 'description', 'user__username', 'party')
    readonly_fields = ('created_at', 'updated_at', 'fundraising_percentage_display', 'media_url_display', 'file_preview')
    
    def fundraising_percentage_display(self, obj):
        return f"{obj.fundraising_percentage:.1f}%"
    fundraising_percentage_display.short_description = 'Fundraising Progress'
    
    def media_url_display(self, obj):
        if obj.get_media_url:
            return format_html('<a href="{}" target="_blank">View Media</a>', obj.get_media_url)
        return 'No media'
    media_url_display.short_description = 'Media'
    
    def media_preview(self, obj):
        if obj.file and obj.is_image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.file.url)
        elif obj.file_url and 'youtube.com' in obj.file_url:
            return "🎬 YouTube"
        return "📄 File"
    media_preview.short_description = 'Media Type'
    
    def file_preview(self, obj):
        if obj.file and obj.is_image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.file.url)
        elif obj.file:
            return format_html('<a href="{}" target="_blank">📄 Download File</a>', obj.file.url)
        return "No file"
    file_preview.short_description = 'File Preview'

class PoliticalLeaderAdmin(admin.ModelAdmin):
    list_display = ('name', 'position', 'party', 'support_count', 'total_funds_raised', 'is_active', 'avatar_preview')
    list_filter = ('party', 'is_active', 'created_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'position', 'party')
    readonly_fields = ('created_at', 'updated_at', 'avatar_display')
    
    def avatar_display(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="100" height="100" style="border-radius: 50%; object-fit: cover;" />', obj.avatar.url)
        return 'No avatar'
    avatar_display.short_description = 'Avatar Preview'
    
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="30" height="30" style="border-radius: 50%; object-fit: cover;" />', obj.avatar.url)
        return "👤"
    avatar_preview.short_description = 'Avatar'

class PostSupportAdmin(admin.ModelAdmin):
    list_display = ('user', 'support_type', 'post_or_leader', 'created_at')
    list_filter = ('support_type', 'created_at')
    search_fields = ('user__username', 'message')
    
    def post_or_leader(self, obj):
        if obj.post:
            return f"Post: {obj.post.title}"
        elif obj.leader:
            return f"Leader: {obj.leader.name}"
        return 'None'
    post_or_leader.short_description = 'Supported Item'

class DonationAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'amount', 'anonymous', 'created_at')
    list_filter = ('anonymous', 'created_at')
    search_fields = ('user__username', 'post__title', 'message')
    readonly_fields = ('created_at',)

class PoliticalCommentAdmin(admin.ModelAdmin):
    list_display = ('truncated_content', 'user', 'post', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('content', 'user__username', 'post__title')
    readonly_fields = ('created_at', 'updated_at')
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'

class PoliticalStatAdmin(admin.ModelAdmin):
    list_display = ('total_posts', 'total_leaders', 'total_funds_raised', 'total_supports', 'total_donations', 'updated_at')
    readonly_fields = ('updated_at',)

class MusicAdmin(admin.ModelAdmin):
    list_display = ('title', 'audio_preview', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'audio_player')
    
    def audio_preview(self, obj):
        if obj.audio_file:
            return "🎵 Audio"
        return "No audio"
    audio_preview.short_description = 'Audio'
    
    def audio_player(self, obj):
        if obj.audio_file:
            return format_html('<audio controls><source src="{}" type="audio/mpeg"></audio>', obj.audio_file.url)
        return "No audio file"
    audio_player.short_description = 'Audio Player'

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'
    fields = ('bio', 'avatar', 'online_status', 'theme_preference', 'notification_enabled', 'passwordless', 'avatar_preview')
    readonly_fields = ('avatar_preview',)
    
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="50" height="50" style="border-radius: 50%; object-fit: cover;" />', obj.avatar.url)
        return "No avatar"
    avatar_preview.short_description = 'Preview'

class CustomUserAdmin(UserAdmin):
    inlines = (UserProfileInline, )
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'profile_link')
    list_select_related = ('profile',)
    
    def profile_link(self, obj):
        if hasattr(obj, 'profile'):
            return format_html('<a href="/admin/app_name/userprofile/{}/change/">View Profile</a>', obj.profile.id)
        return 'No Profile'
    profile_link.short_description = 'Profile'

class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'avatar_preview', 'theme_preference', 'notification_enabled', 'passwordless', 'is_online_status', 'last_seen')
    list_filter = ('theme_preference', 'notification_enabled', 'passwordless', 'online_status')
    search_fields = ('user__username', 'user__email', 'bio')
    readonly_fields = ('created_at', 'last_seen', 'online_status_display', 'avatar_display')
    
    def is_online_status(self, obj):
        return obj.is_online()
    is_online_status.boolean = True
    is_online_status.short_description = 'Online'
    
    def online_status_display(self, obj):
        return "Online" if obj.is_online() else "Offline"
    online_status_display.short_description = 'Current Status'
    
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="30" height="30" style="border-radius: 50%; object-fit: cover;" />', obj.avatar.url)
        return "👤"
    avatar_preview.short_description = 'Avatar'
    
    def avatar_display(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="100" height="100" style="border-radius: 50%; object-fit: cover;" />', obj.avatar.url)
        return "No avatar"
    avatar_display.short_description = 'Avatar Preview'

class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_type', 'creator', 'is_public', 'member_count', 'created_at')
    list_filter = ('room_type', 'is_public', 'created_at')
    search_fields = ('name', 'description', 'creator__username')
    readonly_fields = ('room_id', 'created_at', 'updated_at', 'member_count_display')
    filter_horizontal = ('members',)
    
    def member_count(self, obj):
        return obj.get_member_count()
    member_count.short_description = 'Members'
    
    def member_count_display(self, obj):
        return obj.get_member_count()
    member_count_display.short_description = 'Number of Members'

class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'room', 'truncated_content', 'message_type', 'is_edited', 'is_deleted', 'created_at', 'file_preview')
    list_filter = ('message_type', 'is_edited', 'is_deleted', 'created_at')
    search_fields = ('content', 'sender__username', 'room__name')
    readonly_fields = ('message_id', 'created_at', 'updated_at', 'file_size_display', 'thumbnail_preview', 'file_link')
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'
    
    def file_size_display(self, obj):
        return obj.get_file_size_display()
    file_size_display.short_description = 'File Size'
    
    def file_preview(self, obj):
        if obj.file:
            if obj.message_type == 'image':
                return "🖼️ Image"
            elif obj.message_type == 'video':
                return "🎬 Video"
            else:
                return "📄 File"
        return ""
    file_preview.short_description = 'File'
    
    def thumbnail_preview(self, obj):
        if obj.thumbnail:
            return format_html('<img src="{}" width="100" style="max-height: 100px;" />', obj.thumbnail.url)
        return "No thumbnail"
    thumbnail_preview.short_description = 'Thumbnail Preview'
    
    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank">Download File</a>', obj.file.url)
        return "No file"
    file_link.short_description = 'File Download'

class ReactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'reaction_type_emoji', 'created_at')
    list_filter = ('reaction_type', 'created_at')
    search_fields = ('user__username', 'message__content')
    readonly_fields = ('created_at',)
    
    def reaction_type_emoji(self, obj):
        emoji_map = {
            'like': '👍',
            'love': '❤️',
            'laugh': '😂',
            'wow': '😮',
            'sad': '😢',
            'angry': '😠',
        }
        return f"{emoji_map.get(obj.reaction_type, '')} {obj.get_reaction_type_display()}"
    reaction_type_emoji.short_description = 'Reaction'

class UserRelationshipAdmin(admin.ModelAdmin):
    list_display = ('from_user', 'to_user', 'relationship_type', 'created_at')
    list_filter = ('relationship_type', 'created_at')
    search_fields = ('from_user__username', 'to_user__username')
    readonly_fields = ('created_at',)

class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'user__username')
    readonly_fields = ('created_at',)

class ReportAdmin(admin.ModelAdmin):
    list_display = ('report_id_short', 'reporter', 'report_type', 'status', 'created_at')
    list_filter = ('report_type', 'status', 'created_at')
    search_fields = ('report_id', 'reporter__username', 'description')
    readonly_fields = ('report_id', 'created_at', 'updated_at', 'evidence_link', 'screenshot_preview')
    
    def report_id_short(self, obj):
        return str(obj.report_id)[:8] + "..."
    report_id_short.short_description = 'Report ID'
    
    def evidence_link(self, obj):
        if obj.evidence:
            return format_html('<a href="{}" target="_blank">Download Evidence</a>', obj.evidence.url)
        return "No evidence"
    evidence_link.short_description = 'Evidence Download'
    
    def screenshot_preview(self, obj):
        if obj.screenshots:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.screenshots.url)
        return "No screenshot"
    screenshot_preview.short_description = 'Screenshot Preview'

class SystemStatsAdmin(admin.ModelAdmin):
    list_display = ('total_messages', 'total_users', 'total_files', 'storage_display', 'bandwidth_display', 'recorded_at')
    readonly_fields = ('recorded_at', 'storage_display_field', 'bandwidth_display_field')
    
    def storage_display(self, obj):
        return obj.get_storage_display()
    storage_display.short_description = 'Storage Used'
    
    def storage_display_field(self, obj):
        return obj.get_storage_display()
    storage_display_field.short_description = 'Storage Used'
    
    def bandwidth_display(self, obj):
        if obj.bandwidth_used < 1024:
            return f"{obj.bandwidth_used} B"
        elif obj.bandwidth_used < 1024 * 1024:
            return f"{obj.bandwidth_used / 1024:.1f} KB"
        elif obj.bandwidth_used < 1024 * 1024 * 1024:
            return f"{obj.bandwidth_used / (1024 * 1024):.1f} MB"
        else:
            return f"{obj.bandwidth_used / (1024 * 1024 * 1024):.2f} GB"
    bandwidth_display.short_description = 'Bandwidth'
    
    def bandwidth_display_field(self, obj):
        return self.bandwidth_display(obj)
    bandwidth_display_field.short_description = 'Bandwidth Used'

class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ('unit_code', 'unit_name', 'course_code', 'day', 'time', 'room')
    list_filter = ('day', 'course_code', 'year')
    search_fields = ('unit_code', 'unit_name', 'course_code', 'room')
    ordering = ('day', 'time')

class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ('title', 'active', 'created_at', 'image_preview')
    list_filter = ('active', 'created_at')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'image_preview_field')
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def image_preview_field(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.image.url)
        return "No image"
    image_preview_field.short_description = 'Image Preview'

class NewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_video_status', 'created_at', 'media_preview')
    list_filter = ('created_at',)
    search_fields = ('title',)
    readonly_fields = ('created_at', 'media_type_display', 'media_link')
    
    def is_video_status(self, obj):
        return obj.is_video
    is_video_status.boolean = True
    is_video_status.short_description = 'Is Video'
    
    def media_type_display(self, obj):
        return "Video" if obj.is_video else "Other Media"
    media_type_display.short_description = 'Media Type'
    
    def media_preview(self, obj):
        if obj.media:
            if obj.is_video:
                return "🎬 Video"
            else:
                return "📄 File"
        return ""
    media_preview.short_description = 'Media'
    
    def media_link(self, obj):
        if obj.media:
            return format_html('<a href="{}" target="_blank">Download Media</a>', obj.media.url)
        return "No media"
    media_link.short_description = 'Media Download'

class ReelAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_at', 'video_preview')
    search_fields = ('title',)
    readonly_fields = ('created_at', 'video_link')
    
    def video_preview(self, obj):
        if obj.video:
            return "🎬 Video"
        return "No video"
    video_preview.short_description = 'Video'
    
    def video_link(self, obj):
        if obj.video:
            return format_html('<a href="{}" target="_blank">Download Video</a>', obj.video.url)
        return "No video"
    video_link.short_description = 'Video Download'

class MemoAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_pdf_status', 'created_at', 'file_preview')
    list_filter = ('created_at',)
    search_fields = ('title',)
    readonly_fields = ('created_at', 'file_type_display', 'file_link')
    
    def is_pdf_status(self, obj):
        return obj.is_pdf
    is_pdf_status.boolean = True
    is_pdf_status.short_description = 'Is PDF'
    
    def file_type_display(self, obj):
        return "PDF" if obj.is_pdf else "Other File"
    file_type_display.short_description = 'File Type'
    
    def file_preview(self, obj):
        if obj.file:
            return "📄 File"
        return "No file"
    file_preview.short_description = 'File'
    
    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank">Download File</a>', obj.file.url)
        return "No file"
    file_link.short_description = 'File Download'

class ClassScheduleAdmin(admin.ModelAdmin):
    list_display = ('course_code', 'course_name', 'venue', 'day', 'timeslot', 'status', 'week_option', 'created_at')
    list_filter = ('status', 'day', 'timeslot', 'week_option', 'created_at')
    search_fields = ('course_code', 'course_name', 'venue', 'previous_venue')
    readonly_fields = ('created_at',)

class VisitorLogAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'user_agent_short', 'visited_at')
    list_filter = ('visited_at',)
    search_fields = ('ip_address', 'user_agent')
    readonly_fields = ('visited_at', 'user_agent_full')
    
    def user_agent_short(self, obj):
        return obj.user_agent[:50] + '...' if len(obj.user_agent) > 50 else obj.user_agent
    user_agent_short.short_description = 'User Agent'
    
    def user_agent_full(self, obj):
        return obj.user_agent
    user_agent_full.short_description = 'Full User Agent'

class ExamEntriesAdmin(admin.ModelAdmin):
    list_display = ('course_code', 'unit_code', 'unit_name', 'day', 'time', 'room')
    list_filter = ('day', 'course_code', 'year')
    search_fields = ('course_code', 'unit_code', 'unit_name', 'room')
    ordering = ('day', 'time')

class FoodImageInline(admin.TabularInline):
    model = FoodImage
    extra = 1
    readonly_fields = ('image_preview',)
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'

class FoodOptionInline(admin.TabularInline):
    model = FoodOption
    extra = 1

class FoodAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'created_at', 'image_preview')
    search_fields = ('name', 'description')
    inlines = [FoodImageInline, FoodOptionInline]
    readonly_fields = ('created_at',)
    
    def image_preview(self, obj):
        first_image = obj.images.first()
        if first_image and first_image.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', first_image.image.url)
        return "No image"
    image_preview.short_description = 'Image'

class OfferAdmin(admin.ModelAdmin):
    list_display = ('title', 'discount', 'start_date', 'end_date', 'is_active', 'created_at', 'image_preview')
    list_filter = ('is_active', 'start_date', 'end_date')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'image_preview_field')
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def image_preview_field(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.image.url)
        return "No image"
    image_preview_field.short_description = 'Image Preview'

class PortfolioMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'submitted_at', 'truncated_message')
    search_fields = ('name', 'email', 'message')
    readonly_fields = ('submitted_at',)
    
    def truncated_message(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    truncated_message.short_description = 'Message'

# ===============================
# Hostel Models Admin
# ===============================

class HostelMediaInline(admin.TabularInline):
    model = HostelMedia
    extra = 1
    fields = ('media_type', 'file', 'youtube_url', 'title', 'is_featured', 'display_order', 'thumbnail_preview')
    readonly_fields = ('thumbnail_preview',)
    
    def thumbnail_preview(self, obj):
        if obj.get_thumbnail_url:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.get_thumbnail_url())
        return "No thumbnail"
    thumbnail_preview.short_description = 'Thumbnail'

class RoomInline(admin.TabularInline):
    model = Room
    extra = 1
    fields = ('room_number', 'room_type', 'price_per_month', 'is_available', 'capacity')
    show_change_link = True

class HostelAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'landlord', 'min_price', 'max_price', 'is_verified', 'is_active', 'featured', 'created_at', 'main_image_preview')
    list_filter = ('is_verified', 'is_active', 'featured', 'created_at')
    search_fields = ('name', 'location', 'description', 'contact_phone', 'contact_email')
    readonly_fields = ('created_at', 'updated_at', 'average_rating', 'review_count', 'total_rooms', 'available_rooms', 'main_image_display')
    inlines = [HostelMediaInline, RoomInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'landlord', 'main_image', 'main_image_display', 'description', 'location', 'latitude', 'longitude')
        }),
        ('Contact Information', {
            'fields': ('contact_phone', 'contact_email')
        }),
        ('Details', {
            'fields': ('amenities', 'rules', 'min_price', 'max_price')
        }),
        ('Status', {
            'fields': ('is_verified', 'is_active', 'featured')
        }),
        ('Statistics', {
            'fields': ('total_rooms', 'available_rooms', 'average_rating', 'review_count'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def main_image_preview(self, obj):
        if obj.main_image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.main_image.url)
        return "No image"
    main_image_preview.short_description = 'Image'
    
    def main_image_display(self, obj):
        if obj.main_image:
            return format_html('<img src="{}" width="200" style="max-height: 150px;" />', obj.main_image.url)
        return "No image"
    main_image_display.short_description = 'Image Preview'

class RoomMediaInline(admin.TabularInline):
    model = RoomMedia
    extra = 1
    fields = ('image', 'caption', 'is_primary', 'display_order', 'image_preview')
    readonly_fields = ('image_preview',)
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'

class RoomAdmin(admin.ModelAdmin):
    list_display = ('room_number', 'hostel', 'room_type', 'price_per_month', 'is_available', 'capacity', 'created_at', 'image_preview')
    list_filter = ('room_type', 'is_available', 'has_bathroom', 'has_kitchen', 'has_ac', 'has_wifi')
    search_fields = ('room_number', 'hostel__name', 'title', 'description')
    readonly_fields = ('created_at', 'updated_at', 'total_price', 'is_occupied_display')
    inlines = [RoomMediaInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('hostel', 'room_number', 'room_type', 'title', 'description')
        }),
        ('Room Details', {
            'fields': ('size_sqft', 'capacity', 'beds', 'floor', 'wing', 'directions')
        }),
        ('Amenities', {
            'fields': ('has_bathroom', 'has_kitchen', 'has_ac', 'has_wifi', 'has_tv', 'has_balcony')
        }),
        ('Pricing', {
            'fields': ('price_per_month', 'security_deposit', 'utilities_included', 'total_price')
        }),
        ('Availability', {
            'fields': ('is_available', 'available_from', 'is_occupied_display')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def is_occupied_display(self, obj):
        return obj.is_occupied
    is_occupied_display.boolean = True
    is_occupied_display.short_description = 'Currently Occupied'
    
    def image_preview(self, obj):
        primary_image = obj.media.filter(is_primary=True).first()
        if primary_image and primary_image.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', primary_image.image.url)
        return "No image"
    image_preview.short_description = 'Image'

class BookingMessageInline(admin.TabularInline):
    model = BookingMessage
    extra = 0
    readonly_fields = ('sender', 'recipient', 'message_type', 'content', 'attachment_link', 'created_at')
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False
    
    def attachment_link(self, obj):
        if obj.attachment:
            return format_html('<a href="{}" target="_blank">Download</a>', obj.attachment.url)
        return "No attachment"
    attachment_link.short_description = 'Attachment'

class BookingAdmin(admin.ModelAdmin):
    list_display = ('booking_id_short', 'user', 'room', 'check_in_date', 'check_out_date', 'status', 'payment_status', 'total_amount', 'created_at')
    list_filter = ('status', 'payment_status', 'check_in_date', 'check_out_date', 'created_at')
    search_fields = ('booking_id', 'user__username', 'room__room_number', 'visitor_name', 'visitor_email')
    readonly_fields = ('booking_id', 'created_at', 'updated_at', 'remaining_amount', 'status_color', 'payment_status_color')
    inlines = [BookingMessageInline]
    fieldsets = (
        ('Booking Information', {
            'fields': ('booking_id', 'user', 'room', 'status', 'status_color')
        }),
        ('Dates', {
            'fields': ('check_in_date', 'check_out_date', 'duration_months')
        }),
        ('Pricing', {
            'fields': ('monthly_rate', 'security_deposit', 'total_amount', 'amount_paid', 'remaining_amount', 'payment_status', 'payment_status_color')
        }),
        ('Visitor Information', {
            'fields': ('visitor_name', 'visitor_phone', 'visitor_email', 'special_requests')
        }),
        ('Visit Scheduling', {
            'fields': ('schedule_visit', 'visit_date', 'visit_confirmed')
        }),
        ('Admin', {
            'fields': ('admin_notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def booking_id_short(self, obj):
        return str(obj.booking_id)[:8] + "..."
    booking_id_short.short_description = 'Booking ID'
    
    def status_color(self, obj):
        return obj.get_status_color()
    status_color.short_description = 'Status Color'
    
    def payment_status_color(self, obj):
        return obj.get_payment_status_color()
    payment_status_color.short_description = 'Payment Status Color'

class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'hostel', 'rating', 'average_rating_display', 'is_verified', 'is_approved', 'created_at')
    list_filter = ('rating', 'is_verified', 'is_approved', 'would_recommend', 'created_at')
    search_fields = ('user__username', 'hostel__name', 'title', 'comment')
    readonly_fields = ('created_at', 'updated_at', 'average_rating_display')
    
    def average_rating_display(self, obj):
        return f"{obj.average_rating:.1f}"
    average_rating_display.short_description = 'Average Rating'

class HostelNotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'is_archived', 'created_at')
    list_filter = ('notification_type', 'is_read', 'is_archived', 'created_at')
    search_fields = ('user__username', 'title', 'content')
    readonly_fields = ('created_at', 'icon_display')
    
    def icon_display(self, obj):
        return obj.get_icon()
    icon_display.short_description = 'Icon'

# ===============================
# Marketplace Models Admin
# ===============================

class MarketplaceUserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'user_type', 'is_verified', 'full_name_display', 'phone_number', 'created_at', 'avatar_preview')
    list_filter = ('user_type', 'is_verified', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone_number', 'bio')
    readonly_fields = ('created_at', 'updated_at', 'full_name_display_field', 'profile_image_preview')
    
    def full_name_display(self, obj):
        return obj.full_name
    full_name_display.short_description = 'Full Name'
    
    def full_name_display_field(self, obj):
        return obj.full_name
    full_name_display_field.short_description = 'Full Name'
    
    def avatar_preview(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="30" height="30" style="border-radius: 50%; object-fit: cover;" />', obj.profile_image.url)
        return "👤"
    avatar_preview.short_description = 'Avatar'
    
    def profile_image_preview(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="100" height="100" style="border-radius: 50%; object-fit: cover;" />', obj.profile_image.url)
        return "No profile image"
    profile_image_preview.short_description = 'Profile Image Preview'

class MarketplaceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon_class')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}

class MarketplaceProductImageInline(admin.TabularInline):
    model = MarketplaceProductImage
    extra = 1
    readonly_fields = ('image_preview',)
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'

class MarketplaceProductVideoInline(admin.TabularInline):
    model = MarketplaceProductVideo
    extra = 0
    readonly_fields = ('video_preview',)
    
    def video_preview(self, obj):
        if obj.video:
            return format_html('<a href="{}" target="_blank">🎬 View Video</a>', obj.video.url)
        return "No video"
    video_preview.short_description = 'Video'

class MarketplaceProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'seller', 'category', 'price', 'condition', 'is_sold', 'views', 'created_at', 'image_preview')
    list_filter = ('category', 'condition', 'is_sold', 'created_at')
    search_fields = ('title', 'description', 'seller__username', 'location')
    readonly_fields = ('id', 'created_at', 'updated_at', 'views', 'seller_profile_link')
    inlines = [MarketplaceProductImageInline, MarketplaceProductVideoInline]
    
    def image_preview(self, obj):
        main_image = obj.images.filter(is_main=True).first()
        if main_image and main_image.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', main_image.image.url)
        first_image = obj.images.first()
        if first_image and first_image.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', first_image.image.url)
        return "No image"
    image_preview.short_description = 'Image'
    
    def seller_profile_link(self, obj):
        profile = obj.get_seller_profile()
        return format_html('<a href="/admin/app_name/marketplaceuserprofile/{}/change/">View Seller Profile</a>', profile.id)
    seller_profile_link.short_description = 'Seller Profile'

class MarketplaceOrderAdmin(admin.ModelAdmin):
    list_display = ('id_short', 'product', 'buyer', 'seller', 'quantity', 'total_price', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('id', 'product__title', 'buyer__username', 'seller__username')
    readonly_fields = ('id', 'created_at', 'updated_at')
    
    def id_short(self, obj):
        return str(obj.id)[:8] + "..."
    id_short.short_description = 'Order ID'

class MarketplaceMessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'message_type', 'is_read', 'truncated_content', 'created_at')
    list_filter = ('message_type', 'is_read', 'created_at')
    search_fields = ('sender__username', 'receiver__username', 'content')
    readonly_fields = ('created_at',)
    
    def truncated_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    truncated_content.short_description = 'Content'

class MarketplaceReviewAdmin(admin.ModelAdmin):
    list_display = ('reviewer', 'reviewed_user', 'rating_stars', 'order', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('reviewer__username', 'reviewed_user__username', 'comment')
    readonly_fields = ('created_at',)
    
    def rating_stars(self, obj):
        return '★' * obj.rating + '☆' * (5 - obj.rating)
    rating_stars.short_description = 'Rating'

# ===============================
# Route and Mapping Admin
# ===============================

class HostelRouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'hostel', 'route_type', 'distance_km', 'duration_minutes', 'created_at')
    list_filter = ('route_type', 'is_public', 'created_at')
    search_fields = ('name', 'hostel__name', 'description')
    readonly_fields = ('created_at', 'updated_at')

class LandmarkAdmin(admin.ModelAdmin):
    list_display = ('name', 'landmark_type', 'address_short', 'latitude', 'longitude', 'is_verified', 'created_at')
    list_filter = ('landmark_type', 'is_verified', 'created_at')
    search_fields = ('name', 'address', 'description')
    
    def address_short(self, obj):
        return obj.address[:50] + '...' if len(obj.address) > 50 else obj.address
    address_short.short_description = 'Address'

class RouteLandmarkAdmin(admin.ModelAdmin):
    list_display = ('name', 'route', 'landmark_type', 'order', 'latitude', 'longitude')
    list_filter = ('landmark_type',)
    search_fields = ('name', 'route__name', 'description')

class UserSavedLocationAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'location_type', 'address_short', 'is_default_start', 'created_at')
    list_filter = ('location_type', 'is_default_start', 'created_at')
    search_fields = ('user__username', 'name', 'address')
    
    def address_short(self, obj):
        return obj.address[:50] + '...' if len(obj.address) > 50 else obj.address
    address_short.short_description = 'Address'

class SavedRouteAdmin(admin.ModelAdmin):
    list_display = ('user', 'route', 'custom_name', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'route__name', 'custom_name')

class RouteRequestAdmin(admin.ModelAdmin):
    list_display = ('start_coords', 'end_coords', 'route_type', 'distance_meters', 'duration_seconds', 'hits', 'last_used')
    list_filter = ('route_type',)
    readonly_fields = ('calculated_at', 'last_used', 'hits')
    
    def start_coords(self, obj):
        return f"{obj.start_latitude}, {obj.start_longitude}"
    start_coords.short_description = 'Start'
    
    def end_coords(self, obj):
        return f"{obj.end_latitude}, {obj.end_longitude}"
    end_coords.short_description = 'End'

class MapSettingsAdmin(admin.ModelAdmin):
    list_display = ('map_provider', 'routing_service', 'default_zoom', 'updated_at')
    readonly_fields = ('updated_at',)
    
    def has_add_permission(self, request):
        return not MapSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        return False

# ===============================
# Register All Models
# ===============================

# Unregister default User admin if using custom
admin.site.unregister(User)

# Register models
admin.site.register(User, CustomUserAdmin)
admin.site.register(YouTubeToken, YouTubeTokenAdmin)
admin.site.register(Confession, ConfessionAdmin)
admin.site.register(Religion, ReligionAdmin)
admin.site.register(Scripture, ScriptureAdmin)
admin.site.register(Event, EventAdmin)
admin.site.register(DailyMotivation, DailyMotivationAdmin)
admin.site.register(Post, PostAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(UserReligionPreference, UserReligionPreferenceAdmin)
admin.site.register(Politics, PoliticsAdmin)
admin.site.register(PoliticalPost, PoliticalPostAdmin)
admin.site.register(PoliticalLeader, PoliticalLeaderAdmin)
admin.site.register(PostSupport, PostSupportAdmin)
admin.site.register(Donation, DonationAdmin)
admin.site.register(PoliticalComment, PoliticalCommentAdmin)
admin.site.register(PoliticalStat, PoliticalStatAdmin)
admin.site.register(Music, MusicAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(ChatRoom, ChatRoomAdmin)
admin.site.register(Message, MessageAdmin)
admin.site.register(Reaction, ReactionAdmin)
admin.site.register(UserRelationship, UserRelationshipAdmin)
admin.site.register(Notification, NotificationAdmin)
admin.site.register(Report, ReportAdmin)
admin.site.register(SystemStats, SystemStatsAdmin)
admin.site.register(TimetableEntry, TimetableEntryAdmin)
admin.site.register(Advertisement, AdvertisementAdmin)
admin.site.register(News, NewsAdmin)
admin.site.register(Reel, ReelAdmin)
admin.site.register(Memo, MemoAdmin)
admin.site.register(ClassSchedule, ClassScheduleAdmin)
admin.site.register(VisitorLog, VisitorLogAdmin)
admin.site.register(ExamEntries, ExamEntriesAdmin)
admin.site.register(Food, FoodAdmin)
admin.site.register(Offer, OfferAdmin)
admin.site.register(PortfolioMessage, PortfolioMessageAdmin)

# Hostel models
admin.site.register(Hostel, HostelAdmin)
admin.site.register(HostelMedia)
admin.site.register(Room, RoomAdmin)
admin.site.register(RoomMedia)
admin.site.register(Booking, BookingAdmin)
admin.site.register(BookingMessage)
admin.site.register(Review, ReviewAdmin)
admin.site.register(HostelNotification, HostelNotificationAdmin)

# Route and mapping models
admin.site.register(HostelRoute, HostelRouteAdmin)
admin.site.register(Landmark, LandmarkAdmin)
admin.site.register(RouteLandmark, RouteLandmarkAdmin)
admin.site.register(UserSavedLocation, UserSavedLocationAdmin)
admin.site.register(SavedRoute, SavedRouteAdmin)
admin.site.register(RouteRequest, RouteRequestAdmin)
admin.site.register(MapSettings, MapSettingsAdmin)

# Marketplace models
admin.site.register(MarketplaceUserProfile, MarketplaceUserProfileAdmin)
admin.site.register(MarketplaceCategory, MarketplaceCategoryAdmin)
admin.site.register(MarketplaceProduct, MarketplaceProductAdmin)
admin.site.register(MarketplaceProductImage)
admin.site.register(MarketplaceProductVideo)
admin.site.register(MarketplaceOrder, MarketplaceOrderAdmin)
admin.site.register(MarketplaceMessage, MarketplaceMessageAdmin)
admin.site.register(MarketplaceReview, MarketplaceReviewAdmin)