import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/", response_model=schemas.PaginatedArticleResponse)
def get_articles(
    q: Optional[str] = None,
    risk: Optional[str] = None,
    source: Optional[str] = None,
    group: Optional[int] = None,
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    # Base query joined with needed relationships
    query = db.query(models.Article).options(
        joinedload(models.Article.source),
        joinedload(models.Article.review),
        joinedload(models.Article.groups),
        joinedload(models.Article.systems)
    )
    
    # Filter by review status
    if status_filter in ("done", "irrelevant", "pending", "in_progress"):
        query = query.join(models.Review).filter(models.Review.status == status_filter)
    else:
        # Exclude done and irrelevant articles by default
        query = query.outerjoin(models.Review).filter(
            or_(models.Article.review == None, ~models.Review.status.in_(["done", "irrelevant"]))
        )
        
    # Search
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                models.Article.title.ilike(search_term),
                models.Article.summary.ilike(search_term),
                models.Article.cve_id.ilike(search_term)
            )
        )
        
    # Filters
    if risk:
        query = query.filter(models.Article.gemini_risk_level.ilike(risk))
        
    if source:
        query = query.join(models.Source).filter(models.Source.slug == source)
        
    if group:
        query = query.filter(models.Article.groups.any(models.ArticleGroup.id == group))

    # Date range filter
    if date_from:
        query = query.filter(models.Article.published_at >= date_from)
    if date_to:
        query = query.filter(models.Article.published_at <= date_to + " 23:59:59")
        
    # Order by published_at DESC, created_at DESC
    query = query.order_by(models.Article.published_at.desc(), models.Article.created_at.desc())
    
    # Pagination
    total_count = query.count()
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1
    
    offset = (page - 1) * page_size
    articles = query.offset(offset).limit(page_size).all()
    
    # Map to schema output
    results = []
    for a in articles:
        # Calculate risk score inline
        risk_map = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        score = risk_map.get(a.gemini_risk_level.lower() if a.gemini_risk_level else "", 0)
        
        results.append({
            "id": a.id,
            "title": a.title,
            "url": a.url,
            "summary": a.gemini_summary or a.summary,
            "severity": a.severity,
            "cve_id": a.cve_id,
            "category": a.category,
            "risk_level": a.gemini_risk_level,
            "risk_score": score,
            "source_name": a.source.name if a.source else "Unknown",
            "source_slug": a.source.slug if a.source else "unknown",
            "review_status": a.review.status if a.review else None,
            "groups": [{"id": g.id, "name": g.name, "color": g.color} for g in a.groups],
            "systems": [{"id": s.id, "name": s.name} for s in a.systems],
            "published_at": a.published_at,
            "created_at": a.created_at
        })
        
    # Build next/previous dummy links for the paginator format
    next_url = f"/api/articles/?page={page+1}" if page < total_pages else None
    prev_url = f"/api/articles/?page={page-1}" if page > 1 else None
        
    return {
        "count": total_count,
        "next": next_url,
        "previous": prev_url,
        "results": results
    }

@router.get("/{article_id}/", response_model=schemas.ArticleDetailResponse)
def get_article_detail(
    article_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    article = db.query(models.Article).options(
        joinedload(models.Article.source),
        joinedload(models.Article.review),
        joinedload(models.Article.groups),
        joinedload(models.Article.systems)
    ).filter(models.Article.id == article_id).first()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
        
    risk_map = {"critical": 4, "high": 3, "medium": 2, "low": 1}
    score = risk_map.get(article.gemini_risk_level.lower() if article.gemini_risk_level else "", 0)
    
    return {
        "id": article.id,
        "title": article.title,
        "url": article.url,
        "summary": article.summary,
        "content": article.summary,
        "severity": article.severity,
        "cve_id": article.cve_id,
        "cvss_score": "",
        "category": article.category,
        "affected_products": "",
        "risk_level": article.gemini_risk_level,
        "risk_score": score,
        "ai_analysis": article.gemini_summary,
        "source": article.source,
        "systems": article.systems,
        "groups": article.groups,
        "review": article.review,
        "published_at": article.published_at,
        "created_at": article.created_at
    }

@router.post("/{article_id}/toggle_group/")
def toggle_article_group(
    article_id: int,
    group_id: int = Query(...),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
        
    group = db.query(models.ArticleGroup).filter(models.ArticleGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
        
    if group in article.groups:
        article.groups.remove(group)
        action = "removed"
    else:
        article.groups.append(group)
        action = "added"
        
    db.commit()
    return {"success": True, "action": action}
