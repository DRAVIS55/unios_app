from django import forms
from django.contrib.auth.models import User
from .models import (
    TimetableEntry, Advertisement, News, Memo, Reel, Hostel,
    Religion, Politics, Music
)
from .models import Confession
from .models import Religion, Politics


from django import forms
from .models import Post, Comment, Event, Scripture, DailyMotivation

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['religion', 'content', 'image', 'emoji']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Share your thoughts, prayers, or testimonies...',
                'class': 'form-control'
            }),
            'emoji': forms.TextInput(attrs={
                'placeholder': 'Optional emoji 😊🙏✨',
                'class': 'form-control'
            }),
        }

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content', 'emoji']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Add a comment...',
                'class': 'form-control'
            }),
            'emoji': forms.TextInput(attrs={
                'placeholder': 'Optional emoji 😊',
                'class': 'form-control'
            }),
        }

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['religion', 'title', 'description', 'event_type', 'location', 
                 'start_time', 'end_time', 'image', 'is_virtual', 'virtual_link']
        widgets = {
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class ScriptureForm(forms.ModelForm):
    class Meta:
        model = Scripture
        fields = ['religion', 'title', 'content', 'category', 'chapter', 'verse', 'tags', 'audio_url']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 6}),
            'tags': forms.TextInput(attrs={'placeholder': 'comma,separated,tags'}),
        }
class PoliticsForm(forms.ModelForm):
    class Meta:
        model = Politics
        fields = ['title', 'description', 'party', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Enter description', 'rows': 4}),
            'party': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter party'}),
        }
# campus_politics/forms.py
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import PoliticalPost, PoliticalLeader, PostSupport, Donation, PoliticalComment

# Unique form names to avoid conflicts
class CampusPoliticalUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for fieldname in ['username', 'password1', 'password2']:
            self.fields[fieldname].help_text = None
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class CampusPoliticalLoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'id': 'loginUsername'  # Match HTML id
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
            'id': 'loginPassword'  # Match HTML id
        })
    )
    remember_me = forms.BooleanField(required=False, initial=False)


class CampusPoliticalPostForm(forms.ModelForm):
    file_url = forms.URLField(required=False, widget=forms.URLInput(attrs={
        'class': 'form-control',
        'placeholder': 'External media URL',
        'id': 'postFileUrl'
    }))
    
    class Meta:
        model = PoliticalPost
        fields = ['title', 'description', 'content_type', 'location_type', 
                 'party', 'file', 'file_url', 'is_fundraiser', 'fundraising_goal']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Post Title',
                'id': 'postTitle'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description',
                'id': 'postDescription'
            }),
            'content_type': forms.Select(attrs={
                'class': 'form-control',
                'id': 'postContentType'
            }),
            'location_type': forms.Select(attrs={
                'class': 'form-control',
                'id': 'postLocationType'
            }),
            'party': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Political Party (Optional)',
                'id': 'postParty'
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'id': 'postFile'
            }),
            'is_fundraiser': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'id': 'postIsFundraiser'
            }),
            'fundraising_goal': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01',
                'id': 'postFundraisingGoal'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].required = False
        self.fields['fundraising_goal'].required = False
        
    def clean(self):
        cleaned_data = super().clean()
        is_fundraiser = cleaned_data.get('is_fundraiser', False)
        fundraising_goal = cleaned_data.get('fundraising_goal', 0)
        
        if is_fundraiser and (not fundraising_goal or fundraising_goal <= 0):
            self.add_error('fundraising_goal', 'Fundraising goal must be greater than 0 for fundraisers')
        
        return cleaned_data

class CampusPoliticalSupportForm(forms.ModelForm):
    SUPPORT_CHOICES = [
        ('post', 'Post'),
        ('leader', 'Leader'),
    ]
    
    support_type = forms.ChoiceField(
        choices=SUPPORT_CHOICES,
        widget=forms.HiddenInput(attrs={'id': 'supportType'})
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Add a message (optional)',
            'id': 'supportMessage'
        })
    )
    
    class Meta:
        model = PostSupport
        fields = ['message']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['post_id'] = forms.IntegerField(
            required=False,
            widget=forms.HiddenInput(attrs={'id': 'supportId'})
        )
        self.fields['leader_id'] = forms.IntegerField(
            required=False,
            widget=forms.HiddenInput(attrs={'id': 'supportId'})
        )


class CampusPoliticalDonationForm(forms.ModelForm):
    class Meta:
        model = Donation
        fields = ['amount', 'message', 'anonymous']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '0.01',
                'placeholder': 'Amount in USD',
                'id': 'donateAmount'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add a message (optional)',
                'id': 'donateMessage'
            }),
            'anonymous': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'id': 'donateAnonymous'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['post_id'] = forms.IntegerField(
            widget=forms.HiddenInput(attrs={'id': 'donatePostId'})
        )


class CampusPoliticalCommentForm(forms.ModelForm):
    class Meta:
        model = PoliticalComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Add a comment...'
            })
        }


