# AjiraApp/middleware.py
from .models import VisitorLog
from django.utils.deprecation import MiddlewareMixin
from django.utils import timezone
class IPVisitorMiddleware(MiddlewareMixin):
    def process_request(self, request):
        ip = self.get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        # Use session to avoid duplicate logs for the same user in one session
        if not request.session.get("visitor_logged", False):
            if ip:
                VisitorLog.objects.create(ip_address=ip, user_agent=user_agent)
                request.session["visitor_logged"] = True

    def get_client_ip(self, request):
        """Get client IP even if behind proxy or load balancer"""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            ip = request.META.get("REMOTE_ADDR", "")
        return ip

# ================== MIDDLEWARE FOR ONLINE STATUS ==================
from django.utils import timezone
from django.contrib.auth.models import AnonymousUser

class OnlineStatusMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Only touch profile if user is authenticated AND profile exists
        if request.user.is_authenticated:
            try:
                profile = request.user.profile
            except Exception:
                profile = None

            # Only update fields that ACTUALLY EXIST
            if profile and hasattr(profile, "online_status") and hasattr(profile, "last_seen"):
                profile.online_status = True
                profile.last_seen = timezone.now()
                profile.save(update_fields=["online_status", "last_seen"])

        return response
# ================== MIDDLEWARE TO EXPOSE CSRF TOKEN IN COOKIE ==================
from django.utils.deprecation import MiddlewareMixin

class CsrfExposeMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if request.META.get('CSRF_COOKIE'):
            response.set_cookie('csrftoken', request.META['CSRF_COOKIE'])
        return response