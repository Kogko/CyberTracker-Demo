"""
Cyber Tracker API URL Configuration
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from . import views

router = DefaultRouter()
router.register(r"articles", views.ArticleViewSet, basename="article")
router.register(r"reviews/queue", views.ReviewQueueViewSet, basename="review-queue")
router.register(r"reviews", views.ReviewViewSet, basename="review")
router.register(r"groups", views.ArticleGroupViewSet, basename="group")
router.register(r"systems", views.SystemViewSet, basename="system")
router.register(r"sources", views.SourceViewSet, basename="source")

urlpatterns = [
    # Auth
    path("auth/login/", views.LoginView.as_view(), name="api-login"),
    path("auth/logout/", views.LogoutView.as_view(), name="api-logout"),

    # Dashboard
    path("dashboard/", views.DashboardView.as_view(), name="api-dashboard"),

    # Feeds
    path("feeds/fetch/", views.FetchFeedsView.as_view(), name="api-fetch-feeds"),

    # Export
    path("export/reviews/", views.ExportReviewsView.as_view(), name="api-export-reviews"),

    # Swagger / OpenAPI
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),

    # Router (articles, reviews, groups, systems, sources)
    path("", include(router.urls)),
]