class CampusPoliticalLeaderForm(forms.ModelForm):
    class Meta:
        model = PoliticalLeader
        fields = ['position', 'bio', 'avatar', 'party', 'contact_email', 
                 'contact_phone', 'website', 'facebook_url', 'twitter_url', 
                 'instagram_url']
        widgets = {
            'position': forms.TextInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'party': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'facebook_url': forms.URLInput(attrs={'class': 'form-control'}),
            'twitter_url': forms.URLInput(attrs={'class': 'form-control'}),
            'instagram_url': forms.URLInput(attrs={'class': 'form-control'}),
        }


class CampusPoliticalRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize field attributes to match HTML
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'id': 'registerUsername',
            'placeholder': 'Username'
        })
        self.fields['email'].widget.attrs.update({
            'class': 'form-control',
            'id': 'registerEmail',
            'placeholder': 'Email'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'id': 'registerPassword',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'id': 'registerPassword2',
            'placeholder': 'Confirm Password'
        })
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user
from django import forms
from .models import Confession

class ConfessionForm(forms.ModelForm):
    emoji_choices = [
        ('', 'Select an emoji (optional)'),
        ('❤️', '❤️ Love'),
        ('😂', '😂 Laugh'),
        ('😢', '😢 Sad'),
        ('😮', '😮 Surprised'),
        ('😎', '😎 Cool'),
        ('🤔', '🤔 Thinking'),
        ('🔥', '🔥 Fire'),
        ('⭐', '⭐ Star'),
        ('🎉', '🎉 Celebrate'),
        ('💭', '💭 Thought'),
    ]
    
    emoji = forms.ChoiceField(
        choices=emoji_choices,
        required=False,
        widget=forms.Select(attrs={
            'class': 'emoji-select',
            'style': 'font-size: 1.2em'
        })
    )
    
    class Meta:
        model = Confession
        fields = ['content', 'image', 'emoji']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Write your confession here...',
                'class': 'confession-textarea'
            }),
            'image': forms.FileInput(attrs={
                'class': 'image-upload-input',
                'accept': 'image/*'
            })
        }

# ====================== Auth Forms ======================

class SignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Password")
    confirm_password = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match")
        return cleaned_data

# ====================== Admin Login Form ======================
class AdminLoginForm(forms.Form):
    username = forms.CharField(label="Username")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        password = cleaned_data.get("password")

        from django.contrib.auth import authenticate
        user = authenticate(self.request, username=username, password=password)

        if user is None:
            raise forms.ValidationError("Invalid username or password")

        if not (user.is_staff or user.is_superuser):
            raise forms.ValidationError("🚫 You are not allowed to access the admin panel.")

        cleaned_data["user"] = user
        return cleaned_data

    def get_user(self):
        return self.cleaned_data.get("user")

class LoginForm(forms.Form):
    username = forms.CharField(label="Username")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")
    remember_me = forms.BooleanField(required=False, initial=False, label="Remember Me")
    passwordless = forms.BooleanField(required=False, initial=False, label="Passwordless Login")

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)

    def get_user(self):
        from django.contrib.auth import authenticate
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        return authenticate(self.request, username=username, password=password)


# ====================== PDF Upload Form ======================

class PDFUploadForm(forms.Form):
    timetable_pdf = forms.FileField(label="Upload Timetable PDF")

# ======================EXAM PDF Upload Form ======================

class ExamPDFUploadForm(forms.Form):
    Examtimetable_pdf = forms.FileField(label="Upload Timetable PDF")


# ====================== Admin Forms ======================

class AdminRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=False, label="Password")

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'is_staff']


# ====================== Content Forms ======================

def optional_file_field(field):
    """
    Sets required=False for file/image/audio fields for editing purposes
    """
    if isinstance(field.widget, (forms.ClearableFileInput,)):
        field.required = False
    return field

class AdvertisementForm(forms.ModelForm):
    class Meta:
        model = Advertisement
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            optional_file_field(field)

class NewsForm(forms.ModelForm):
    class Meta:
        model = News
        fields = '__all__'

class MemoForm(forms.ModelForm):
    class Meta:
        model = Memo
        fields = '__all__'

class ReelForm(forms.ModelForm):
    class Meta:
        model = Reel
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            optional_file_field(field)

class HostelForm(forms.ModelForm):
    class Meta:
        model = Hostel
        fields = '__all__'


# ====================== Admin Panel Category Forms ======================

class ReligionForm(forms.ModelForm):
    class Meta:
        model = Religion
        fields = '__all__'

class PoliticsForm(forms.ModelForm):
    class Meta:
        model = Politics
        fields = '__all__'

class MusicForm(forms.ModelForm):
    class Meta:
        model = Music
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            optional_file_field(field)

# forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from .models import *

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Username'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Password'
    }))

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

# forms.py - Hostel-specific forms
from django import forms
from django.core.validators import FileExtensionValidator
from .models import Hostel, HostelMedia, Room, RoomMedia, Booking, BookingMessage, Review

class HostelForm(forms.ModelForm):
    class Meta:
        model = Hostel
        fields = [
            'name', 'description', 'location', 'latitude', 'longitude',
            'contact_phone', 'contact_email', 'amenities', 'rules',
            'main_image'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'location': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'amenities': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'WiFi, Parking, Laundry, Kitchen, etc.'}),
            'rules': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'House rules and policies'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
        }

