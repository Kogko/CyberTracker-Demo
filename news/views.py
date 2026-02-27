from datetime import datetime, timedelta
import csv
import json
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.http import HttpResponse, JsonResponse
from django.db.models import Count, Q
from django.db.models.functions import Coalesce, TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .forms import ReviewForm, ADLoginForm
from .auth_service import authenticate_local_admin, authenticate_with_ad_api_result
from .jwt_utils import create_access_token
from .models import Article, ArticleGroup, Review, Source, System, UsageLog


def login_view(request):
    if request.user.is_authenticated:
        return redirect('news:dashboard')
    form = ADLoginForm()
    return render(request, 'news/login.html', {'form': form})


def api_login(request):
    if request.method != "POST":
        return JsonResponse({"detail": "method_not_allowed"}, status=405)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except ValueError:
        return JsonResponse({"detail": "invalid_json"}, status=400)

    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    if not username or not password:
        return JsonResponse({"detail": "missing_credentials"}, status=400)

    user = authenticate_local_admin(username, password)
    if user is None:
        user, detail = authenticate_with_ad_api_result(username, password)
    else:
        detail = {"detail": "ok"}
    if user is None:
        status = 401
        if detail.get("detail") == "forbidden":
            status = 403
        return JsonResponse(detail, status=status)
    if not (user.is_staff or user.is_superuser):
        return JsonResponse({"detail": "forbidden"}, status=403)

    # Create Django session (so @login_required works even after JWT expires)
    from django.contrib.auth import login as auth_login
    auth_login(request, user, backend="django.contrib.auth.backends.ModelBackend")

    token = create_access_token(user)
    response = JsonResponse(
        {
            "access_token": token,
            "user": {
                "id": user.pk,
                "username": user.get_username(),
                "role": "admin",
            },
        }
    )
    response.set_cookie("access_token", token, httponly=True, samesite="Lax")
    return response


@login_required
def logout_view(request):
    logout(request)
    response = redirect('news:login')
    response["Location"] = f"{response['Location']}?logout=1"
    response.delete_cookie("access_token")
    messages.success(request, 'ออกจากระบบเรียบร้อย')
    return response


def build_ai_summary(stats: dict) -> str:
    total_articles = stats.get("total_articles", 0)
    pending_count = stats.get("pending_count", 0)
    plant_related_count = stats.get("plant_related_count", 0)
    severity = stats.get("severity_buckets", {})
    critical = severity.get("critical", 0)
    high = severity.get("high", 0)

    parts: list[str] = []
    if total_articles:
        parts.append(f"พบข่าวทั้งหมด {total_articles} รายการ")
    if critical or high:
        high_risk_total = critical + high
        parts.append(f"มีข่าวความเสี่ยงสูงและวิกฤต {high_risk_total} รายการ")
    if pending_count:
        parts.append(f"ยังรอการรีวิว {pending_count} รายการ ควรจัดลำดับความสำคัญ")
    if plant_related_count:
        parts.append(f"เกี่ยวข้องกับโรงงาน {plant_related_count} รายการ ให้ทีม OT พิจารณา")

    if not parts:
        return "AI Insight: ยังไม่มีข้อมูลเพียงพอให้สรุปแนวโน้ม"

    return "AI Insight: " + " และ ".join(parts)


def compute_risk_score(article: Article) -> int:
    score = 0
    sev = (article.gemini_risk_level or "").lower()
    if "critical" in sev:
        score += 90
    elif "high" in sev:
        score += 70
    elif "medium" in sev:
        score += 50
    elif "low" in sev:
        score += 30
    else:
        score += 20

    text = f"{article.title} {article.summary or ''}".lower()
    high_keywords = [
        "ransomware",
        "zero-day",
        "zero day",
        "0day",
        "remote code execution",
        "rce",
    ]
    medium_keywords = [
        "privilege escalation",
        "privilege-escalation",
        "privesc",
        "credential theft",
        "password stealing",
        "data breach",
    ]
    if any(k in text for k in high_keywords):
        score += 20
    if any(k in text for k in medium_keywords):
        score += 10

    category = article.category
    if category in {
        Article.CATEGORY_WINDOWS,
        Article.CATEGORY_SERVER,
        Article.CATEGORY_MICROSOFT,
    }:
        score += 10

    if article.cve_id:
        score += 10

    now = timezone.now()
    if article.published_at:
        delta = now - article.published_at
        if delta <= timedelta(days=7):
            score += 15
        elif delta <= timedelta(days=30):
            score += 8

    try:
        review = article.review
        if review.is_related_to_plant:
            score += 20
        if review.status == Review.STATUS_PENDING:
            score += 10
    except Review.DoesNotExist:
        score += 5

    return score


