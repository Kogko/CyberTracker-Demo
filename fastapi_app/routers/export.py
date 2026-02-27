import csv
import io
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from .. import models, database, dependencies

router = APIRouter()


@router.get("/reviews/")
def export_reviews(
    period: Optional[str] = Query(None, description="1week, 1month, 1year, or custom"),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Export article review report as CSV.
    period: 1week, 1month, 1year (auto-calculate date range)
    start/end: Custom date range (YYYY-MM-DD format)
    """
    # Calculate date range from period preset
    now = datetime.utcnow()
    if period == "1week":
        start = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        end = now.strftime("%Y-%m-%d")
    elif period == "1month":
        start = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        end = now.strftime("%Y-%m-%d")
    elif period == "1year":
        start = (now - timedelta(days=365)).strftime("%Y-%m-%d")
        end = now.strftime("%Y-%m-%d")

    # Query reviews with article + source data
    query = db.query(models.Review).options(
        joinedload(models.Review.article).joinedload(models.Article.source),
        joinedload(models.Review.article).joinedload(models.Article.systems),
        joinedload(models.Review.article).joinedload(models.Article.groups),
    ).order_by(models.Review.updated_at.desc())

    if start:
        query = query.filter(models.Review.updated_at >= start)
    if end:
        query = query.filter(models.Review.updated_at <= end + " 23:59:59")

    reviews = query.all()

    # Separate by status
    done_reviews = [r for r in reviews if r.status == "done"]
    irrelevant_reviews = [r for r in reviews if r.status == "irrelevant"]
    other_reviews = [r for r in reviews if r.status not in ("done", "irrelevant")]

    status_display = {
        "pending": "รอดำเนินการ",
        "in_progress": "กำลังดำเนินการ",
        "done": "ดำเนินการแล้ว",
        "irrelevant": "ไม่เกี่ยวข้อง",
    }

    risk_display = {
        "critical": "วิกฤต (Critical)",
        "high": "สูง (High)",
        "medium": "ปานกลาง (Medium)",
        "low": "ต่ำ (Low)",
    }

    # Build CSV in memory
    output = io.StringIO()
    output.write("\ufeff")  # BOM for Excel Thai support
    writer = csv.writer(output)

    # Header section
    period_label = {
        "1week": "1 สัปดาห์",
        "1month": "1 เดือน",
        "1year": "1 ปี",
    }.get(period, "กำหนดเอง")

    writer.writerow(["รายงานสรุปการดำเนินการข่าวภัยคุกคามไซเบอร์"])
    writer.writerow([f"ช่วงเวลา: {period_label} ({start or 'ทั้งหมด'} ถึง {end or 'ปัจจุบัน'})"])
    writer.writerow([f"วันที่ออกรายงาน: {now.strftime('%Y-%m-%d %H:%M')}"])
    writer.writerow([f"ผู้ออกรายงาน: {current_user.username}"])
    writer.writerow([])

    # Summary statistics
    writer.writerow(["=== สรุปภาพรวม ==="])
    writer.writerow(["จำนวนข่าวทั้งหมดที่ตรวจสอบ", len(reviews)])
    writer.writerow(["ดำเนินการแล้ว", len(done_reviews)])
    writer.writerow(["ไม่เกี่ยวข้อง", len(irrelevant_reviews)])
    writer.writerow(["กำลังดำเนินการ / รอดำเนินการ", len(other_reviews)])
    writer.writerow([])

    # Section 1: Done articles
    writer.writerow(["=== ข่าวที่ดำเนินการแล้ว ==="])
    writer.writerow([
        "ลำดับ", "หัวข้อข่าว", "แหล่งข่าว", "ระดับความเสี่ยง",
        "CVE", "ระบบที่เกี่ยวข้อง", "กลุ่มข่าว",
        "ผู้ตรวจสอบ", "หมายเหตุ/การดำเนินการ",
        "เกี่ยวข้องกับระบบโรงงาน", "วันที่ดำเนินการ", "วันที่เผยแพร่",
    ])
    for i, r in enumerate(done_reviews, 1):
        a = r.article
        writer.writerow([
            i,
            a.title if a else "",
            a.source.name if a and a.source else "",
            risk_display.get(a.gemini_risk_level or "", a.gemini_risk_level or "") if a else "",
            a.cve_id if a else "",
            ", ".join(s.name for s in a.systems) if a else "",
            ", ".join(g.name for g in a.groups) if a else "",
            r.reviewer_name or "",
            r.action_note or "",
            "ใช่" if r.is_related_to_plant else "ไม่ใช่",
            r.updated_at.strftime("%Y-%m-%d %H:%M") if r.updated_at else "",
            a.published_at.strftime("%Y-%m-%d") if a and a.published_at else "",
        ])
    writer.writerow([])

    # Section 2: Irrelevant articles
    writer.writerow(["=== ข่าวที่ไม่เกี่ยวข้อง ==="])
    writer.writerow([
        "ลำดับ", "หัวข้อข่าว", "แหล่งข่าว", "ระดับความเสี่ยง",
        "ผู้ตรวจสอบ", "เหตุผล", "วันที่ตรวจสอบ",
    ])
    for i, r in enumerate(irrelevant_reviews, 1):
        a = r.article
        writer.writerow([
            i,
            a.title if a else "",
            a.source.name if a and a.source else "",
            risk_display.get(a.gemini_risk_level or "", a.gemini_risk_level or "") if a else "",
            r.reviewer_name or "",
            r.action_note or "",
            r.updated_at.strftime("%Y-%m-%d %H:%M") if r.updated_at else "",
        ])

    # Log usage
    log = models.UsageLog(
        action="export_reviews",
        user_name=current_user.username,
        detail=f"Exported {len(reviews)} reviews (period={period}, done={len(done_reviews)}, irrelevant={len(irrelevant_reviews)})"
    )
    db.add(log)
    db.commit()

    # Generate filename with date
    filename = f"cyber_report_{start or 'all'}_{end or now.strftime('%Y-%m-%d')}.csv"

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