class HostelMediaForm(forms.ModelForm):
    MEDIA_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('youtube', 'YouTube Video'),
    ]
    
    media_type = forms.ChoiceField(choices=MEDIA_TYPE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    
    class Meta:
        model = HostelMedia
        fields = ['media_type', 'file', 'youtube_url', 'title', 'description', 'is_featured', 'display_order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'youtube_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://youtube.com/watch?v=...'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        media_type = cleaned_data.get('media_type')
        
        if media_type == 'youtube':
            if not cleaned_data.get('youtube_url'):
                self.add_error('youtube_url', 'YouTube URL is required for YouTube videos')
        elif media_type in ['image', 'video']:
            if not cleaned_data.get('file'):
                self.add_error('file', f'File is required for {media_type} uploads')
        
        return cleaned_data

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = [
            'room_number', 'room_type', 'title', 'description',
            'size_sqft', 'capacity', 'beds',
            'has_bathroom', 'has_kitchen', 'has_ac', 'has_wifi', 'has_tv', 'has_balcony',
            'price_per_month', 'security_deposit', 'utilities_included',
            'is_available', 'available_from',
            'floor', 'wing', 'directions'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'directions': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'available_from': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'price_per_month': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'security_deposit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

class RoomMediaForm(forms.ModelForm):
    class Meta:
        model = RoomMedia
        fields = ['image', 'caption', 'is_primary', 'display_order']
        widgets = {
            'caption': forms.TextInput(attrs={'class': 'form-control'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_primary': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = [
            'check_in_date', 'check_out_date',
            'visitor_name', 'visitor_phone', 'visitor_email',
            'special_requests', 'schedule_visit', 'visit_date'
        ]
        widgets = {
            'check_in_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'check_out_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'visit_date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'special_requests': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'visitor_name': forms.TextInput(attrs={'class': 'form-control'}),
            'visitor_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'visitor_email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class MessageForm(forms.ModelForm):
    class Meta:
        model = BookingMessage
        fields = ['message_type', 'subject', 'content', 'attachment']
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'message_type': forms.Select(attrs={'class': 'form-control'}),
        }

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = [
            'rating', 'cleanliness', 'location', 'value', 'amenities',
            'title', 'comment', 'pros', 'cons', 'would_recommend'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'pros': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'What you liked (comma separated)'}),
            'cons': forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'What could be improved (comma separated)'}),
            'would_recommend': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

from django import forms
from django.contrib.auth.models import User
from .models import *

class MarketplaceUserRegistrationForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    user_type = forms.ChoiceField(choices=MarketplaceUserProfile.USER_TYPE_CHOICES, widget=forms.RadioSelect)
    password1 = forms.CharField(widget=forms.PasswordInput, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")
    
    class Meta:
        model = User
        fields = ('username', 'email')
    
    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username already exists.")
        return username
    
    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already registered.")
        return email
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match.")
        
        return cleaned_data

class MarketplaceProductForm(forms.ModelForm):
    class Meta:
        model = MarketplaceProduct
        fields = [
            'category', 'title', 'description', 'price',
            'condition', 'location', 'size', 'weight', 'dimensions'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'condition': forms.Select(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'size': forms.TextInput(attrs={'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={'step': '0.01', 'class': 'form-control'}),
            'dimensions': forms.TextInput(attrs={'class': 'form-control'}),
        }

class MarketplaceImageForm(forms.ModelForm):
    class Meta:
        model = MarketplaceProductImage
        fields = ['image', 'is_main']
        widgets = {
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_main': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class MarketplaceVideoForm(forms.ModelForm):
    class Meta:
        model = MarketplaceProductVideo
        fields = ['video', 'thumbnail']
        widgets = {
            'video': forms.FileInput(attrs={'class': 'form-control', 'accept': 'video/*'}),
            'thumbnail': forms.FileInput(attrs={'class': 'form-control'}),
        }

class MarketplaceOrderForm(forms.ModelForm):
    class Meta:
        model = MarketplaceOrder
        fields = ['quantity', 'shipping_address', 'phone_number', 'notes']
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'min': 1, 'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
        }

class MarketplaceMessageForm(forms.ModelForm):
    class Meta:
        model = MarketplaceMessage
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'Type your message here...'
            }),
        }

class MarketplaceReviewForm(forms.ModelForm):
    class Meta:
        model = MarketplaceReview
        fields = ['rating', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'rating': forms.Select(attrs={'class': 'form-control'}),
        }

class MarketplaceProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    email = forms.EmailField(required=True)
    
    class Meta:
        model = MarketplaceUserProfile
        fields = ['user_type', 'phone_number', 'bio', 'profile_image']
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'user_type': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email
    
    def save(self, commit=True):
        profile = super().save(commit=False)
        
        # Update User model fields
        if self.instance and self.instance.user:
            self.instance.user.first_name = self.cleaned_data['first_name']
            self.instance.user.last_name = self.cleaned_data['last_name']
            self.instance.user.email = self.cleaned_data['email']
            self.instance.user.save()
        
        if commit:
            profile.save()
        
        return profile
      