def get_risk_level(score: int) -> str:
    if score >= 90:
        return "Critical"
    if score >= 70:
        return "High"
    if score >= 50:
        return "Medium"
    return "Low"


@login_required
def article_list(request):
    status = request.GET.get("status") or ""
    related = request.GET.get("related") or ""
    q = request.GET.get("q") or ""
    category = request.GET.get("category") or ""
    risk = request.GET.get("risk") or ""
    source_slug = request.GET.get("source") or ""
    group_id = request.GET.get("group") or ""

    queryset = Article.objects.select_related("source").prefetch_related("systems", "review").exclude(
        review__status=Review.STATUS_DONE
    ).order_by("-published_at", "-created_at")

    if q:
        queryset = queryset.filter(
            Q(title__icontains=q) | Q(cve_id__icontains=q) | Q(summary__icontains=q)
        )
    if category:
        queryset = queryset.filter(category=category)
    if risk:
        queryset = queryset.filter(gemini_risk_level__iexact=risk)
    if source_slug:
        queryset = queryset.filter(source__slug=source_slug)
    if status:
        if status == "pending":
            queryset = queryset.filter(review__status=Review.STATUS_PENDING)
        elif status == "in_progress":
            queryset = queryset.filter(review__status=Review.STATUS_IN_PROGRESS)
        elif status == "done":
            queryset = queryset.filter(review__status=Review.STATUS_DONE)
    if related:
        if related == "plant":
            queryset = queryset.filter(review__is_related_to_plant=True)
        elif related == "non_plant":
            queryset = queryset.filter(review__is_related_to_plant=False)
    if group_id:
        queryset = queryset.filter(groups__id=group_id)

    # Data for filter bar
    sources = Source.objects.annotate(article_count=Count("articles")).filter(article_count__gt=0).order_by("name")
    risk_counts = {
        "critical": Article.objects.filter(gemini_risk_level__iexact="critical").count(),
        "high": Article.objects.filter(gemini_risk_level__iexact="high").count(),
        "medium": Article.objects.filter(gemini_risk_level__iexact="medium").count(),
        "low": Article.objects.filter(gemini_risk_level__iexact="low").count(),
    }

    context = {
        "articles": queryset,
        "status": status,
        "related": related,
        "q": q,
        "category": category,
        "risk": risk,
        "source_slug": source_slug,
        "sources": sources,
        "risk_counts": risk_counts,
        "total_articles": Article.objects.count(),
        "group_id": group_id,
        "all_groups": [
            _set_active(g, group_id)
            for g in ArticleGroup.objects.annotate(article_count=Count("articles"))
        ],
    }
    return render(request, "news/article_list.html", context)


def _set_active(group, group_id):
    """Helper to set is_active flag on group for template"""
    group.is_active = str(group.pk) == str(group_id)
    return group


@login_required
def review_queue(request):
    queryset = (
        Article.objects.select_related("source").prefetch_related("systems", "review")
        .filter(review__isnull=False)
        .filter(review__status__in=[Review.STATUS_PENDING, Review.STATUS_IN_PROGRESS])
        .order_by("-published_at", "-created_at")
    )

    context = {
        "articles": queryset,
    }
    return render(request, "news/review_queue.html", context)


@login_required
def article_detail(request, pk):
    article = get_object_or_404(Article.objects.select_related("source"), pk=pk)
    review = getattr(article, "review", None)

    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review, article=article)
        if form.is_valid():
            review = form.save()
            user_name = ""
            user = getattr(request, "user", None)
            if user is not None and user.is_authenticated:
                user_name = user.get_username()
            UsageLog.objects.create(
                action=UsageLog.ACTION_REVIEW_SAVED,
                user_name=user_name,
                detail=f"article_id={article.pk}, status={review.status}",
            )
            return redirect("news:article_list")
    else:
        form = ReviewForm(instance=review, article=article)
        force_ai = request.GET.get("force_ai") == "1"
        if force_ai:
            article.analyze_with_openrouter()
            article.refresh_from_db(
                fields=[
                    "gemini_summary",
                    "gemini_risk_level",
                    "gemini_status",
                    "gemini_error",
                ]
            )

    context = {
        "article": article,
        "form": form,
        "review": review,
    }
    return render(request, "news/article_detail.html", context)


@login_required
@require_POST
def delete_system(request, pk, system_id):
    article = get_object_or_404(Article, pk=pk)
    system = get_object_or_404(System, pk=system_id)
    system.delete()
    messages.success(request, f"ลบระบบ {system.name} แล้ว")
    return redirect("news:article_detail", pk=article.pk)


