from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.VibelyLoginView.as_view(), name="login"),
    path("logout/", views.VibelyLogoutView.as_view(), name="logout"),
    path("explore/", views.explore, name="explore"),
    path("settings/profile/", views.edit_profile, name="edit_profile"),
    path("u/<str:username>/", views.profile, name="profile"),
    path("u/<str:username>/follow/", views.follow, name="follow"),
    path("u/<str:username>/followers/", views.connections, {"kind": "followers"}, name="followers"),
    path("u/<str:username>/following/", views.connections, {"kind": "following"}, name="following"),
]
