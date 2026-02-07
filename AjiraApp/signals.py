from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Create a user profile when a new user is created.
    Only create if it doesn't exist already.
    """
    if created:
        # Use get_or_create to handle existing profiles gracefully
        # This prevents duplicate creation attempts
        profile, created = UserProfile.objects.get_or_create(user=instance)
        if created:
            # Profile was created - you can set defaults here
            profile.bio = "New user"
            profile.save()
        # If profile already exists, do nothing