from django.urls import path
from . import views, youtube, tests, mess,admin_panel
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # ==================== Main Pages ==================== #
    path("", views.homepage, name="homepage"),
    path("portal/", views.portal, name="portal"),
    path("index/", views.index, name="index"),
    path('timetable/', views.timetable_view, name='timetable'),
    path("api/timetable/", views.timetable_api, name="timetable_api"),
    path("upload/", views.upload_timetable, name="upload_timetable"),
    
    # ==================== Authentication ==================== #
    path("auth/", views.auth_view, name="auth"),
    path("logout/", views.logout_view, name="logout"),
    
    
    
    # ==================== Legacy Chat (Old System) ==================== #
    # Keep these for compatibility if you have old code
    path("confessions/", views.confession, name="confession-board"),
    path("displayer/<str:section>/", views.displayer, name="displayer-board"),
    #path("messages/send/", views.send_message_global, name="send-message"),
    #path("messages/", views.get_messages_global, name="get-messages"),
    #path('api/private-contacts-preview/', views.private_contacts_with_preview, name='private-contacts-with-preview'),
    #path("private/<str:username>/", views.get_private_messages, name="private-messages"),
   # path("private/<str:username>/send/", views.send_private_message, name="send-private-message"),
    #path("report/", views.report_message, name="report-message"),
    
    # ==================== Exam Timetable ==================== #
    path("new-timetable/", tests.newtimetable_view, name="new_timetable"),
    path("examupload/", views.uploadExam_timetable, name="uploadexam_timetable"),
    path('exam-timetable/', views.exam_timetable, name='exam_timetable'),
    
   
    # ==================== Admin Panel ==================== #
    path("manage-users/", views.manage_users, name="manage_users"),
    path("usage/", views.home, name="usage"),
    path("traffic-data/", views.traffic_data, name="traffic-data"),
    path("delete-timetable/", views.delete_timetable, name="delete_timetable"),
    path("admin-auth/", views.admin_auth_view, name="admin_auth"),
    path('submit/', views.submit_entries, name='submit_entries'),
    # ==================== YouTube Integration ==================== #
    path("youtube/login/", youtube.youtube_login, name="youtube_login"),
    path("youtube/callback/", youtube.youtube_callback, name="youtube_callback"),
    path("youtube/videos/", youtube.youtube_videos, name="youtube_videos"),
]

from . import  mess


urlpatterns += [
    # Food management URLs
    path("mess/", mess.food_list_user, name="food_list_user"),
    path("mess-admin/", mess.food_admin, name="food_admin"),
    
    # Food API endpoints
    path("api/add-food/", mess.add_food, name="add_food"),
    path("api/edit-food/<int:food_id>/", mess.edit_food, name="edit_food"),
    path("api/delete-food/<int:pk>/", mess.delete_food, name="delete_food"),
    path("api/foods-list/", mess.api_foods_list, name="api_foods_list"),
    
    # Offers API endpoints
    path("api/offers/", mess.offers_api, name="offers_api"),
    path("api/offers-list/", mess.api_offers_list, name="api_offers_list"),
    path('api/add-offer/', mess.add_offer, name='add_offer'),
    path('api/delete-offer/<int:offer_id>/', mess.delete_offer, name='delete_offer'),
    path('api/edit-offer/<int:offer_id>/', mess.edit_offer, name='edit_offer'),
]
from . import chats