@login_required
def dashboard(request):
    total_articles = Article.objects.count()
    total_sources = Source.objects.count()
    total_systems = System.objects.count()

    reviewed_count = Review.objects.exclude(status=Review.STATUS_PENDING).count()
    pending_count = Review.objects.filter(status=Review.STATUS_PENDING).count()
    in_progress_count = Review.objects.filter(status=Review.STATUS_IN_PROGRESS).count()
    done_count = Review.objects.filter(status=Review.STATUS_DONE).count()

    plant_related_count = Review.objects.filter(is_related_to_plant=True).count()
    non_plant_related_count = Review.objects.filter(is_related_to_plant=False).count()

    severity_buckets = {
        "critical": Article.objects.filter(gemini_risk_level__iexact="critical").count(),
        "high": Article.objects.filter(gemini_risk_level__iexact="high").count(),
        "medium": Article.objects.filter(gemini_risk_level__iexact="medium").count(),
        "low": Article.objects.filter(gemini_risk_level__iexact="low").count(),
    }

    # ── Weekly / Monthly stats ──
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())  # Monday
    last_week_start = week_start - timedelta(days=7)
    month_start = today.replace(day=1)

    this_week_qs = Article.objects.filter(
        Q(published_at__date__gte=week_start) | Q(published_at__isnull=True, created_at__date__gte=week_start)
    )
    last_week_qs = Article.objects.filter(
        Q(published_at__date__gte=last_week_start, published_at__date__lt=week_start)
        | Q(published_at__isnull=True, created_at__date__gte=last_week_start, created_at__date__lt=week_start)
    )
    this_month_qs = Article.objects.filter(
        Q(published_at__date__gte=month_start) | Q(published_at__isnull=True, created_at__date__gte=month_start)
    )

    this_week_count = this_week_qs.count()
    last_week_count = last_week_qs.count()
    this_month_count = this_month_qs.count()

    # Weekly change percentage
    if last_week_count > 0:
        week_change_pct = int(((this_week_count - last_week_count) / last_week_count) * 100)
    else:
        week_change_pct = 100 if this_week_count > 0 else 0

    # Factory-related this week
    plant_this_week = Review.objects.filter(
        is_related_to_plant=True,
        article__published_at__date__gte=week_start,
    ).count()

    # Critical+High this week
    critical_high_this_week = this_week_qs.filter(
        Q(gemini_risk_level__iexact="critical") | Q(gemini_risk_level__iexact="high")
    ).count()

    # Source breakdown this week (top 5)
    source_weekly = (
        this_week_qs.values("source__name")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    # Category breakdown this week
    category_weekly = (
        this_week_qs.exclude(category="unknown")
        .values("category")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )
    category_labels = dict(Article.CATEGORY_CHOICES)

    # ── Trend chart (30 days) ──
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
        percent = int((count / max_count) * 100) if max_count else 0
        if count > 0 and percent < 10:
            percent = 10
        show_label = idx % 5 == 0 or idx == len(days) - 1
        trend_days.append(
            {
                "label": day.strftime("%b %d"),
                "count": count,
                "percent": percent,
                "show_label": show_label,
            }
        )

    total_severity = sum(severity_buckets.values()) or 1
    critical_pct = int((severity_buckets["critical"] / total_severity) * 100)
    high_pct = int((severity_buckets["high"] / total_severity) * 100)
    medium_pct = int((severity_buckets["medium"] / total_severity) * 100)
    low_pct = max(0, 100 - critical_pct - high_pct - medium_pct)
    donut_style = (
        f"conic-gradient(#ef4444 0 {critical_pct}%, "
        f"#f59e0b {critical_pct}% {critical_pct + high_pct}%, "
        f"#38bdf8 {critical_pct + high_pct}% {critical_pct + high_pct + medium_pct}%, "
        f"#22c55e {critical_pct + high_pct + medium_pct}% 100%)"
    )

    top_sources = (
        Source.objects.annotate(article_count=Count("articles"))
        .order_by("-article_count")[:5]
    )

    recent_risky_articles = Article.objects.filter(
        Q(gemini_risk_level__iexact="critical")
        | Q(gemini_risk_level__iexact="high")
    ).select_related("source").order_by("-published_at", "-created_at")[:5]

    queue_articles = Article.objects.select_related("source").filter(
        Q(review__isnull=True) | Q(review__status=Review.STATUS_PENDING)
    ).order_by("-published_at", "-created_at")[:5]

    recent_reviews = Review.objects.select_related("article").order_by("-updated_at")[:5]
    recent_logs = UsageLog.objects.order_by("-created_at")[:5]

    ai_candidates = list(
        Article.objects.select_related("source")
        .order_by("-published_at", "-created_at")[:100]
    )

    level_score = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    level_label = {
        "critical": "Critical",
        "high": "High",
        "medium": "Medium",
        "low": "Low",
    }
    ranked = []
    for article in ai_candidates:
        raw_level = (article.gemini_risk_level or "").strip().lower()
        score = level_score.get(raw_level, 0)
        article.risk_score = score
        article.risk_level = level_label.get(raw_level, "Unknown")
        ranked.append(article)

    def ai_sort_key(article: Article) -> tuple[int, datetime]:
        return (article.risk_score, article.published_at or article.created_at)

    ranked.sort(key=ai_sort_key, reverse=True)
    top_risk_articles = ranked[:5]

    stats = {
        "total_articles": total_articles,
        "reviewed_count": reviewed_count,
        "pending_count": pending_count,
        "in_progress_count": in_progress_count,
        "done_count": done_count,
        "plant_related_count": plant_related_count,
        "non_plant_related_count": non_plant_related_count,
        "severity_buckets": severity_buckets,
    }
    ai_summary = build_ai_summary(stats)

    context = {
        "total_articles": total_articles,
        "total_sources": total_sources,
        "total_systems": total_systems,
        "reviewed_count": reviewed_count,
        "pending_count": pending_count,
        "in_progress_count": in_progress_count,
        "done_count": done_count,
        "plant_related_count": plant_related_count,
        "non_plant_related_count": non_plant_related_count,
        "severity_buckets": severity_buckets,
        "trend_days": trend_days,
        "donut_style": donut_style,
        "top_sources": top_sources,
        "recent_risky_articles": recent_risky_articles,
        "queue_articles": queue_articles,
        "recent_reviews": recent_reviews,
        "recent_logs": recent_logs,
        "top_risk_articles": top_risk_articles,
        "ai_summary": ai_summary,
        # Weekly / Monthly
        "this_week_count": this_week_count,
        "last_week_count": last_week_count,
        "this_month_count": this_month_count,
        "week_change_pct": week_change_pct,
        "plant_this_week": plant_this_week,
        "critical_high_this_week": critical_high_this_week,
        "source_weekly": source_weekly,
        "category_weekly": [(cw["category"], category_labels.get(cw["category"], cw["category"]), cw["count"]) for cw in category_weekly],
        "week_start": week_start,
        "month_start": month_start,
    }
    return render(request, "news/dashboard.html", context)


@login_required
@require_POST
def fetch_feeds_view(request):
    call_command("fetch_feeds")
    call_command("fetch_thaicert")
    call_command("fetch_ncsa")
    messages.success(request, "ดึงข่าวจากทุกแหล่งข่าว (RSS, ThaiCERT, สกมช) สำเร็จ")
    return redirect("news:article_list")


@login_required
def export_reviews_csv(request):
    start_str = request.GET.get("start") or ""
    end_str = request.GET.get("end") or ""

    start_date = parse_date(start_str) if start_str else None
    end_date = parse_date(end_str) if end_str else None

    now = timezone.now()

    queryset = Review.objects.select_related("article", "article__source")

    if start_date:
        queryset = queryset.filter(updated_at__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(updated_at__date__lte=end_date)

    if not start_date and not end_date:
        since = now - timedelta(days=30)
        queryset = queryset.filter(updated_at__gte=since)

    queryset = queryset.order_by("-updated_at")

    export_count = queryset.count()

    user_name = ""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        user_name = user.get_username()
    UsageLog.objects.create(
        action=UsageLog.ACTION_EXPORT_REVIEWS,
        user_name=user_name,
        detail=f"start={start_date}, end={end_date}, count={export_count}",
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    if start_date or end_date:
        start_label = start_date.isoformat() if start_date else "all"
        end_label = end_date.isoformat() if end_date else now.date().isoformat()
        filename = f"cyber_reviews_{start_label}_to_{end_label}_{now.strftime('%Y%m%d_%H%M%S')}.csv"
    else:
        filename = f"cyber_reviews_last_30d_{now.strftime('%Y%m%d_%H%M%S')}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "Article Title",
            "Source",
            "Article URL",
            "Published At",
            "Category",
            "Severity",
            "CVE ID",
            "Reviewer",
            "Related To Plant",
            "Review Status",
            "Action Note",
            "Review Created At",
            "Review Updated At",
        ]
    )

    status_label = {
        Review.STATUS_PENDING: "รอดำเนินการ",
        Review.STATUS_IN_PROGRESS: "กำลังดำเนินการ",
        Review.STATUS_DONE: "ดำเนินการแล้ว",
    }

    for review in queryset:
        article = review.article
        writer.writerow(
            [
                article.title,
                article.source.name,
                article.url,
                article.published_at.isoformat() if article.published_at else "",
                article.category or "",
                article.severity or "",
                article.cve_id or "",
                review.reviewer_name,
                "ใช่" if review.is_related_to_plant else "ไม่",
                status_label.get(review.status, review.status),
                review.action_note,
                review.created_at.isoformat(),
                review.updated_at.isoformat(),
            ]
        )

    return response


# ── ArticleGroup Management ──────────────────────────────

@login_required
def group_list(request):
    """List all groups and handle inline creation"""
    groups_qs = ArticleGroup.objects.annotate(article_count=Count("articles"))
    context = {"groups": groups_qs}
    return render(request, "news/group_list.html", context)


@login_required
@require_POST
def group_create(request):
    name = request.POST.get("name", "").strip()
    color = request.POST.get("color", "#3b82f6")
    description = request.POST.get("description", "").strip()

    if name:
        ArticleGroup.objects.get_or_create(
            name=name,
            defaults={"color": color, "description": description},
        )
        messages.success(request, f'สร้างกลุ่ม "{name}" สำเร็จ')
    else:
        messages.error(request, "กรุณาระบุชื่อกลุ่ม")

    return redirect("news:group_list")


@login_required
@require_POST
def group_edit(request, pk):
    group = get_object_or_404(ArticleGroup, pk=pk)
    name = request.POST.get("name", "").strip()
    color = request.POST.get("color", group.color)
    description = request.POST.get("description", "").strip()

    if name:
        group.name = name
        group.color = color
        group.description = description
        group.save()
        messages.success(request, f'แก้ไขกลุ่ม "{name}" สำเร็จ')
    else:
        messages.error(request, "กรุณาระบุชื่อกลุ่ม")

    return redirect("news:group_list")


@login_required
@require_POST
def group_delete(request, pk):
    group = get_object_or_404(ArticleGroup, pk=pk)
    name = group.name
    group.delete()
    messages.success(request, f'ลบกลุ่ม "{name}" สำเร็จ')
    return redirect("news:group_list")


@login_required
@require_POST
def article_toggle_group(request, pk):
    """Toggle article membership in a group (for AJAX or form POST)"""
    article = get_object_or_404(Article, pk=pk)
    group_id = request.POST.get("group_id")
    group = get_object_or_404(ArticleGroup, pk=group_id)

    if group in article.groups.all():
        article.groups.remove(group)
        action = "removed"
    else:
        article.groups.add(group)
        action = "added"

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"action": action, "group": group.name})

    messages.success(
        request,
        f'{"เพิ่มข่าวเข้ากลุ่ม" if action == "added" else "ลบข่าวออกจากกลุ่ม"} "{group.name}" สำเร็จ'
    )
    return redirect("news:article_detail", pk=pk)


