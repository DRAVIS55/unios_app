from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.models import User
from django.db import models
from django.utils.timezone import now
from django.shortcuts import get_object_or_404
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator
import os
import uuid
from datetime import timedelta, datetime
from django.contrib.auth.models import AbstractUser


class YouTubeToken(models.Model):
    token = models.TextField()
    refresh_token = models.TextField(blank=True, null=True)
    token_uri = models.TextField()
    client_id = models.TextField()
    client_secret = models.TextField()
    scopes = models.TextField()

    def __str__(self):
        return "YouTube Channel Token"


# ------------------------
# Extra Displayer Models
# ------------------------
def confession_image_path(instance, filename):
    return os.path.join('confessions', filename)


class Confession(models.Model):
    content = models.TextField()
    image = models.ImageField(
        upload_to=confession_image_path,
        null=True,
        blank=True,
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'gif'])]
    )
    emoji = models.CharField(max_length=10, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.content[:20]}..."
    
    def get_image_url(self):
        if self.image and hasattr(self.image, 'url'):
            return self.image.url
        return None


class Religion(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    denomination = models.CharField(max_length=100, blank=True)
    icon = models.ImageField(upload_to='religion_icons/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='religion_covers/', blank=True, null=True)
    primary_color = models.CharField(max_length=7, default='#4CAF50')
    secondary_color = models.CharField(max_length=7, default='#2196F3')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    def get_followers_count(self):
        return self.followers.count()
    
    def get_followers(self):
        return UserReligionPreference.objects.filter(followed_religions=self).count()


class Scripture(models.Model):
    CATEGORIES = [
        ('daily', 'Daily Verse'),
        ('wisdom', 'Wisdom & Proverbs'),
        ('story', 'Sacred Stories'),
        ('prayer', 'Prayers'),
        ('teaching', 'Teachings'),
    ]
    
    religion = models.ForeignKey(Religion, on_delete=models.CASCADE, related_name='scriptures')
    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORIES)
    chapter = models.CharField(max_length=100, blank=True)
    verse = models.CharField(max_length=50, blank=True)
    tags = models.CharField(max_length=200, blank=True)
    audio_url = models.URLField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    likes = models.ManyToManyField(User, related_name='liked_scriptures', blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.religion.title}"
    
    def like_count(self):
        return self.likes.count()
    
    def is_liked_by(self, user):
        return self.likes.filter(id=user.id).exists() if user else False
    
    def get_excerpt(self, length=200):
        if len(self.content) <= length:
            return self.content
        return self.content[:length] + '...'


class Event(models.Model):
    EVENT_TYPES = [
        ('worship', 'Worship Service'),
        ('prayer', 'Prayer Meeting'),
        ('study', 'Bible/Study Group'),
        ('fellowship', 'Fellowship'),
        ('outreach', 'Outreach/Mission'),
        ('special', 'Special Event'),
    ]
    
    religion = models.ForeignKey(Religion, on_delete=models.CASCADE, related_name='events')
    title = models.CharField(max_length=200)
    description = models.TextField()
    event_type = models.CharField(max_length=100, choices=EVENT_TYPES)
    location = models.CharField(max_length=200)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    image = models.ImageField(upload_to='event_images/', blank=True, null=True)
    is_virtual = models.BooleanField(default=False)
    virtual_link = models.URLField(blank=True)
    attendees = models.ManyToManyField(User, related_name='attending_events', blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.title} - {self.religion.title}"
    
    def is_upcoming(self):
        return self.start_time > timezone.now()
    
    def is_ongoing(self):
        now = timezone.now()
        return self.start_time <= now <= self.end_time
    
    def attendee_count(self):
        return self.attendees.count()
    
    def is_attending(self, user):
        return self.attendees.filter(id=user.id).exists() if user else False
    
    def get_formatted_date(self):
        return self.start_time.strftime('%b %d, %Y')


class DailyMotivation(models.Model):
    religion = models.ForeignKey(Religion, on_delete=models.CASCADE, related_name='daily_motivations')
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to='motivation_images/', blank=True, null=True)
    date = models.DateField(default=timezone.now)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['religion', 'date']
    
    def __str__(self):
        return f"{self.date} - {self.title}"
    
    def get_excerpt(self, length=100):
        if len(self.content) <= length:
            return self.content
        return self.content[:length] + '...'
    
    @staticmethod
    def api_get_daily_history(request, religion_id):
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


class Post(models.Model):
    religion = models.ForeignKey(Religion, on_delete=models.CASCADE, related_name='posts')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    image = models.ImageField(upload_to='post_images/', blank=True, null=True)
    emoji = models.CharField(max_length=10, blank=True)
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)
    comments_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at}"
    
    def like_count(self):
        return self.likes.count()
    
    def comment_count(self):
        return self.comments.count()


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    emoji = models.CharField(max_length=10, blank=True)
    likes = models.ManyToManyField(User, related_name='liked_comments', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at}"
    
    def like_count(self):
        return self.likes.count()


class UserReligionPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='religion_preference')
    current_religion = models.ForeignKey(Religion, on_delete=models.SET_NULL, null=True, blank=True)
    followed_religions = models.ManyToManyField(Religion, related_name='followers', blank=True)
    notifications_enabled = models.BooleanField(default=True)
    daily_motivation_notification = models.BooleanField(default=True)
    event_reminders = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Religion Preferences"
    
    def switch_religion(self, religion):
        self.current_religion = religion
        self.save()
    
    def follow_religion(self, religion):
        self.followed_religions.add(religion)
        self.save()
    
    def unfollow_religion(self, religion):
        self.followed_religions.remove(religion)
        self.save()