urlpatterns += [
 # ==================== Chat Dashboard ==================== #
    path('chat/', chats.chat_dashboard, name='chat-board'),
    
    # ==================== Room Management ==================== #
    path('api/chat/rooms/', chats.get_user_rooms, name='get_user_rooms'),
    path('api/chat/rooms/create/', chats.create_room, name='create_room'),
    path('api/chat/rooms/<uuid:room_id>/messages/', chats.get_messages, name='get_messages'),
    path('api/chat/rooms/<uuid:room_id>/send/', chats.send_message, name='send_message'),
    path('api/chat/rooms/<uuid:room_id>/stream/', chats.message_stream, name='message_stream'),
    
    # ==================== Message Management ==================== #
    path('api/chat/messages/<uuid:message_id>/react/', chats.react_to_message, name='react_to_message'),
    path('api/chat/messages/<uuid:message_id>/edit/', chats.edit_message, name='edit_message'),
    path('api/chat/messages/<uuid:message_id>/delete/', chats.delete_message, name='delete_message'),
    
    # ==================== User Management ==================== #
    path('api/chat/users/search/', chats.search_users, name='search_users'),
    path('api/chat/users/online/', chats.get_online_users, name='get_online_users'),
    path('api/chat/users/profile/', chats.get_user_profile, name='get_user_profile'),
    path('api/chat/users/profile/update/', chats.update_profile, name='update_profile'),
    
    # ==================== Friend System ==================== #
    path('api/chat/friends/request/', chats.send_friend_request, name='send_friend_request'),
    path('api/chat/friends/respond/', chats.respond_friend_request, name='respond_friend_request'),
    path('api/chat/friends/', chats.get_friends, name='get_friends'),
    
    # ==================== Notification System ==================== #
    path('api/chat/notifications/', chats.get_notifications, name='get_notifications'),
    path('api/chat/notifications/<int:notification_id>/read/', chats.mark_notification_read, name='mark_notification_read'),
    path('api/chat/notifications/read-all/', chats.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # ==================== Report System ==================== #
    path('api/chat/reports/submit/', chats.submit_report, name='submit_report'),
    path('api/chat/reports/', chats.get_user_reports, name='get_user_reports'),
    
    # ==================== System Stats ==================== #
    path('api/chat/stats/', chats.get_system_stats, name='get_system_stats'),
    
    # ==================== File Upload ==================== #
    path('api/chat/upload/', chats.upload_file, name='upload_file'),
    # ==================== Chat System ==================== #
    path("chat/", chats.chat_dashboard, name="chat-board"),  # Main chat page
    path('api/chat/login/', chats.api_login, name='api_login'),
    path('api/chat/logout/', chats.api_logout, name='api_logout'),
    
    # Chat Rooms
    path('api/chat/rooms/', chats.get_user_rooms, name='get_user_rooms'),
    path('api/chat/rooms/create/', chats.create_room, name='create_room'),
    path('api/chat/rooms/<uuid:room_id>/messages/', chats.get_messages, name='get_messages'),
    path('api/chat/rooms/<uuid:room_id>/send/', chats.send_message, name='send_message'),
    
    # Messages
    path('api/chat/messages/<uuid:message_id>/react/', chats.react_to_message, name='react_to_message'),
    path('api/chat/messages/<uuid:message_id>/edit/', chats.edit_message, name='edit_message'),
    path('api/chat/messages/<uuid:message_id>/delete/', chats.delete_message, name='delete_message'),
    
    # Users
    path('api/chat/users/search/', chats.search_users, name='search_users'),
    path('api/chat/users/online/', chats.get_online_users, name='get_online_users'),
    path('api/chat/users/profile/', chats.get_user_profile, name='get_user_profile'),
    path('api/chat/users/profile/update/', chats.update_profile, name='update_profile'),
    
    # Friends
    path('api/chat/friends/request/', chats.send_friend_request, name='send_friend_request'),
    path('api/chat/friends/respond/', chats.respond_friend_request, name='respond_friend_request'),
    path('api/chat/friends/', chats.get_friends, name='get_friends'),
    
    # Notifications
    path('api/chat/notifications/', chats.get_notifications, name='get_notifications'),
    path('api/chat/notifications/<int:notification_id>/read/', chats.mark_notification_read, name='mark_notification_read'),
    path('api/chat/notifications/read-all/', chats.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # Reports
    path('api/chat/reports/submit/', chats.submit_report, name='submit_report'),
    path('api/chat/reports/', chats.get_user_reports, name='get_user_reports'),
    
    # System
    path('api/chat/stats/', chats.get_system_stats, name='get_system_stats'),
    path('api/chat/upload/', chats.upload_file, name='upload_file'),
    path('api/chat/stream/<uuid:room_id>/', chats.message_stream, name='message_stream'),
    # ==================== Authentication ==================== #
    path('api/chat/login/', chats.api_login, name='api_login'),
    path('api/chat/logout/', chats.api_logout, name='api_logout'),
]

from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import religions

urlpatterns += [
    # Main page
    path('religion/', religions.religion_home, name='religion_home'),
    
    # Religion APIs
    path('api/religion/switch/<int:religion_id>/', religions.api_switch_religion, name='api_switch_religion'),
    path('api/religion/follow/<int:religion_id>/', religions.api_follow_religion, name='api_follow_religion'),
    path('api/religion/<int:religion_id>/stats/', religions.api_get_religion_stats, name='api_get_religion_stats'),
    path('api/religion/all/', religions.api_get_all_religions, name='api_get_all_religions'),
    
    # Post APIs
    path('api/posts/create/', religions.api_create_post, name='api_create_post'),
    path('api/posts/<int:post_id>/like/', religions.api_like_post, name='api_like_post'),
    path('api/posts/<int:post_id>/comment/', religions.api_add_comment, name='api_add_comment'),
    path('api/comments/<int:comment_id>/like/', religions.api_like_comment, name='api_like_comment'),
    path('api/posts/<int:religion_id>/', religions.api_get_posts, name='api_get_posts'),
    
    # Scripture APIs
    path('api/scriptures/create/', religions.api_create_scripture, name='api_create_scripture'),
    path('api/scriptures/<int:scripture_id>/', religions.api_get_scripture_detail, name='api_get_scripture_detail'),
    path('api/scriptures/<int:scripture_id>/like/', religions.api_like_scripture, name='api_like_scripture'),
    path('api/scriptures/religion/<int:religion_id>/', religions.api_get_scriptures, name='api_get_scriptures'),
    path('api/scriptures/all/', religions.api_get_all_scriptures, name='api_get_all_scriptures'),
    
    # Event APIs
    path('api/events/create/', religions.api_create_event, name='api_create_event'),
    path('api/events/<int:event_id>/attend/', religions.api_attend_event, name='api_attend_event'),
    path('api/events/religion/<int:religion_id>/', religions.api_get_events, name='api_get_events'),
    path('api/events/all/', religions.api_get_all_events, name='api_get_all_events'),
    
    # Daily Motivation APIs
    path('api/daily/<int:religion_id>/', religions.api_get_daily_motivation, name='api_get_daily_motivation'),
    path('api/daily/<int:religion_id>/history/', religions.api_get_daily_history, name='api_get_daily_history'),
    
    # For backward compatibility
    path('religion/', religions.religion_home, name='religion_panel'),
]
# campus_politics/urls.py
from django.urls import path
from . import politics
urlpatterns += [
    # Main page
    path('politics/', politics.campus_political_platform, name='politics_platform'),
    
    # API endpoints - all prefixed with politics/ to ensure uniqueness
    path('politics/api/posts/', politics.api_posts_politics, name='politics_api_posts'),
    path('politics/api/leaders/', politics.api_leaders_politics, name='politics_api_leaders'),
    path('politics/api/statistics/', politics.api_statistics_politics, name='politics_api_statistics'),
    path('politics/api/login/', politics.api_login_politics, name='politics_api_login'),
    path('politics/api/register/', politics.api_register_politics, name='politics_api_register'),
    path('politics/api/logout/', politics.api_logout_politics, name='politics_api_logout'),
    path('politics/api/user-info/', politics.api_user_info_politics, name='politics_api_user_info'),
    path('politics/api/posts/create/', politics.api_create_post_politics, name='politics_api_create_post'),
    path('politics/api/support/', politics.api_support_politics, name='politics_api_support'),
    path('politics/api/donate/', politics.api_donate_politics, name='politics_api_donate'),
    path('politics/api/comments/<int:post_id>/', politics.api_comments_politics, name='politics_api_comments'),
    path('politics/api/comments/<int:post_id>/add/', politics.api_add_comment_politics, name='politics_api_add_comment'),
    path('politics/api/leader-profile/update/', politics.api_update_leader_profile_politics, name='politics_api_update_leader_profile'),
    path('politics/api/check-auth/', politics.check_auth_ajax_politics, name='politics_check_auth'),
]

# urls.py - Updated URL configuration for hostel models
# hostels/urls.py
from django.urls import path
from . import hostels

urlpatterns += [
    # ===============================
    # MAIN VIEW
    # ===============================
    path('hostels/', hostels.main_view, name='hostels_main'),

    # ===============================
    # AUTHENTICATION API
    # ===============================
    path('hostels/api/login/', hostels.user_login, name='hostels_login'),
    path('hostels/api/register/', hostels.user_register, name='hostels_register'),
    path('hostels/api/logout/', hostels.user_logout, name='hostels_logout'),
    path('hostels/api/check-auth/', hostels.check_auth, name='check_auth'),
    path('hostels/api/session-info/', hostels.session_info, name='session_info'),
    path('hostels/api/refresh-session/', hostels.refresh_session, name='refresh_session'),
    path('hostels/api/csrf-token/', hostels.get_csrf_token, name='get_csrf_token'),
    
    # ===============================
    # ENHANCED AUTHENTICATION API
    # ===============================
    path('hostels/api/auth/check/', hostels.api_check_auth, name='api_check_auth'),
    path('hostels/api/auth/login/', hostels.api_login, name='api_login'),
    path('hostels/api/auth/logout/', hostels.api_logout, name='api_logout'),
    
    # ===============================
    # HOSTELS API (ORIGINAL)
    # ===============================
    path('hostels/api/hostels/', hostels.hostel_list, name='hostels_list'),
    path('hostels/api/hostels/create/', hostels.create_hostel, name='hostels_create'),
    path('hostels/api/hostels/my/', hostels.my_hostels, name='hostels_my'),
    path('hostels/api/hostels/<int:hostel_id>/', hostels.hostel_detail, name='hostels_detail'),
    path('hostels/api/hostels/update/<int:hostel_id>/', hostels.update_hostel, name='hostels_update'),
    
    # ===============================
    # HOSTELS API (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/hostels/', hostels.api_hostel_list, name='api_hostel_list'),
    path('hostels/api/v2/hostels/<int:hostel_id>/', hostels.api_hostel_detail, name='api_hostel_detail'),
    
    # ===============================
    # HOSTEL MEDIA (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/hostels/<int:hostel_id>/media/upload/', 
         hostels.api_upload_hostel_media, name='api_upload_hostel_media'),
    path('hostels/api/v2/hostels/media/<int:media_id>/delete/', 
         hostels.delete_hostel_media, name='delete_hostel_media'),
    
    # ===============================
    # ROOMS API (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/rooms/<int:room_id>/', 
         hostels.api_room_detail, name='api_room_detail'),
    path('hostels/api/v2/hostels/<int:hostel_id>/rooms/create/', 
         hostels.api_create_room, name='api_create_room'),
    path('hostels/api/v2/rooms/<int:room_id>/media/upload/', 
         hostels.api_upload_room_media, name='api_upload_room_media'),
    path('hostels/api/v2/rooms/<int:room_id>/update/', 
         hostels.api_update_room, name='api_update_room'),
    
    # ===============================
    # BOOKINGS API (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/rooms/<int:room_id>/book/', 
         hostels.api_create_booking, name='api_create_booking'),
    path('hostels/api/v2/bookings/', 
         hostels.api_get_bookings, name='api_get_bookings'),
    path('hostels/api/v2/bookings/<uuid:booking_id>/status/', 
         hostels.api_update_booking_status, name='api_update_booking_status'),
    path('hostels/api/v2/bookings/<uuid:booking_id>/payment/', 
         hostels.api_update_payment_status, name='api_update_payment_status'),
    
    # ===============================
    # MESSAGING API (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/bookings/<uuid:booking_id>/messages/', 
         hostels.api_get_messages, name='api_get_messages'),
    path('hostels/api/v2/bookings/<uuid:booking_id>/send/', 
         hostels.api_send_message, name='api_send_message'),
    
    # ===============================
    # REVIEWS API (ENHANCED/V2) - Fixed "rehostels" typo
    # ===============================
    path('hostels/api/v2/hostels/<int:hostel_id>/reviews/create/', 
         hostels.api_create_review, name='api_create_review'),
    path('hostels/api/v2/hostels/<int:hostel_id>/reviews/', 
         hostels.api_get_reviews, name='api_get_reviews'),

    # ===============================
    # NOTIFICATIONS API (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/notifications/', 
         hostels.api_get_notifications, name='api_get_notifications'),
    path('hostels/api/v2/notifications/mark-read/', 
         hostels.api_mark_notifications_read, name='api_mark_notifications_read'),
    
    # ===============================
    # LANDLORD DASHBOARD (ENHANCED/V2)
    # ===============================
    path('hostels/api/v2/landlord/dashboard/', 
         hostels.api_landlord_dashboard, name='api_landlord_dashboard'),
    
    # ===============================
    # USER PROFILE API
    # ===============================
    path('hostels/api/v2/profile/', 
         hostels.api_get_profile, name='api_get_profile'),
    path('hostels/api/v2/profile/update/', 
         hostels.api_update_profile, name='api_update_profile'),
    
    # ===============================
    # SEARCH & FILTERS API
    # ===============================
    path('hostels/api/v2/search/', 
         hostels.api_search_hostels, name='api_search_hostels'),
    
    # ===============================
    # SYSTEM STATS API
    # ===============================
    path('hostels/api/v2/stats/', 
         hostels.api_system_stats, name='api_system_stats'),
    
    # ===============================
    # FREE MAPPING SERVICES
    # ===============================
    path('hostels/free/map/', hostels.free_map_view, name='free_map_view'),
    
    # Free geocoding endpoints
    path('hostels/api/free/geocode/', hostels.api_free_geocode, name='api_free_geocode'),
    path('hostels/api/free/reverse-geocode/', hostels.api_free_reverse_geocode, name='api_free_reverse_geocode'),
    
    # Free routing endpoints
    path('hostels/api/free/calculate-route/', hostels.api_free_calculate_route, name='api_free_calculate_route'),
    
    # Free map data endpoints
    path('hostels/api/free/hostel-locations/', hostels.api_free_hostel_locations, name='api_free_hostel_locations'),
    path('hostels/api/free/nearby-hostels/', hostels.api_free_nearby_hostels, name='api_free_nearby_hostels'),
    path('hostels/api/free/landmarks/', hostels.api_free_landmarks, name='api_free_landmarks'),
    path('hostels/api/free/map-tiles/', hostels.api_free_map_tiles, name='api_free_map_tiles'),
    
    # User location management
    path('hostels/api/free/user-location/', hostels.api_user_location, name='api_user_location'),
    path('hostels/api/free/save-location/', hostels.api_save_user_location, name='api_save_user_location'),
    path('hostels/api/free/saved-locations/', hostels.api_user_saved_locations, name='api_user_saved_locations'),
    
    # Route management
    path('hostels/api/free/hostels/<int:hostel_id>/routes/', hostels.api_hostel_routes, name='api_hostel_routes'),
    path('hostels/api/free/save-route/', hostels.api_save_route, name='api_save_route'),
    
    # Batch operations (admin)
    path('hostels/api/free/batch-geocode/', hostels.api_batch_geocode_hostels, name='api_batch_geocode_hostels'),
    
    # Statistics
    path('hostels/api/free/map-statistics/', hostels.api_map_statistics, name='api_map_statistics'),

    # ===============================
    # STATIC FILES (For manifest.json and other static assets)
    # ===============================
    path('hostels/manifest.json', hostels.manifest_json, name='manifest_json'),
    path('hostels/service-worker.js', hostels.service_worker, name='service_worker'),
]
# urls.py
from django.urls import path
from . import marketplace