# ── System Management ──────────────────────────────────

@login_required
def system_list(request):
    """List all systems with article counts"""
    systems_qs = System.objects.annotate(article_count=Count("articles"))
    context = {"systems": systems_qs}
    return render(request, "news/system_list.html", context)


@login_required
@require_POST
def system_create(request):
    name = request.POST.get("name", "").strip()
    description = request.POST.get("description", "").strip()

    if name:
        System.objects.get_or_create(
            name=name,
            defaults={"description": description},
        )
        messages.success(request, f'เพิ่มระบบ "{name}" สำเร็จ')
    else:
        messages.error(request, "กรุณาระบุชื่อระบบ")

    return redirect("news:system_list")


@login_required
@require_POST
def system_edit(request, pk):
    system = get_object_or_404(System, pk=pk)
    name = request.POST.get("name", "").strip()
    description = request.POST.get("description", "").strip()

    if name:
        system.name = name
        system.description = description
        system.save()
        messages.success(request, f'แก้ไขระบบ "{name}" สำเร็จ')
    else:
        messages.error(request, "กรุณาระบุชื่อระบบ")

    return redirect("news:system_list")


@login_required
@require_POST
def system_delete(request, pk):
    system = get_object_or_404(System, pk=pk)
    name = system.name
    system.delete()
    messages.success(request, f'ลบระบบ "{name}" สำเร็จ')
    return redirect("news:system_list")

