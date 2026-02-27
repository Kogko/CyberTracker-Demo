from rest_framework import serializers
from django.contrib.auth.models import User

from news.models import (
    Article, ArticleGroup, Review, Source, System, UsageLog, UserProfile,
)


# ── Source ──
class SourceSerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Source
        fields = ["id", "name", "slug", "url", "source_type", "article_count"]


# ── System ──
class SystemSerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = System
        fields = ["id", "name", "description", "article_count"]


# ── ArticleGroup ──
class ArticleGroupSerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ArticleGroup
        fields = ["id", "name", "color", "description", "article_count", "created_at"]


# ── Review (nested) ──
class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = [
            "id", "status", "reviewer_name", "action_note",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


# ── Article (List – lightweight) ──
class ArticleListSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    source_slug = serializers.CharField(source="source.slug", read_only=True)
    review_status = serializers.SerializerMethodField()
    risk_level = serializers.CharField(read_only=True, default="")
    risk_score = serializers.IntegerField(read_only=True, default=0)
    groups = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = [
            "id", "title", "url", "summary",
            "severity", "cve_id", "category",
            "risk_level", "risk_score",
            "source_name", "source_slug",
            "review_status",
            "groups",
            "published_at", "created_at",
        ]

    def get_review_status(self, obj):
        review = getattr(obj, "review", None)
        if review is None:
            try:
                review = obj.review
            except Review.DoesNotExist:
                return None
        return review.status if review else None

    def get_groups(self, obj):
        return [{"id": g.id, "name": g.name, "color": g.color} for g in obj.groups.all()]


# ── Article (Detail – full) ──
class ArticleDetailSerializer(serializers.ModelSerializer):
    source = SourceSerializer(read_only=True)
    review = ReviewSerializer(read_only=True)
    systems = SystemSerializer(many=True, read_only=True)
    groups = ArticleGroupSerializer(many=True, read_only=True)
    risk_level = serializers.CharField(read_only=True, default="")
    risk_score = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Article
        fields = [
            "id", "title", "url", "summary", "content",
            "severity", "cve_id", "cvss_score", "category",
            "affected_products", "risk_level", "risk_score",
            "ai_analysis",
            "source", "systems", "groups", "review",
            "published_at", "created_at",
        ]


# ── UsageLog ──
class UsageLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageLog
        fields = ["id", "action", "user_name", "detail", "created_at"]


# ── User (for auth response) ──
class UserSerializer(serializers.ModelSerializer):
    department = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "department"]

    def get_department(self, obj):
        try:
            return obj.profile.department
        except (UserProfile.DoesNotExist, AttributeError):
            return ""