class Politics(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    party = models.CharField(max_length=100, blank=True)
    file = models.FileField(upload_to='politics_files/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class PoliticalPost(models.Model):
    CONTENT_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('video', 'Video'),
        ('news', 'News'),
    ]
    
    LOCATION_TYPES = [
        ('campus', 'Campus'),
        ('outside', 'Outside News'),
        ('all', 'All'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='political_posts')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPES, default='text')
    location_type = models.CharField(max_length=20, choices=LOCATION_TYPES, default='all')
    party = models.CharField(max_length=100, blank=True, null=True)
    file = models.FileField(upload_to='political_posts/', blank=True, null=True)
    file_url = models.URLField(blank=True, null=True)
    
    is_fundraiser = models.BooleanField(default=False)
    fundraising_goal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    funds_raised = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    support_count = models.IntegerField(default=0)
    comment_count = models.IntegerField(default=0)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Political Post'
        verbose_name_plural = 'Political Posts'
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    @property
    def is_image(self):
        return self.content_type == 'image' or (self.file and any(self.file.name.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']))
    
    @property
    def is_video(self):
        return self.content_type == 'video' or (self.file and any(self.file.name.lower().endswith(ext) for ext in ['.mp4', '.avi', '.mov', '.wmv', '.webm']))
    
    @property
    def fundraising_percentage(self):
        if self.fundraising_goal > 0:
            return (self.funds_raised / self.fundraising_goal) * 100
        return 0
    
    @property
    def get_media_url(self):
        if self.file_url:
            return self.file_url
        if self.file:
            return self.file.url
        return None
    
    def increment_support(self):
        self.support_count += 1
        self.save()
    
    def increment_comment(self):
        self.comment_count += 1
        self.save()


class PoliticalLeader(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='political_leader')
    position = models.CharField(max_length=200)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='political_leaders/', blank=True, null=True)
    party = models.CharField(max_length=100)
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    
    support_count = models.IntegerField(default=0)
    total_funds_raised = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)
    
    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    instagram_url = models.URLField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-support_count']
        verbose_name = 'Political Leader'
        verbose_name_plural = 'Political Leaders'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.position}"
    
    @property
    def name(self):
        return self.user.get_full_name() or self.user.username
    
    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return f"https://ui-avatars.com/api/?name={self.user.username}&background=1e88e5&color=fff"


class PostSupport(models.Model):
    SUPPORT_TYPES = [
        ('post', 'Post'),
        ('leader', 'Leader'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='political_supports')
    support_type = models.CharField(max_length=20, choices=SUPPORT_TYPES)
    post = models.ForeignKey(PoliticalPost, on_delete=models.CASCADE, null=True, blank=True, related_name='supports')
    leader = models.ForeignKey(PoliticalLeader, on_delete=models.CASCADE, null=True, blank=True, related_name='supports')
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'post', 'leader']
        verbose_name = 'Post Support'
        verbose_name_plural = 'Post Supports'
    
    def __str__(self):
        if self.post:
            return f"{self.user.username} supports post: {self.post.title}"
        return f"{self.user.username} supports leader: {self.leader.name}"


class Donation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='political_donations')
    post = models.ForeignKey(PoliticalPost, on_delete=models.CASCADE, related_name='donations')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField(blank=True)
    anonymous = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Donation'
        verbose_name_plural = 'Donations'
    
    def __str__(self):
        donor = "Anonymous" if self.anonymous else self.user.username
        return f"{donor} donated ${self.amount} to {self.post.title}"


class PoliticalComment(models.Model):
    post = models.ForeignKey(PoliticalPost, on_delete=models.CASCADE, related_name='political_comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='political_comments')
    content = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Political Comment'
        verbose_name_plural = 'Political Comments'
    
    def __str__(self):
        return f"{self.user.username} on {self.post.title}"


class PoliticalStat(models.Model):
    total_posts = models.IntegerField(default=0)
    total_leaders = models.IntegerField(default=0)
    total_funds_raised = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_supports = models.IntegerField(default=0)
    total_donations = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Political Stat'
        verbose_name_plural = 'Political Stats'
    
    def __str__(self):
        return f"Stats as of {self.updated_at}"
    
    @classmethod
    def get_current_stats(cls):
        stats, created = cls.objects.get_or_create(pk=1)
        if created:
            stats.total_posts = PoliticalPost.objects.filter(is_approved=True).count()
            stats.total_leaders = PoliticalLeader.objects.filter(is_active=True).count()
            stats.total_funds_raised = PoliticalPost.objects.aggregate(
                total=models.Sum('funds_raised')
            )['total'] or 0.00
            stats.total_supports = PostSupport.objects.count()
            stats.total_donations = Donation.objects.count()
            stats.save()
        return stats


class Music(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    audio_file = models.FileField(upload_to='music_files/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class CustomUser(AbstractUser):
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    bio = models.TextField(blank=True)
    
    class Meta:
        swappable = 'AUTH_USER_MODEL'


class UserProfile(models.Model):
    THEME_CHOICES = [
        ('dark', 'Dark'), 
        ('light', 'Light'), 
        ('auto', 'Auto')
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    online_status = models.BooleanField(default=False)
    last_seen = models.DateTimeField(default=timezone.now)
    theme_preference = models.CharField(max_length=20, choices=THEME_CHOICES, default='dark')
    notification_enabled = models.BooleanField(default=True)
    passwordless = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"
    
    def is_online(self):
        if self.online_status:
            return True
        return (timezone.now() - self.last_seen).seconds < 300


class ChatRoom(models.Model):
    ROOM_TYPES = [
        ('global', 'Global Chat'),
        ('group', 'Group Chat'),
        ('private', 'Private Chat'),
        ('channel', 'Channel'),
    ]
    
    room_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=100)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, default='private')
    description = models.TextField(blank=True)
    creator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_rooms')
    members = models.ManyToManyField(User, related_name='chat_rooms', blank=True)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.name} ({self.room_type})"
    
    def get_member_count(self):
        return self.members.count()
    
    def get_other_member(self, user):
        if self.room_type == 'private':
            return self.members.exclude(id=user.id).first()
        return None


class Message(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('file', 'File'),
        ('link', 'Link'),
        ('audio', 'Audio'),
        ('video', 'Video'),
        ('system', 'System'),
    ]
    
    message_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='text')
    file = models.FileField(upload_to='chat_files/%Y/%m/%d/', blank=True, null=True)
    file_size = models.IntegerField(default=0)
    thumbnail = models.ImageField(upload_to='chat_thumbnails/%Y/%m/%d/', blank=True, null=True)
    mentions = models.ManyToManyField(User, related_name='mentioned_in', blank=True)
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies')
    is_edited = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)
    read_by = models.ManyToManyField(User, related_name='read_messages', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.sender.username}: {self.content[:50]}"
    
    def get_file_size_display(self):
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.1f} MB"


