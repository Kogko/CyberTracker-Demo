"""
Cyber Tracker REST API Views
Converts all Django template views → DRF API endpoints
"""
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout
from django.db.models import Count, Q
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView

from news.models import (
    Article, ArticleGroup, Review, Source, System, UsageLog,
)
from news.views import compute_risk_score, get_risk_level, build_ai_summary
from news.api.serializers import (
    ArticleDetailSerializer,
    ArticleGroupSerializer,
    ArticleListSerializer,
    ReviewSerializer,
    SourceSerializer,
    SystemSerializer,
    UsageLogSerializer,
    UserSerializer,
)


# ── Auth ──────────────────────────────────────────────────
class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return Response({
                "success": True,
                "user": UserSerializer(user).data,
            })
        return Response(
            {"success": False, "error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"success": True})


# ── Dashboard ─────────────────────────────────────────────
class DashboardView(APIView):
    """Aggregated dashboard data — mirrors the old dashboard() view."""

    def get(self, request):
        total_articles = Article.objects.count()
        total_sources = Source.objects.count()
        total_systems = System.objects.count()

        pending_count = Review.objects.filter(status=Review.STATUS_PENDING).count()
        in_progress_count = Review.objects.filter(status=Review.STATUS_IN_PROGRESS).count()
        done_count = Review.objects.filter(status=Review.STATUS_DONE).count()
        plant_related_count = Review.objects.filter(is_related_to_plant=True).count()

        severity_buckets = {
            "critical": Article.objects.filter(gemini_risk_level__iexact="critical").count(),
            "high": Article.objects.filter(gemini_risk_level__iexact="high").count(),
            "medium": Article.objects.filter(gemini_risk_level__iexact="medium").count(),
            "low": Article.objects.filter(gemini_risk_level__iexact="low").count(),
        }

        # Weekly / Monthly
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        last_week_start = week_start - timedelta(days=7)
        month_start = today.replace(day=1)

        this_week_qs = Article.objects.filter(
            Q(published_at__date__gte=week_start)
            | Q(published_at__isnull=True, created_at__date__gte=week_start)
        )
        last_week_qs = Article.objects.filter(
            Q(published_at__date__gte=last_week_start, published_at__date__lt=week_start)
            | Q(published_at__isnull=True, created_at__date__gte=last_week_start, created_at__date__lt=week_start)
        )
        this_month_qs = Article.objects.filter(
            Q(published_at__date__gte=month_start)
            | Q(published_at__isnull=True, created_at__date__gte=month_start)
        )

        this_week_count = this_week_qs.count()
        last_week_count = last_week_qs.count()
        this_month_count = this_month_qs.count()

        if last_week_count > 0:
            week_change_pct = int(((this_week_count - last_week_count) / last_week_count) * 100)
        else:
            week_change_pct = 100 if this_week_count > 0 else 0

        plant_this_week = Review.objects.filter(
            is_related_to_plant=True,
            article__published_at__date__gte=week_start,
        ).count()

        critical_high_this_week = this_week_qs.filter(
            Q(gemini_risk_level__iexact="critical") | Q(gemini_risk_level__iexact="high")
        ).count()

        # Source breakdown this week
        source_weekly = list(
            this_week_qs.values("source__name")
            .annotate(count=Count("id"))
            .order_by("-count")[:5]
        )

        # Category breakdown this week
        category_labels = dict(Article.CATEGORY_CHOICES)
        cat_weekly_raw = (
            this_week_qs.exclude(category="unknown")
            .values("category")
            .annotate(count=Count("id"))
            .order_by("-count")[:5]
        )
        category_weekly = [
            {"key": c["category"], "label": category_labels.get(c["category"], c["category"]), "count": c["count"]}
            for c in cat_weekly_raw
        ]

        # Trend (30 days)
        end_date = today
        days = [end_date - timedelta(days=offset) for offset in range(29, -1, -1)]
        counts = (
            Article.objects.annotate(day=TruncDate(Coalesce("published_at", "created_at")))
            .values("day")
            .annotate(count=Count("id"))
        )
        count_map = {row["day"]: row["count"] for row in counts if row["day"]}
        max_count = max(count_map.values(), default=0)
        trend_days = []
        for idx, day in enumerate(days):
            count = count_map.get(day, 0)
            pct = int((count / max_count) * 100) if max_count else 0
            if count > 0 and pct < 10:
                pct = 10
            trend_days.append({
                "label": day.strftime("%b %d"),
                "date": day.isoformat(),
                "count": count,
                "percent": pct,
            })

        # Severity donut
        total_sev = sum(severity_buckets.values()) or 1
        severity_chart = {
            "critical_pct": int((severity_buckets["critical"] / total_sev) * 100),
            "high_pct": int((severity_buckets["high"] / total_sev) * 100),
            "medium_pct": int((severity_buckets["medium"] / total_sev) * 100),
        }
        severity_chart["low_pct"] = max(
            0, 100 - severity_chart["critical_pct"] - severity_chart["high_pct"] - severity_chart["medium_pct"]
        )

        # Top risk articles
        all_articles = Article.objects.select_related("source").all()
        scored = []
        for a in all_articles:
            score = compute_risk_score(a)
            a.risk_score = score
            a.risk_level = get_risk_level(score)
            scored.append(a)
        scored.sort(key=lambda x: x.risk_score, reverse=True)
        top_risk = ArticleListSerializer(scored[:10], many=True).data

        # Queue articles
        queue_qs = (
            Article.objects.select_related("source")
            .filter(
                Q(review__isnull=True) | Q(review__status=Review.STATUS_PENDING)
            )
            .order_by("-published_at", "-created_at")[:5]
        )
        queue_articles = ArticleListSerializer(queue_qs, many=True).data

        # Recent reviews
        recent_reviews = ReviewSerializer(
            Review.objects.select_related("article").order_by("-updated_at")[:5],
            many=True,
        ).data

        # Recent usage logs
        recent_logs = UsageLogSerializer(
            UsageLog.objects.order_by("-created_at")[:5],
            many=True,
        ).data

        # AI summary
        ai_summary = build_ai_summary({
            "total_articles": total_articles,
            "severity_buckets": severity_buckets,
            "pending_count": pending_count,
            "plant_related_count": plant_related_count,
        })

        return Response({
            "total_articles": total_articles,
            "total_sources": total_sources,
            "total_systems": total_systems,
            "pending_count": pending_count,
            "in_progress_count": in_progress_count,
            "done_count": done_count,
            "plant_related_count": plant_related_count,
            "severity_buckets": severity_buckets,
            "severity_chart": severity_chart,
            # Weekly/monthly
            "this_week_count": this_week_count,
            "last_week_count": last_week_count,
            "this_month_count": this_month_count,
            "week_change_pct": week_change_pct,
            "week_start": week_start.isoformat(),
            "month_start": month_start.isoformat(),
            "plant_this_week": plant_this_week,
            "critical_high_this_week": critical_high_this_week,
            # Charts
            "trend_days": trend_days,
            "source_weekly": source_weekly,
            "category_weekly": category_weekly,
            # Lists
            "top_risk_articles": top_risk,
            "queue_articles": queue_articles,
            "recent_reviews": recent_reviews,
            "recent_logs": recent_logs,
            "ai_summary": ai_summary,
        })


# ── Articles ──────────────────────────────────────────────
class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """Article list (GET) and detail (GET /{id}/)."""

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ArticleDetailSerializer
        return ArticleListSerializer

    def get_queryset(self):
        qs = (
            Article.objects.select_related("source")
            .prefetch_related("systems", "review", "groups")
            .order_by("-published_at", "-created_at")
        )
        # Only exclude done articles from list view, UNLESS status=done is requested
        status_filter = self.request.query_params.get("status")
        if self.action == "list":
            if status_filter == "done":
                qs = qs.filter(review__status=Review.STATUS_DONE)
            else:
                qs = qs.exclude(review__status=Review.STATUS_DONE)

        # Search
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(cve_id__icontains=q))

        # Risk filter
        risk = self.request.query_params.get("risk")
        if risk:
            qs = qs.filter(gemini_risk_level__iexact=risk)

        # Source filter
        source_slug = self.request.query_params.get("source")
        if source_slug:
            qs = qs.filter(source__slug=source_slug)

        # Group filter
        group_id = self.request.query_params.get("group")
        if group_id:
            qs = qs.filter(groups__id=group_id)

        return qs

    @action(detail=True, methods=["post"])
    def toggle_group(self, request, pk=None):
        """Add or remove article from a group."""
        article = self.get_object()
        group_id = request.data.get("group_id")
        try:
            group = ArticleGroup.objects.get(pk=group_id)
        except ArticleGroup.DoesNotExist:
            return Response({"error": "Group not found"}, status=404)

        if group in article.groups.all():
            article.groups.remove(group)
            return Response({"action": "removed", "group": ArticleGroupSerializer(group).data})
        else:
            article.groups.add(group)
            return Response({"action": "added", "group": ArticleGroupSerializer(group).data})


# ── Review Queue ──────────────────────────────────────────
class ReviewQueueViewSet(viewsets.GenericViewSet):
    serializer_class = ArticleListSerializer

    def list(self, request):
        qs = (
            Article.objects.select_related("source")
            .prefetch_related("review")
            .filter(
                Q(review__isnull=True)
                | Q(review__status__in=[Review.STATUS_PENDING, Review.STATUS_IN_PROGRESS])
            )
            .order_by("-published_at", "-created_at")
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


# ── Review CRUD ───────────────────────────────────────────
class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    queryset = Review.objects.select_related("article").order_by("-updated_at")

    def perform_update(self, serializer):
        review = serializer.save()
        UsageLog.objects.create(
            action=UsageLog.ACTION_REVIEW_SAVED,
            user_name=self.request.user.username if self.request.user.is_authenticated else "",
            detail=f"Review for: {review.article.title[:80]}",
        )


# ── ArticleGroup CRUD ─────────────────────────────────────
class ArticleGroupViewSet(viewsets.ModelViewSet):
    serializer_class = ArticleGroupSerializer

    def get_queryset(self):
        return ArticleGroup.objects.annotate(
            article_count=Count("articles")
        ).order_by("name")


# ── System CRUD ───────────────────────────────────────────
class SystemViewSet(viewsets.ModelViewSet):
    serializer_class = SystemSerializer

    def get_queryset(self):
        return System.objects.annotate(
            article_count=Count("article")
        ).order_by("name")


# ── Source (read-only) ────────────────────────────────────
class SourceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SourceSerializer

    def get_queryset(self):
        return Source.objects.annotate(
            article_count=Count("articles")
        ).order_by("name")


# ── Fetch feeds ───────────────────────────────────────────
class FetchFeedsView(APIView):
    def post(self, request):
        from django.core.management import call_command
        try:
            call_command("fetch_all")
            return Response({"success": True, "message": "Feeds fetched successfully"})
        except Exception as e:
            return Response({"success": False, "error": str(e)}, status=500)


# ── Export reviews CSV ────────────────────────────────────
class ExportReviewsView(APIView):
    def get(self, request):
        import csv
        from django.http import HttpResponse

        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")

        qs = Review.objects.select_related("article", "article__source").order_by("-updated_at")

        if start_str:
            qs = qs.filter(updated_at__date__gte=start_str)
        if end_str:
            qs = qs.filter(updated_at__date__lte=end_str)

        response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
        response["Content-Disposition"] = 'attachment; filename="reviews_export.csv"'
        response.write("\ufeff")  # BOM for Excel

        writer = csv.writer(response)
        writer.writerow([
            "Article Title", "Source", "Severity", "CVE",
            "Review Status", "Reviewer", "Action Note",
            "Related to Plant", "Updated At",
        ])

        for r in qs:
            writer.writerow([
                r.article.title,
                r.article.source.name if r.article.source else "",
                r.article.severity or "",
                r.article.cve_id or "",
                r.get_status_display(),
                r.reviewer_name,
                r.action_note,
                "Yes" if r.is_related_to_plant else "No",
                r.updated_at.strftime("%Y-%m-%d %H:%M"),
            ])

        UsageLog.objects.create(
            action=UsageLog.ACTION_EXPORT_REVIEWS,
            user_name=request.user.username if request.user.is_authenticated else "",
            detail=f"Exported {qs.count()} reviews",
        )

        return response
