from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from datetime import datetime, timedelta

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/", response_model=dict)
def get_dashboard_stats(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    now = datetime.utcnow()
    
    # ── Overall counts ──
    total_articles = db.query(models.Article).count()
    
    # Pending = articles without review + articles with review != done
    done_count = db.query(models.Review).filter(models.Review.status == "done").count()
    pending_count = total_articles - done_count
    
    plant_related = db.query(models.Review).filter(models.Review.is_related_to_plant == True).count()
    
    # ── Severity buckets ──
    risk_counts = db.query(
        models.Article.gemini_risk_level,
        func.count(models.Article.id)
    ).group_by(models.Article.gemini_risk_level).all()
    
    severity_buckets = {"critical": 0, "high": 0, "medium": 0, "low": 0, "unclassified": 0}
    for level, count in risk_counts:
        lvl = (level or "").lower().strip()
        if lvl in severity_buckets:
            severity_buckets[lvl] = count
        else:
            severity_buckets["unclassified"] += count
    
    # Count irrelevant
    irrelevant_count = db.query(models.Review).filter(models.Review.status == "irrelevant").count()

    # ── Weekly stats ──
    # This week (Monday to now)
    today = now.date()
    week_start = today - timedelta(days=today.weekday())
    last_week_start = week_start - timedelta(days=7)
    month_start = today.replace(day=1)
    
    this_week_count = db.query(models.Article).filter(
        models.Article.published_at >= datetime.combine(week_start, datetime.min.time())
    ).count()
    
    last_week_count = db.query(models.Article).filter(
        and_(
            models.Article.published_at >= datetime.combine(last_week_start, datetime.min.time()),
            models.Article.published_at < datetime.combine(week_start, datetime.min.time())
        )
    ).count()
    
    this_month_count = db.query(models.Article).filter(
        models.Article.published_at >= datetime.combine(month_start, datetime.min.time())
    ).count()
    
    week_change_pct = 0
    if last_week_count > 0:
        week_change_pct = round((this_week_count - last_week_count) / last_week_count * 100)
    
    # Plant related & critical this week
    plant_this_week = db.query(models.Review).join(models.Article).filter(
        models.Review.is_related_to_plant == True,
        models.Article.published_at >= datetime.combine(week_start, datetime.min.time())
    ).count()
    
    critical_high_this_week = db.query(models.Article).filter(
        models.Article.published_at >= datetime.combine(week_start, datetime.min.time()),
        models.Article.gemini_risk_level.in_(["critical", "high", "Critical", "High"])
    ).count()
    
    # ── Trend (last 30 days) ──
    thirty_days_ago = now - timedelta(days=30)
    trend_raw = db.query(
        func.date(models.Article.published_at).label("day"),
        func.count(models.Article.id).label("count")
    ).filter(
        models.Article.published_at >= thirty_days_ago
    ).group_by("day").order_by("day").all()
    
    max_trend = max((t.count for t in trend_raw if t.day), default=1)
    trend_days = []
    for t in trend_raw:
        if t.day:
            trend_days.append({
                "label": str(t.day),
                "count": t.count,
                "percent": round(t.count / max_trend * 100) if max_trend > 0 else 0
            })
    
    # ── Source weekly distribution ──
    source_weekly = db.query(
        models.Source.name.label("source__name"),
        func.count(models.Article.id).label("count")
    ).join(models.Article).filter(
        models.Article.published_at >= datetime.combine(week_start, datetime.min.time())
    ).group_by(models.Source.name).order_by(func.count(models.Article.id).desc()).all()
    
    source_weekly_list = [{"source__name": s.source__name, "count": s.count} for s in source_weekly]
    
    # ── Category weekly ──
    cat_labels = {
        "windows": "Windows", "server": "Server", "microsoft": "Microsoft",
        "google": "Google", "mac": "Mac", "linux": "Linux", "unknown": "Unknown"
    }
    category_weekly = db.query(
        models.Article.category,
        func.count(models.Article.id).label("count")
    ).filter(
        models.Article.published_at >= datetime.combine(week_start, datetime.min.time())
    ).group_by(models.Article.category).all()
    
    category_weekly_list = [
        {"key": c.category, "label": cat_labels.get(c.category, c.category), "count": c.count}
        for c in category_weekly if c.category
    ]
    
    # ── Top risk articles ──
    risk_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    top_risk = db.query(models.Article).options(
        joinedload(models.Article.source)
    ).filter(
        models.Article.gemini_risk_level.in_(["critical", "high", "Critical", "High"])
    ).order_by(models.Article.published_at.desc()).limit(10).all()
    
    top_risk_list = [{
        "id": a.id,
        "title": a.title,
        "risk_level": (a.gemini_risk_level or "").capitalize(),
        "source_name": a.source.name if a.source else "Unknown",
        "published_at": str(a.published_at) if a.published_at else ""
    } for a in top_risk]
    
    # ── Queue articles (pending review) ──
    queue = db.query(models.Article).options(
        joinedload(models.Article.source)
    ).outerjoin(models.Review).filter(
        models.Article.review == None
    ).order_by(models.Article.published_at.desc()).limit(5).all()
    
    queue_list = [{
        "id": a.id,
        "title": a.title,
        "source_name": a.source.name if a.source else "Unknown",
        "published_at": str(a.published_at) if a.published_at else ""
    } for a in queue]
    
    # ── AI Summary ──
    critical_high = severity_buckets["critical"] + severity_buckets["high"]
    ai_summary = f"พบข่าวทั้งหมด {total_articles} รายการ โดยมีข่าวรอดำเนินการ {pending_count} รายการ "
    if critical_high > 0:
        ai_summary += f"!! พบข่าวความเสี่ยงสูง {critical_high} รายการที่ต้องตรวจสอบด่วน !!"
    else:
        ai_summary += "สถานการณ์ปกติ ไม่พบความเสี่ยงสูง"

    return {
        "total_articles": total_articles,
        "pending_count": pending_count,
        "done_count": done_count,
        "irrelevant_count": irrelevant_count,
        "plant_related_count": plant_related,
        "severity_buckets": severity_buckets,
        "severity_chart": severity_buckets,
        "this_week_count": this_week_count,
        "last_week_count": last_week_count,
        "this_month_count": this_month_count,
        "week_change_pct": week_change_pct,
        "week_start": str(week_start),
        "month_start": str(month_start),
        "plant_this_week": plant_this_week,
        "critical_high_this_week": critical_high_this_week,
        "trend_days": trend_days,
        "source_weekly": source_weekly_list,
        "category_weekly": category_weekly_list,
        "top_risk_articles": top_risk_list,
        "queue_articles": queue_list,
        "ai_summary": ai_summary,
    }