class Reaction(models.Model):
    REACTION_TYPES = [
        ('like', '👍'),
        ('love', '❤️'),
        ('laugh', '😂'),
        ('wow', '😮'),
        ('sad', '😢'),
        ('angry', '😠'),
    ]
    
    REACTION_TYPES_DICT = dict(REACTION_TYPES)
    
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reaction_type = models.CharField(max_length=20, choices=REACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['message', 'user']
    
    def __str__(self):
        return f"{self.user.username} {self.get_reaction_type_display()}"


class UserRelationship(models.Model):
    RELATIONSHIP_TYPES = [
        ('friend', 'Friend'),
        ('blocked', 'Blocked'),
        ('pending', 'Pending'),
    ]
    
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_relationships')
    to_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_relationships')
    relationship_type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['from_user', 'to_user']
    
    def __str__(self):
        return f"{self.from_user.username} -> {self.to_user.username} ({self.relationship_type})"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('message', 'New Message'),
        ('mention', 'Mention'),
        ('reaction', 'Reaction'),
        ('friend_request', 'Friend Request'),
        ('friend_accept', 'Friend Accepted'),
        ('report_update', 'Report Update'),
        ('system', 'System'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='related_notifications')
    related_message = models.ForeignKey(Message, on_delete=models.SET_NULL, null=True, blank=True)
    related_room = models.ForeignKey(ChatRoom, on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.title}"


class Report(models.Model):
    REPORT_TYPES = [
        ('spam', 'Spam'),
        ('harassment', 'Harassment'),
        ('inappropriate', 'Inappropriate Content'),
        ('fake', 'Fake Account'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('investigating', 'Under Investigation'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    report_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submitted_reports')
    reported_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_against')
    reported_message = models.ForeignKey(Message, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES, default='other')
    description = models.TextField(default="No description provided")
    evidence = models.FileField(upload_to='report_evidence/%Y/%m/%d/', blank=True, null=True)
    screenshots = models.ImageField(upload_to='report_screenshots/%Y/%m/%d/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_reports')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Report #{self.report_id} - {self.get_report_type_display()}"


class SystemStats(models.Model):
    total_messages = models.IntegerField(default=0)
    total_users = models.IntegerField(default=0)
    total_files = models.IntegerField(default=0)
    total_storage_used = models.BigIntegerField(default=0)
    bandwidth_used = models.BigIntegerField(default=0)
    peak_concurrent_users = models.IntegerField(default=0)
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-recorded_at']
    
    def __str__(self):
        return f"Stats at {self.recorded_at}"
    
    def get_storage_display(self):
        if self.total_storage_used < 1024:
            return f"{self.total_storage_used} B"
        elif self.total_storage_used < 1024 * 1024:
            return f"{self.total_storage_used / 1024:.1f} KB"
        elif self.total_storage_used < 1024 * 1024 * 1024:
            return f"{self.total_storage_used / (1024 * 1024):.1f} MB"
        else:
            return f"{self.total_storage_used / (1024 * 1024 * 1024):.2f} GB"


# ------------------------
# Timetable
# ------------------------
class TimetableEntry(models.Model):
    course_code = models.CharField(max_length=20)
    unit_code = models.CharField(max_length=50)
    unit_name = models.CharField(max_length=100, blank=True)
    year = models.IntegerField(null=True, blank=True)
    day = models.CharField(max_length=15)
    time = models.CharField(max_length=50)
    room = models.CharField(max_length=50)

    class Meta:
        indexes = [
            models.Index(fields=["day", "time"]),
            models.Index(fields=["course_code"]),
            models.Index(fields=["room"]),
        ]

    def __str__(self):
        return f"{self.unit_code} - {self.day} {self.time} in {self.room}"


# ------------------------
# Advertisements
# ------------------------
class Advertisement(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    link = models.URLField(blank=True, null=True)
    image = models.ImageField(upload_to='ads/', blank=True, null=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title


# ------------------------
# News
# ------------------------
class News(models.Model):
    title = models.CharField(max_length=255)
    media = models.FileField(upload_to="news/", blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title

    @property
    def is_video(self):
        return self.media and self.media.url.lower().endswith(".mp4")


# ------------------------
# Reels
# ------------------------
class Reel(models.Model):
    title = models.CharField(max_length=255)
    video = models.FileField(upload_to="reels/")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title


# ------------------------
# Memos
# ------------------------
class Memo(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="memos/")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title

    @property
    def is_pdf(self):
        return self.file and self.file.url.lower().endswith(".pdf")


class ClassSchedule(models.Model):
    STATUS_CHOICES = [
        ("BOUNCED", "Bounced Class"),
        ("FIXED", "Fixed Class"),
        ("CHANGED", "Changed Venue"),
    ]

    TIMESLOT_CHOICES = [
        ("7-10", "7.00 AM → 10.00 AM"),
        ("10-1", "10.00 AM → 1.00 PM"),
        ("1-4", "1.00 PM → 4.00 PM"),
        ("4-7", "4.00 PM → 7.00 PM"),
    ]

    WEEK_CHOICES = [
        ("this_week", "This Week"),
        ("next_week", "Next Week"),
    ]

    course_code = models.CharField(max_length=20)
    course_name = models.CharField(max_length=100, blank=True)
    venue = models.CharField(max_length=100)
    previous_venue = models.CharField(max_length=100, blank=True, null=True)

    day = models.CharField(max_length=20)
    timeslot = models.CharField(max_length=10, choices=TIMESLOT_CHOICES)
    week_option = models.CharField(max_length=20, choices=WEEK_CHOICES, default="this_week")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("venue", "day", "timeslot", "week_option")

    def __str__(self):
        return f"{self.course_code} - {self.day} ({self.week_option}) @ {self.venue} [{self.status}]"

    @classmethod
    def cleanup_expired(cls):
        now = timezone.localtime()
        slot_end_times = {
            "7-10": 10,
            "10-1": 13,
            "1-4": 16,
            "4-7": 19,
        }
        days_map = {
            "monday": 0, "tuesday": 1, "wednesday": 2,
            "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
        }
        expired_ids = []

        for sched in cls.objects.all():
            weekday_idx = days_map.get(sched.day.lower())
            end_hour = slot_end_times.get(sched.timeslot)

            if weekday_idx is None or end_hour is None:
                continue

            start_of_week = now - timedelta(days=now.weekday())
            start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
            class_date = start_of_week + timedelta(days=weekday_idx)

            if sched.week_option == "next_week":
                class_date += timedelta(days=7)

            class_end = class_date.replace(hour=end_hour, minute=0, second=0)

            if now >= class_end:
                expired_ids.append(sched.id)

        if expired_ids:
            cls.objects.filter(id__in=expired_ids).delete()


class VisitorLog(models.Model):
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    visited_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ip_address} at {self.visited_at}"


class ExamEntries(models.Model):
    course_code = models.CharField(max_length=50)
    unit_code = models.CharField(max_length=100)
    unit_name = models.CharField(max_length=255, blank=True, null=True)
    year = models.IntegerField(blank=True, null=True)
    day = models.CharField(max_length=20)
    time = models.CharField(max_length=50)
    room = models.CharField(max_length=100)

    class Meta:
        indexes = [
            models.Index(fields=["course_code", "day", "time", "room"]),
        ]

    def __str__(self):
        return f"{self.course_code} - {self.day} {self.time} ({self.room})"


class Food(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def first_image(self):
        return self.images.first().image.url if self.images.exists() else None


class FoodImage(models.Model):
    food = models.ForeignKey(Food, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="foods/")


class FoodOption(models.Model):
    food = models.ForeignKey(Food, related_name="options", on_delete=models.CASCADE)
    option = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.food.name} - {self.option}"


class Offer(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    discount = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to="offers/", null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title


class PortfolioMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.email}"

# models.py - Final consolidated hostel management models
from django.db import models
from django.contrib.auth.models import User
from django.utils.timezone import now
import uuid
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator
from django.db.models.signals import post_save
from django.dispatch import receiver
import os
import json

# ===============================
# HELPER FUNCTIONS
# ===============================
def hostel_image_path(instance, filename):
    """Upload path for hostel images"""
    if instance.pk:
        return os.path.join('hostels', str(instance.pk), filename)
    return os.path.join('hostels', 'temp', filename)

# ===============================
# HOSTEL MODELS
# ===============================
class Hostel(models.Model):
    """Main hostel model with enhanced location and free mapping features"""
    
    name = models.CharField(max_length=200)
    landlord = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='managed_hostels',
        null=True,
        blank=True
    )
    main_image = models.ImageField(
        upload_to=hostel_image_path,
        blank=True,
        null=True,
        help_text="Main display image for the hostel"
    )
    description = models.TextField()
    location = models.CharField(max_length=500)
    
    # Enhanced location fields for free mapping
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        help_text="Latitude coordinate (from free geocoding)"
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        help_text="Longitude coordinate (from free geocoding)"
    )
    
    # Map display settings
    map_marker_color = models.CharField(
        max_length=7, default='#4361ee',
        help_text="Hex color for map marker (e.g., #4361ee)"
    )
    marker_icon = models.CharField(
        max_length=20, default='building',
        choices=[
            ('building', 'Building'),
            ('home', 'Home'),
            ('university', 'University'),
            ('bed', 'Bed'),
            ('star', 'Star'),
        ],
        help_text="Icon to display on map"
    )
    
    # Location accuracy
    location_verified = models.BooleanField(default=False)
    geocoding_source = models.CharField(
        max_length=50, blank=True,
        help_text="Source of geocoding data"
    )
    
    # For free routing
    nearest_landmarks = models.TextField(
        blank=True,
        help_text="JSON array of nearby landmarks with coordinates"
    )
    walking_distance_minutes = models.IntegerField(
        null=True, blank=True,
        help_text="Walking time to nearest public transport (minutes)"
    )
    
    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField()
    amenities = models.TextField(blank=True, help_text="Comma-separated amenities")
    rules = models.TextField(blank=True, help_text="Hostel rules and policies")
    
    # Pricing
    min_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Status
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    
    # Statistics
    total_rooms = models.IntegerField(default=0)
    available_rooms = models.IntegerField(default=0)
    average_rating = models.FloatField(default=0)
    review_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-featured', '-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_verified']),
            models.Index(fields=['min_price', 'max_price']),
            models.Index(fields=['location']),
            models.Index(fields=['latitude', 'longitude']),
        ]

    def __str__(self):
        return f"{self.name} - {self.location}"
    
    def save(self, *args, **kwargs):
        # Auto-assign landlord
        if not self.landlord and hasattr(self, '_request_user'):
            self.landlord = self._request_user
        elif not self.landlord:
            admin = User.objects.filter(is_superuser=True).first()
            if admin:
                self.landlord = admin

        # FIRST save → creates PK
        is_new = self.pk is None
        super().save(*args, **kwargs)

        # Stop here if new (no relations yet)
        if is_new:
            return

        updated_fields = []

        # Prices
        room_prices = list(self.rooms.values_list('price_per_month', flat=True))
        if room_prices:
            self.min_price = min(room_prices)
            self.max_price = max(room_prices)
            updated_fields += ['min_price', 'max_price']

        # Room counts
        self.total_rooms = self.rooms.count()
        self.available_rooms = self.rooms.filter(is_available=True).count()
        updated_fields += ['total_rooms', 'available_rooms']

        # Ratings
        ratings = list(self.reviews.values_list('rating', flat=True))
        if ratings:
            self.average_rating = sum(ratings) / len(ratings)
            self.review_count = len(ratings)
            updated_fields += ['average_rating', 'review_count']

        # Save calculated fields only
        if updated_fields:
            super().save(update_fields=updated_fields)

    @property
    def get_main_image_url(self):
        if self.main_image and hasattr(self.main_image, 'url'):
            return self.main_image.url
        return '/static/images/default-hostel.jpg'

    def get_amenities_list(self):
        if self.amenities:
            return [a.strip() for a in self.amenities.split(',')]
        return []
    
    def get_nearest_landmarks_list(self):
        """Parse nearest landmarks from JSON string"""
        try:
            if self.nearest_landmarks:
                return json.loads(self.nearest_landmarks)
        except:
            return []
        return []

class HostelMedia(models.Model):
    """Unified media model for hostels supporting both images and videos"""
    MEDIA_TYPES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('youtube', 'YouTube Video'),
    ]
    
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='media_items')
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPES, default='image')
    
    # For images and uploaded videos
    file = models.FileField(
        upload_to='hostel_media/%Y/%m/%d/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'webp', 'mp4', 'mov', 'avi', 'wmv']
            )
        ]
    )
    
    # For YouTube videos
    youtube_url = models.URLField(blank=True, null=True)
    youtube_thumbnail = models.URLField(blank=True, null=True)
    
    # For all media
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    display_order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['display_order', '-created_at']
        verbose_name_plural = "Hostel Media"
    
    def __str__(self):
        return f"{self.get_media_type_display()} for {self.hostel.name}"
    
    @property
    def get_media_url(self):
        if self.media_type == 'youtube' and self.youtube_url:
            return self.youtube_url
        elif self.file:
            return self.file.url
        return None
    
    @property
    def get_thumbnail_url(self):
        if self.media_type == 'youtube' and self.youtube_thumbnail:
            return self.youtube_thumbnail
        elif self.media_type == 'image' and self.file:
            return self.file.url
        elif self.media_type == 'video' and self.file:
            return '/static/images/video-thumbnail.jpg'
        return '/static/images/default-media.jpg'
    
    def is_image(self):
        return self.media_type == 'image'
    
    def is_video(self):
        return self.media_type in ['video', 'youtube']