urlpatterns += [
    # Single page route - serves only the HTML
    path('marketplace/', marketplace.MarketplaceHomeView.as_view(), name='marketplace_home'),
    
    # API endpoints
    path('marketplace/api/home/', marketplace.MarketplaceHomeAPI.as_view(), name='marketplace_api_home'),
    path('marketplace/api/products/', marketplace.MarketplaceProductListAPI.as_view(), name='marketplace_api_products'),
    path('marketplace/api/products/<uuid:pk>/', marketplace.MarketplaceProductDetailAPI.as_view(), name='marketplace_api_product_detail'),
    path('marketplace/api/categories/', marketplace.MarketplaceCategoryListAPI.as_view(), name='marketplace_api_categories'),
    path('marketplace/api/category/<slug:slug>/', marketplace.MarketplaceCategoryProductsAPI.as_view(), name='marketplace_api_category_products'),
    
    # Auth APIs
    path('marketplace/api/login/', marketplace.MarketplaceLoginAPI.as_view(), name='marketplace_api_login'),
    path('marketplace/api/register/', marketplace.MarketplaceRegisterAPI.as_view(), name='marketplace_api_register'),
    path('marketplace/api/logout/', marketplace.MarketplaceLogoutAPI.as_view(), name='marketplace_api_logout'),
    path('marketplace/api/auth/status/', marketplace.MarketplaceAuthStatusAPI.as_view(), name='marketplace_api_auth_status'),
    
    # Dashboard and profile APIs
    path('marketplace/api/dashboard/', marketplace.MarketplaceDashboardAPI.as_view(), name='marketplace_api_dashboard'),
    path('marketplace/api/profile/', marketplace.MarketplaceProfileAPI.as_view(), name='marketplace_api_profile'),
    path('marketplace/api/profile/update/', marketplace.MarketplaceProfileAPI.as_view(), name='marketplace_api_profile_update'),
    path('marketplace/api/my-products/', marketplace.MarketplaceMyProductsAPI.as_view(), name='marketplace_api_my_products'),
    path('marketplace/api/my-orders/', marketplace.MarketplaceMyOrdersAPI.as_view(), name='marketplace_api_my_orders'),
    
    # Message APIs
    path('marketplace/api/messages/', marketplace.MarketplaceMessagesAPI.as_view(), name='marketplace_api_messages'),
    path('marketplace/api/messages/conversation/<int:user_id>/', marketplace.MarketplaceConversationAPI.as_view(), name='marketplace_api_conversation'),
    path('marketplace/api/messages/conversation/<int:user_id>/read/', marketplace.MarketplaceMarkConversationReadAPI.as_view(), name='marketplace_api_mark_read'),
    path('marketplace/api/messages/send/', marketplace.MarketplaceSendMessageAPI.as_view(), name='marketplace_api_send_message'),
    path('marketplace/api/messages/recent/', marketplace.MarketplaceRecentMessagesAPI.as_view(), name='marketplace_api_recent_messages'),
    path('marketplace/api/messages/unread-count/', marketplace.MarketplaceUnreadMessageCountAPI.as_view(), name='marketplace_api_unread_count'),
    
    # Product creation API
    path('marketplace/api/products/create/', marketplace.MarketplaceProductCreateAPI.as_view(), name='marketplace_api_product_create'),

]
# urls.py
from django.urls import path
from . import admin_panel as admin_panel_views

