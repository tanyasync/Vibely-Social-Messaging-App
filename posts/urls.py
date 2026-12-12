from django.urls import path

from . import views

app_name = "posts"

urlpatterns = [
    path("feed/", views.feed, name="feed"),
    path("posts/new/", views.create_post, name="create"),
    path("posts/<int:pk>/", views.post_detail, name="detail"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit"),
    path("posts/<int:pk>/delete/", views.delete_post, name="delete"),
    path("posts/<int:pk>/like/", views.like_post, name="like"),
    path("comments/<int:pk>/delete/", views.delete_comment, name="delete_comment"),
]