class Room(models.Model):
    """Room model with improved features"""
    ROOM_TYPES = [
        ('single', 'Single Room'),
        ('double', 'Double Room'),
        ('shared', 'Shared Dorm (4-8 beds)'),
        ('suite', 'Suite with Private Bath'),
        ('apartment', 'Self-Contained Apartment'),
    ]
    
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=20)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES)
    
    # Room details
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    size_sqft = models.IntegerField(blank=True, null=True, help_text="Room size in square feet")
    capacity = models.IntegerField(default=1, help_text="Maximum number of occupants")
    beds = models.IntegerField(default=1)
    
    # Amenities specific to room
    has_bathroom = models.BooleanField(default=False)
    has_kitchen = models.BooleanField(default=False)
    has_ac = models.BooleanField(default=False)
    has_wifi = models.BooleanField(default=True)
    has_tv = models.BooleanField(default=False)
    has_balcony = models.BooleanField(default=False)
    
    # Pricing
    price_per_month = models.DecimalField(max_digits=10, decimal_places=2)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    utilities_included = models.BooleanField(default=True)
    
    # Availability
    is_available = models.BooleanField(default=True)
    available_from = models.DateField(null=True, blank=True)
    
    # Location within hostel
    floor = models.IntegerField(default=0, help_text="Floor number (0 for ground floor)")
    wing = models.CharField(max_length=50, blank=True, help_text="Building wing/section")
    directions = models.TextField(blank=True, help_text="Directions to find the room")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['room_number', 'floor']
        unique_together = ['hostel', 'room_number']
        indexes = [
            models.Index(fields=['hostel', 'is_available']),
            models.Index(fields=['room_type', 'price_per_month']),
        ]

    def __str__(self):
        return f"{self.hostel.name} - Room {self.room_number} ({self.get_room_type_display()})"
    
    def save(self, *args, **kwargs):
        # Auto-generate title if not provided
        if not self.title:
            self.title = f"{self.get_room_type_display()} - Room {self.room_number}"
        super().save(*args, **kwargs)
        
        # Update hostel pricing
        self.hostel.save()
    
    @property
    def total_price(self):
        return self.price_per_month + self.security_deposit
    
    @property
    def is_occupied(self):
        # Check if there's an active booking
        return self.bookings.filter(
            status__in=['confirmed', 'active']
        ).exists()
    
    def get_features_list(self):
        features = []
        if self.has_bathroom:
            features.append("Private Bathroom")
        if self.has_kitchen:
            features.append("Kitchen")
        if self.has_ac:
            features.append("Air Conditioning")
        if self.has_wifi:
            features.append("WiFi")
        if self.has_tv:
            features.append("TV")
        if self.has_balcony:
            features.append("Balcony")
        return features

