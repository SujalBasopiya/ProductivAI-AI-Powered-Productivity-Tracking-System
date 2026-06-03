# chatbot/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("", views.chat_page, name="chat_page"),
    path("api/health/", views.check_ollama, name="check_ollama"),
    path("api/sessions/", views.list_sessions, name="list_sessions"),
    path("api/sessions/new/", views.new_session, name="new_session"),
    path("api/sessions/<uuid:session_id>/", views.get_history, name="get_history"),
    path("api/sessions/<uuid:session_id>/message/", views.send_message, name="send_message"),
]

# ─────────────────────────────────────────────
# Main urls.py mein add karo:
# ─────────────────────────────────────────────
# from django.urls import path, include
# urlpatterns = [
#     path("admin/", admin.site.urls),
#     path("chat/", include("chatbot.urls")),
# ]