urlpatterns += [
    # Admin Panel Main Page
    path("dravtech_admin_panel/", admin_panel_views.admin_panel, name="admin_panel"),
    
    # AJAX Data Endpoints for DataTables
    path("dravtech/admin/users/data/", admin_panel_views.get_users_data, name="get_users_data"),
    path("dravtech/admin/religions/data/", admin_panel_views.get_religions_data, name="get_religions_data"),
    path("dravtech/admin/politics/data/", admin_panel_views.get_politics_data, name="get_politics_data"),
    path("dravtech/admin/music/data/", admin_panel_views.get_music_data, name="get_music_data"),
    path("dravtech/admin/ads/data/", admin_panel_views.get_ads_data, name="get_ads_data"),
    path("dravtech/admin/news/data/", admin_panel_views.get_news_data, name="get_news_data"),
    path("dravtech/admin/memos/data/", admin_panel_views.get_memos_data, name="get_memos_data"),
    path("dravtech/admin/reels/data/", admin_panel_views.get_reels_data, name="get_reels_data"),
    path("dravtech/admin/hostels/data/", admin_panel_views.get_hostels_data, name="get_hostels_data"),
    path("dravtech/admin/posts/data/", admin_panel_views.get_posts_data, name="get_posts_data"),
    path("dravtech/admin/events/data/", admin_panel_views.get_events_data, name="get_events_data"),
    path("dravtech/admin/marketplace/products/data/", admin_panel_views.get_marketplace_products_data, name="get_marketplace_products_data"),
    path("dravtech/admin/bookings/data/", admin_panel_views.get_bookings_data, name="get_bookings_data"),
    
    # CRUD Operations
    path("dravtech/admin/user/manage/<int:user_id>/", admin_panel_views.manage_user, name="manage_user"),
    path("dravtech/admin/user/manage/", admin_panel_views.manage_user, name="add_user"),
    path("dravtech/admin/religion/manage/<int:item_id>/", admin_panel_views.manage_religion, name="manage_religion"),
    path("dravtech/admin/religion/manage/", admin_panel_views.manage_religion, name="add_religion"),
    path("dravtech/admin/music/manage/<int:item_id>/", admin_panel_views.manage_music, name="manage_music"),
    path("dravtech/admin/music/manage/", admin_panel_views.manage_music, name="add_music"),
    path("dravtech/admin/politics/manage/<int:item_id>/", admin_panel_views.manage_politics, name="manage_politics"),
    path("dravtech/admin/politics/manage/", admin_panel_views.manage_politics, name="add_politics"),
    path("dravtech/admin/ad/manage/<int:item_id>/", admin_panel_views.manage_ad, name="manage_ad"),
    path("dravtech/admin/ad/manage/", admin_panel_views.manage_ad, name="add_ad"),
    path("dravtech/admin/news/manage/<int:item_id>/", admin_panel_views.manage_news, name="manage_news"),
    path("dravtech/admin/news/manage/", admin_panel_views.manage_news, name="add_news"),
    path("dravtech/admin/memo/manage/<int:item_id>/", admin_panel_views.manage_memo, name="manage_memo"),
    path("dravtech/admin/memo/manage/", admin_panel_views.manage_memo, name="add_memo"),
    path("dravtech/admin/reel/manage/<int:item_id>/", admin_panel_views.manage_reel, name="manage_reel"),
    path("dravtech/admin/reel/manage/", admin_panel_views.manage_reel, name="add_reel"),
    path("dravtech/admin/hostel/manage/<int:item_id>/", admin_panel_views.manage_hostel, name="manage_hostel"),
    path("dravtech/admin/hostel/manage/", admin_panel_views.manage_hostel, name="add_hostel"),
    path("dravtech/admin/event/manage/<int:item_id>/", admin_panel_views.manage_event, name="manage_event"),
    path("dravtech/admin/event/manage/", admin_panel_views.manage_event, name="add_event"),
    path("dravtech/admin/marketplace/product/manage/<uuid:item_id>/", admin_panel_views.manage_marketplace_product, name="manage_marketplace_product"),
    path("dravtech/admin/marketplace/product/manage/", admin_panel_views.manage_marketplace_product, name="add_marketplace_product"),
    
    # Delete operations
    path("dravtech/admin/user/delete/<int:user_id>/", admin_panel_views.delete_user, name="delete_user"),
    path("dravtech/admin/religion/delete/<int:item_id>/", admin_panel_views.delete_religion, name="delete_religion"),
    path("dravtech/admin/politics/delete/<int:item_id>/", admin_panel_views.delete_politics, name="delete_politics"),
    path("dravtech/admin/music/delete/<int:item_id>/", admin_panel_views.delete_music, name="delete_music"),
    path("dravtech/admin/ad/delete/<int:item_id>/", admin_panel_views.delete_ad, name="delete_ad"),
    path("dravtech/admin/news/delete/<int:item_id>/", admin_panel_views.delete_news, name="delete_news"),
    path("dravtech/admin/memo/delete/<int:item_id>/", admin_panel_views.delete_memo, name="delete_memo"),
    path("dravtech/admin/reel/delete/<int:item_id>/", admin_panel_views.delete_reel, name="delete_reel"),
    path("dravtech/admin/hostel/delete/<int:item_id>/", admin_panel_views.delete_hostel, name="delete_hostel"),
    path("dravtech/admin/post/delete/<int:item_id>/", admin_panel_views.delete_post, name="delete_post"),
    path("dravtech/admin/event/delete/<int:item_id>/", admin_panel_views.delete_event, name="delete_event"),
    path("dravtech/admin/marketplace/product/delete/<uuid:item_id>/", admin_panel_views.delete_marketplace_product, name="delete_marketplace_product"),
    
    # Detail views
    path("dravtech/admin/view/<str:model_type>/<str:item_id>/", admin_panel_views.view_item_details, name="view_item_details"),
    
    # Bulk operations
    path("dravtech/admin/bulk-delete/", admin_panel_views.bulk_delete, name="bulk_delete"),
    
    # Dashboard stats
    path("dravtech/admin/dashboard-stats/", admin_panel_views.admin_dashboard_stats, name="admin_dashboard_stats"),
    
    # Export operations
    path("dravtech/admin/export/<str:model_type>/", admin_panel_views.export_data, name="export_data"),
    
    # System maintenance
    path("dravtech/admin/system-maintenance/", admin_panel_views.system_maintenance, name="system_maintenance"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)



from django.conf.urls import handler400, handler403, handler404, handler500
from . import views  


handler400 = 'AjiraApp.views.custom_error_400'
handler403 = 'AjiraApp.views.custom_error_403'
handler404 = 'AjiraApp.views.custom_error_404'
handler500 = 'AjiraApp.views.custom_error_500'