class RoomMedia(models.Model):
    """Media specifically for rooms"""
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='media')
    image = models.ImageField(upload_to='room_media/%Y/%m/%d/')
    caption = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['is_primary', 'display_order', '-created_at']
        verbose_name_plural = "Room Media"
    
    def __str__(self):
        return f"Image for Room {self.room.room_number}"
    
    def save(self, *args, **kwargs):
        # Ensure only one primary image per room
        if self.is_primary:
            RoomMedia.objects.filter(room=self.room, is_primary=True).update(is_primary=False)
        super().save(*args, **kwargs)

class Booking(models.Model):
    """Booking model with improved features"""
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('confirmed', 'Confirmed'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Payment Pending'),
        ('partial', 'Partial Payment'),
        ('paid', 'Fully Paid'),
        ('refunded', 'Refunded'),
        ('failed', 'Payment Failed'),
    ]

    booking_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hostel_bookings')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings')

    # Booking dates
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    duration_months = models.IntegerField(default=1, help_text="Duration in months")

    # Pricing
    monthly_rate = models.DecimalField(max_digits=10, decimal_places=2)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='pending'
    )

    # Visitor information
    visitor_name = models.CharField(max_length=200, blank=True)
    visitor_phone = models.CharField(max_length=20, blank=True)
    visitor_email = models.EmailField(blank=True)
    special_requests = models.TextField(blank=True)

    # Visit scheduling
    schedule_visit = models.BooleanField(default=False)
    visit_date = models.DateTimeField(null=True, blank=True)
    visit_confirmed = models.BooleanField(default=False)

    # Admin notes
    admin_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['booking_id']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['room', 'check_in_date', 'check_out_date']),
        ]

    def __str__(self):
        return f"Booking {self.booking_id} - {self.room}"

    def save(self, *args, **kwargs):
        # Auto-set monthly rate & deposit from room
        if not self.monthly_rate:
            self.monthly_rate = self.room.price_per_month

        if not self.security_deposit:
            self.security_deposit = self.room.security_deposit

        # Auto-calculate total amount
        if not self.total_amount:
            self.total_amount = (
                self.monthly_rate * self.duration_months
            ) + self.security_deposit

        # Auto-fill visitor info
        if not self.visitor_name and self.user:
            self.visitor_name = (
                f"{self.user.first_name} {self.user.last_name}".strip()
                or self.user.username
            )

        if not self.visitor_email and self.user.email:
            self.visitor_email = self.user.email

        super().save(*args, **kwargs)

        # Update room availability
        if self.status in ['confirmed', 'active']:
            self.room.is_available = False
        elif self.status in ['completed', 'cancelled', 'rejected']:
            self.room.is_available = True

        self.room.save(update_fields=['is_available'])

    # Helper methods
    def is_active(self):
        return self.status in ['confirmed', 'active']

    def remaining_amount(self):
        return self.total_amount - self.amount_paid

    def get_status_color(self):
        return {
            'pending': 'warning',
            'confirmed': 'success',
            'active': 'primary',
            'completed': 'info',
            'cancelled': 'danger',
            'rejected': 'secondary',
        }.get(self.status, 'secondary')

    def get_payment_status_color(self):
        return {
            'pending': 'warning',
            'partial': 'info',
            'paid': 'success',
            'refunded': 'secondary',
            'failed': 'danger',
        }.get(self.payment_status, 'secondary')

