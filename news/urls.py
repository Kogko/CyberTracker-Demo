from django.urls import path

from . import views


app_name = "news"


urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("api/auth/login/", views.api_login, name="api_login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("dashboard/", views.dashboard, name="dashboard_page"),
    path("articles/", views.article_list, name="article_list"),
    path("queue/", views.review_queue, name="review_queue"),
    path("articles/<int:pk>/", views.article_detail, name="article_detail"),
    path("articles/<int:pk>/systems/<int:system_id>/delete/", views.delete_system, name="delete_system"),
    path("articles/<int:pk>/toggle-group/", views.article_toggle_group, name="article_toggle_group"),
    path("fetch/", views.fetch_feeds_view, name="fetch_feeds"),
    path("export/reviews/", views.export_reviews_csv, name="export_reviews"),
    # Group management
    path("groups/", views.group_list, name="group_list"),
    path("groups/create/", views.group_create, name="group_create"),
    path("groups/<int:pk>/edit/", views.group_edit, name="group_edit"),
    path("groups/<int:pk>/delete/", views.group_delete, name="group_delete"),
    # System management
    path("systems/", views.system_list, name="system_list"),
    path("systems/create/", views.system_create, name="system_create"),
    path("systems/<int:pk>/edit/", views.system_edit, name="system_edit"),
    path("systems/<int:pk>/delete/", views.system_delete, name="system_delete"),
]
