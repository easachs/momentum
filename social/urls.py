from django.urls import path, re_path

from . import views

app_name = "social"

urlpatterns = [
    path("friends/", views.friends_list, name="friends_list"),
    path("leaderboard/", views.LeaderboardView.as_view(), name="leaderboard"),
    path("friend-request/<str:username>/", views.send_friend_request, name="send_friend_request"),
    re_path(
        r"^handle-request/(?P<friendship_id>\d+)/(?P<action>accept|decline)/$",
        views.handle_friend_request,
        name="handle_friend_request",
    ),
    path("unfriend/<int:friendship_id>/", views.unfriend, name="unfriend"),
    # Matches any single word, so it has to come last here and in momentum/urls.py.
    path("<str:username>/", views.DashboardView.as_view(), name="dashboard"),
]