class BookingMessage(models.Model):
    """Messaging system between users and landlords"""
    MESSAGE_TYPES = [
        ('general', 'General Inquiry'),
        ('booking', 'Booking Related'),
        ('payment', 'Payment Related'),
        ('visit', 'Visit Scheduling'),
        ('issue', 'Issue Report'),
    ]
    
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_booking_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_booking_messages')
    
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='general')
    subject = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    
    # File attachments
    attachment = models.FileField(
        upload_to='booking_messages/%Y/%m/%d/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'])]
    )
    
    # Status
    is_read = models.BooleanField(default=False)
    is_important = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['booking', 'created_at']),
            models.Index(fields=['sender', 'recipient', 'is_read']),
        ]
    
    def __str__(self):
        return f"Message from {self.sender.username} for Booking {self.booking.booking_id}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()

class Review(models.Model):
    """Review system for hostels"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hostel_reviews')
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='reviews')
    booking = models.OneToOneField(Booking, on_delete=models.SET_NULL, null=True, blank=True, related_name='review')
    
    # Ratings (1-5)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    cleanliness = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=5)
    location = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=5)
    value = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=5)
    amenities = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], default=5)
    
    # Review content
    title = models.CharField(max_length=200)
    comment = models.TextField()
    pros = models.TextField(blank=True, help_text="What you liked (comma separated)")
    cons = models.TextField(blank=True, help_text="What could be improved (comma separated)")
    
    # Verification
    is_verified = models.BooleanField(default=False, help_text="Verified as actual guest")
    would_recommend = models.BooleanField(default=True)
    
    # Status
    is_approved = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'hostel']
        indexes = [
            models.Index(fields=['hostel', 'rating']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"Review by {self.user.username} for {self.hostel.name}"
    
    @property
    def average_rating(self):
        ratings = [self.rating, self.cleanliness, self.location, self.value, self.amenities]
        return sum(ratings) / len(ratings)
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update hostel rating
        self.hostel.save()

# ===============================
# ROUTING AND MAPPING MODELS
# ===============================
class HostelRoute(models.Model):
    """Free route/path information using OSRM"""
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='routes')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Start point (free text or coordinates)
    start_name = models.CharField(max_length=200)
    start_address = models.TextField(blank=True)
    start_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    start_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # Route information (calculated via free OSRM)
    distance_meters = models.IntegerField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    route_type = models.CharField(
        max_length=20,
        choices=[
            ('foot', 'Walking'),
            ('bike', 'Cycling'),
            ('car', 'Driving'),
        ],
        default='foot'
    )
    
    # Simplified route geometry (store as JSON)
    route_geometry = models.TextField(
        blank=True,
        help_text="GeoJSON LineString geometry"
    )
    
    # Route instructions (store as JSON)
    route_instructions = models.TextField(
        blank=True,
        help_text="JSON array of step-by-step instructions"
    )
    
    is_public = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} → {self.hostel.name}"
    
    def get_route_geometry_json(self):
        """Parse route geometry from JSON string"""
        try:
            if self.route_geometry:
                return json.loads(self.route_geometry)
        except:
            return None
        return None
    
    def get_route_instructions_list(self):
        """Parse route instructions from JSON string"""
        try:
            if self.route_instructions:
                return json.loads(self.route_instructions)
        except:
            return []
        return []
    
    @property
    def distance_km(self):
        """Get distance in kilometers"""
        if self.distance_meters:
            return round(self.distance_meters / 1000, 2)
        return None
    
    @property
    def duration_minutes(self):
        """Get duration in minutes"""
        if self.duration_seconds:
            return round(self.duration_seconds / 60, 1)
        return None

class Landmark(models.Model):
    """Free landmark database for routing"""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    
    landmark_type = models.CharField(
        max_length=50,
        choices=[
            ('bus_stop', 'Bus Stop'),
            ('train_station', 'Train Station'),
            ('university', 'University Building'),
            ('market', 'Market'),
            ('hospital', 'Hospital'),
            ('mall', 'Shopping Mall'),
            ('park', 'Park'),
            ('landmark', 'Famous Landmark'),
        ]
    )
    
    is_verified = models.BooleanField(default=False)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['latitude', 'longitude']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_landmark_type_display()})"
    
    @property
    def coordinates(self):
        """Get coordinates as tuple"""
        return (float(self.latitude), float(self.longitude))

class RouteLandmark(models.Model):
    """Landmarks along routes (specific to routes)"""
    route = models.ForeignKey(HostelRoute, on_delete=models.CASCADE, related_name='landmarks')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    landmark_type = models.CharField(max_length=50, 
                                    choices=[('bus_stop', 'Bus Stop'), ('market', 'Market'),
                                             ('hospital', 'Hospital'), ('school', 'School'),
                                             ('restaurant', 'Restaurant'), ('park', 'Park'),
                                             ('landmark', 'Landmark')])
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['route', 'order']
    
    def __str__(self):
        return f"{self.name} on route to {self.route.hostel.name}"

class UserSavedLocation(models.Model):
    """User's saved locations for quick routing"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_locations')
    name = models.CharField(max_length=200)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    
    location_type = models.CharField(
        max_length=50,
        choices=[
            ('home', 'Home'),
            ('work', 'Work/University'),
            ('frequent', 'Frequent Location'),
            ('other', 'Other'),
        ],
        default='other'
    )
    
    is_default_start = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_default_start', 'name']
        unique_together = ['user', 'name']
    
    def __str__(self):
        return f"{self.user.username}'s {self.name}"

