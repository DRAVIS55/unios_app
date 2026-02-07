import google.oauth2.credentials
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.http
from django.conf import settings
from django.shortcuts import redirect, render
from django.http import HttpResponse
from .models import YouTubeToken
from django.http import HttpResponse
from django.shortcuts import redirect
import google_auth_oauthlib.flow
from oauthlib.oauth2.rfc6749.errors import InsecureTransportError
from django.shortcuts import redirect
from django.http import HttpResponse
import os
import google_auth_oauthlib.flow
from oauthlib.oauth2.rfc6749.errors import InsecureTransportError
from .models import YouTubeToken
from django.shortcuts import redirect
from django.http import HttpResponse
import os
from django.conf import settings
# Convert credentials to dict
def credentials_to_dict(credentials):
    return {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': " ".join(credentials.scopes) if isinstance(credentials.scopes, list) else credentials.scopes,
    }


def get_site_credentials():
    try:
        token_obj = YouTubeToken.objects.first()
        return google.oauth2.credentials.Credentials(
            token=token_obj.token,
            refresh_token=token_obj.refresh_token,
            token_uri=token_obj.token_uri,
            client_id=token_obj.client_id,
            client_secret=token_obj.client_secret,
            scopes=token_obj.scopes.split(" ")
        )
    except YouTubeToken.DoesNotExist:
        return None


# Admin login to connect YouTube once
def youtube_login(request):
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        settings.GOOGLE_OAUTH2_CLIENT_SECRETS_JSON,
        scopes=settings.GOOGLE_OAUTH2_SCOPES
    )
    flow.redirect_uri = request.build_absolute_uri('/youtube/callback/')
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt="consent"
    )
    request.session['state'] = state
    return redirect(authorization_url)
       
def youtube_home(request):
    return redirect("youtube_videos")  # or render a template



# Optional: force insecure transport for DEBUG
if settings.DEBUG:
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"


# Helper to convert credentials object to dict for database storage
def credentials_to_dict(credentials):
    return {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': " ".join(credentials.scopes) if isinstance(credentials.scopes, list) else credentials.scopes,
    }


def youtube_callback(request):
    flow = google_auth_oauthlib.flow.Flow.from_client_secrets_file(
        os.path.join(settings.BASE_DIR, "credentials/client_secret.json"),
        scopes=[
            "https://www.googleapis.com/auth/youtube.readonly",
            "https://www.googleapis.com/auth/youtube.upload"
        ],
        redirect_uri=request.build_absolute_uri('/youtube/callback/')
    )

    try:
        # Exchange authorization code for credentials
        flow.fetch_token(authorization_response=request.build_absolute_uri())
        credentials = flow.credentials

        # Save credentials to database
        creds_dict = credentials_to_dict(credentials)
        YouTubeToken.objects.all().delete()  # keep only one token
        YouTubeToken.objects.create(**creds_dict)

        # Redirect to video listing
        return redirect("youtube_videos")

    except InsecureTransportError:
        return HttpResponse(
            """
            <h2>❌ OAuth Error: Insecure Transport</h2>
            <p>Google OAuth requires <b>HTTPS</b>, but you are running on <b>HTTP</b>.</p>
            <p>For local development, run this in your terminal before restarting Django:</p>
            <pre>
            Windows (PowerShell): $env:OAUTHLIB_INSECURE_TRANSPORT=1
            Linux / Mac: export OAUTHLIB_INSECURE_TRANSPORT=1
            </pre>
            <p>⚠️ Make sure to remove this in production and use HTTPS instead.</p>
            """,
            status=400
        )

    except Exception as e:
        return HttpResponse(
            f"<h2>Unexpected OAuth Error:</h2><pre>{str(e)}</pre>",
            status=500
        )


# Show videos to everyone
def youtube_videos(request):
    credentials = get_site_credentials()
    if not credentials:
        return HttpResponse("⚠️ Site owner has not connected YouTube yet.")

    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=credentials)

    # refresh updated token
    token_obj = YouTubeToken.objects.first()
    token_obj.token = credentials.token
    token_obj.save()

    # Fetch uploads
    channel = youtube.channels().list(part="contentDetails", mine=True).execute()
    uploads_playlist_id = channel['items'][0]['contentDetails']['relatedPlaylists']['uploads']

    playlist_items = youtube.playlistItems().list(
        part="snippet",
        playlistId=uploads_playlist_id,
        maxResults=12
    ).execute()

    videos = [
        {
            'title': item['snippet']['title'],
            'videoId': item['snippet']['resourceId']['videoId'],
            'thumbnail': item['snippet']['thumbnails']['medium']['url']
        }
        for item in playlist_items['items']
    ]

    return render(request, "youtube_videos.html", {"videos": videos})