class SavedRoute(models.Model):
    """User saved routes"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_routes')
    route = models.ForeignKey(HostelRoute, on_delete=models.CASCADE, related_name='saved_by')
    start_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    start_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    custom_name = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'route']
    
    def __str__(self):
        return f"{self.user.username}'s route to {self.route.hostel.name}"

class RouteRequest(models.Model):
    """Cache for free route calculations"""
    start_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    start_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    end_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    end_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    route_type = models.CharField(max_length=20)
    
    # Cached route data
    distance_meters = models.IntegerField()
    duration_seconds = models.IntegerField()
    route_geometry = models.TextField()  # GeoJSON
    route_instructions = models.TextField()  # JSON
    
    # Cache management
    calculated_at = models.DateTimeField(auto_now_add=True)
    hits = models.IntegerField(default=0)
    last_used = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [
            'start_latitude', 'start_longitude',
            'end_latitude', 'end_longitude',
            'route_type'
        ]
        indexes = [
            models.Index(fields=['start_latitude', 'start_longitude']),
            models.Index(fields=['end_latitude', 'end_longitude']),
        ]
    
    def __str__(self):
        return f"Route cache: {self.route_type}"

class MapSettings(models.Model):
    """Global map settings for free services"""
    # Map provider settings
    map_provider = models.CharField(
        max_length=50,
        default='openstreetmap',
        choices=[
            ('openstreetmap', 'OpenStreetMap'),
            ('opentopomap', 'OpenTopoMap'),
            ('cartodb', 'CartoDB'),
            ('esri', 'ESRI World Imagery'),
        ]
    )
    
    # Default map center (for your city/university)
    default_latitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        default=-1.286389  # Nairobi example
    )
    default_longitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        default=36.817223  # Nairobi example
    )
    default_zoom = models.IntegerField(default=13)
    
    # Routing service
    routing_service = models.CharField(
        max_length=50,
        default='osrm',
        choices=[
            ('osrm', 'OSRM (Open Source Routing Machine)'),
            ('graphhopper', 'GraphHopper (Free Tier)'),
            ('nominatim', 'OpenStreetMap Nominatim'),
        ]
    )
    
    # Rate limiting
    requests_per_minute = models.IntegerField(default=30)
    cache_duration_hours = models.IntegerField(default=24)
    
    # Display settings
    cluster_markers = models.BooleanField(default=True)
    show_traffic = models.BooleanField(default=False)
    show_transit = models.BooleanField(default=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Map Settings"
    
    def save(self, *args, **kwargs):
        # Ensure only one settings instance
        self.pk = 1
        super().save(*args, **kwargs)
    
    @classmethod
    def load(cls):
        """Load or create default settings"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

class HostelNotification(models.Model):
    """Notification system for hostel bookings and messages"""
    NOTIFICATION_TYPES = [
        ('booking_created', 'New Booking Request'),
        ('booking_confirmed', 'Booking Confirmed'),
        ('booking_cancelled', 'Booking Cancelled'),
        ('booking_reminder', 'Booking Reminder'),
        ('message_received', 'New Message'),
        ('payment_received', 'Payment Received'),
        ('visit_scheduled', 'Visit Scheduled'),
        ('review_posted', 'New Review'),
        ('system', 'System Notification'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hostel_notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    
    # Related objects
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, null=True, blank=True)
    message = models.ForeignKey(BookingMessage, on_delete=models.CASCADE, null=True, blank=True)
    review = models.ForeignKey(Review, on_delete=models.CASCADE, null=True, blank=True)
    
    # Notification content
    title = models.CharField(max_length=200)
    content = models.TextField()
    data = models.JSONField(default=dict, blank=True)  # Extra data
    
    # Status
    is_read = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', 'created_at']),
            models.Index(fields=['notification_type', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.notification_type} - {self.user.username}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()
    
    def get_icon(self):
        icons = {
            'booking_created': 'fa-calendar-plus',
            'booking_confirmed': 'fa-check-circle',
            'booking_cancelled': 'fa-times-circle',
            'message_received': 'fa-envelope',
            'payment_received': 'fa-credit-card',
            'system': 'fa-info-circle',
        }
        return icons.get(self.notification_type, 'fa-bell')

# ===============================
# SIGNALS
# ===============================
@receiver(post_save, sender=Booking)
def create_booking_notification(sender, instance, created, **kwargs):
    """Create notifications for booking events"""
    if created:
        # Notify landlord
        if instance.room.hostel.landlord:
            HostelNotification.objects.create(
                user=instance.room.hostel.landlord,
                notification_type='booking_created',
                booking=instance,
                title='New Booking Request',
                content=f'{instance.user.username} has requested to book {instance.room}',
                data={'booking_id': str(instance.booking_id)}
            )
        
        # Notify user
        HostelNotification.objects.create(
            user=instance.user,
            notification_type='booking_created',
            booking=instance,
            title='Booking Request Submitted',
            content=f'Your booking request for {instance.room} has been submitted',
            data={'booking_id': str(instance.booking_id)}
        )
    else:
        # Handle status changes
        if instance.status == 'confirmed':
            HostelNotification.objects.create(
                user=instance.user,
                notification_type='booking_confirmed',
                booking=instance,
                title='Booking Confirmed!',
                content=f'Your booking for {instance.room} has been confirmed',
                data={'booking_id': str(instance.booking_id)}
            )

@receiver(post_save, sender=BookingMessage)
def create_message_notification(sender, instance, created, **kwargs):
    """Create notifications for new messages"""
    if created:
        HostelNotification.objects.create(
            user=instance.recipient,
            notification_type='message_received',
            message=instance,
            title='New Message',
            content=f'You have a new message from {instance.sender.username}',
            data={'booking_id': str(instance.booking.booking_id)}
        )

@receiver(post_save, sender=Review)
def create_review_notification(sender, instance, created, **kwargs):
    """Create notifications for new reviews"""
    if created and instance.hostel.landlord:
        HostelNotification.objects.create(
            user=instance.hostel.landlord,
            notification_type='review_posted',
            review=instance,
            title='New Review',
            content=f'{instance.user.username} posted a review for {instance.hostel.name}',
            data={'rating': instance.rating}
        )
# ------------------------
# Marketplace Models
# ------------------------
class MarketplaceUserProfile(models.Model):
    USER_TYPE_CHOICES = (
        ('admin', 'Admin'),
        ('seller', 'Seller'),
        ('buyer', 'Buyer'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='marketplace_profile')
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='buyer')
    is_verified = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=15, blank=True)
    profile_image = models.ImageField(upload_to='marketplace_profile_images/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    date_verified = models.DateTimeField(null=True, blank=True)
    verification_document = models.FileField(upload_to='marketplace_verification_docs/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_user_type_display()}"
    
    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username


class MarketplaceCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon_class = models.CharField(max_length=50, default='fas fa-box')
    slug = models.SlugField(unique=True)
    
    class Meta:
        verbose_name_plural = "Marketplace Categories"
    
    def __str__(self):
        return self.name


class MarketplaceProduct(models.Model):
    CONDITION_CHOICES = (
        ('new', 'Brand New'),
        ('like_new', 'Like New'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_products')
    category = models.ForeignKey(MarketplaceCategory, on_delete=models.SET_NULL, null=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    location = models.CharField(max_length=200)
    is_sold = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    views = models.PositiveIntegerField(default=0)
    
    size = models.CharField(max_length=50, blank=True, null=True)
    weight = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    dimensions = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - Ksh {self.price}"
    
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('marketplace_product_detail', kwargs={'pk': self.id})
    
    def increment_views(self):
        self.views += 1
        self.save()
    
    def get_seller_profile(self):
        return MarketplaceUserProfile.objects.get_or_create(user=self.seller)[0]


class MarketplaceProductImage(models.Model):
    product = models.ForeignKey(MarketplaceProduct, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='marketplace_product_images/')
    is_main = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-is_main', 'created_at']
    
    def __str__(self):
        return f"Image for {self.product.title}"


class MarketplaceProductVideo(models.Model):
    product = models.ForeignKey(MarketplaceProduct, on_delete=models.CASCADE, related_name='videos')
    video = models.FileField(upload_to='marketplace_product_videos/')
    thumbnail = models.ImageField(upload_to='marketplace_video_thumbnails/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Video for {self.product.title}"


class MarketplaceOrder(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(MarketplaceProduct, on_delete=models.CASCADE, related_name='orders')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_orders')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_sales')
    quantity = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    shipping_address = models.TextField()
    phone_number = models.CharField(max_length=15)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Marketplace Order {self.id} - {self.product.title}"


class MarketplaceMessage(models.Model):
    MESSAGE_TYPES = (
        ('order', 'Order Related'),
        ('general', 'General Inquiry'),
        ('support', 'Support'),
    )
    
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_received_messages')
    order = models.ForeignKey(MarketplaceOrder, on_delete=models.CASCADE, null=True, blank=True, related_name='messages')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='general')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Marketplace Message from {self.sender} to {self.receiver}"


class MarketplaceReview(models.Model):
    RATING_CHOICES = (
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    )
    
    order = models.OneToOneField(MarketplaceOrder, on_delete=models.CASCADE, related_name='review')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_given_reviews')
    reviewed_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='marketplace_reviews')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Marketplace Review for {self.reviewed_user} by {self.reviewer}"