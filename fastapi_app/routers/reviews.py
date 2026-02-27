from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/queue/")
def get_review_queue(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    # Articles without a review or review status != done
    articles = db.query(models.Article).options(
        joinedload(models.Article.source)
    ).outerjoin(models.Review).filter(
        models.Article.review == None,
    ).order_by(models.Article.published_at.desc()).all()
    
    pending_reviews = db.query(models.Article).options(
        joinedload(models.Article.source)
    ).join(models.Review).filter(
        models.Review.status != "done"
    ).order_by(models.Article.published_at.desc()).all()
    
    all_queue = articles + pending_reviews
    seen_ids = set()
    unique_queue = []
    for a in all_queue:
        if a.id not in seen_ids:
            seen_ids.add(a.id)
            unique_queue.append(a)
    unique_queue.sort(key=lambda a: a.published_at or a.created_at, reverse=True)
    
    results = []
    for a in unique_queue:
        risk_map = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        score = risk_map.get((a.gemini_risk_level or "").lower(), 0)
        
        results.append({
            "id": a.id,
            "title": a.title,
            "url": a.url,
            "summary": a.summary or "",
            "source_name": a.source.name if a.source else "Unknown",
            "published_at": a.published_at,
            "risk_level": a.gemini_risk_level,
            "risk_score": score,
            "category": a.category,
            "review_status": a.review.status if a.review else "pending"
        })
        
    return results

@router.patch("/{review_id}/")
def update_review(
    review_id: int,
    payload: schemas.ReviewUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """Update an existing review by review ID."""
    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    if payload.status is not None:
        review.status = payload.status
    if payload.reviewer_name is not None:
        review.reviewer_name = payload.reviewer_name
    if payload.action_note is not None:
        review.action_note = payload.action_note
    if payload.is_related_to_plant is not None:
        review.is_related_to_plant = payload.is_related_to_plant

    # Handle system associations
    if payload.system_ids is not None:
        article = review.article
        if article:
            # Clear existing systems and add new ones
            article.systems = []
            for sys_id in payload.system_ids:
                system = db.query(models.System).filter(models.System.id == sys_id).first()
                if system:
                    article.systems.append(system)
    
    db.commit()
    db.refresh(review)
    
    return {
        "id": review.id,
        "status": review.status,
        "reviewer_name": review.reviewer_name,
        "action_note": review.action_note,
        "is_related_to_plant": review.is_related_to_plant,
        "updated_at": review.updated_at,
    }

@router.post("/article/{article_id}/")
def create_or_update_review_by_article(
    article_id: int,
    payload: schemas.ReviewUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """Create or update review for a specific article."""
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    review = db.query(models.Review).filter(models.Review.article_id == article_id).first()
    
    if not review:
        review = models.Review(
            article_id=article_id,
            reviewer_name=payload.reviewer_name or current_user.first_name or current_user.username,
            status=payload.status or "pending",
            action_note=payload.action_note or "",
            is_related_to_plant=payload.is_related_to_plant or False,
        )
        db.add(review)
    else:
        if payload.status is not None:
            review.status = payload.status
        if payload.reviewer_name is not None:
            review.reviewer_name = payload.reviewer_name
        if payload.action_note is not None:
            review.action_note = payload.action_note
        if payload.is_related_to_plant is not None:
            review.is_related_to_plant = payload.is_related_to_plant
    
    # Handle system associations
    if payload.system_ids is not None:
        article.systems = []
        for sys_id in payload.system_ids:
            system = db.query(models.System).filter(models.System.id == sys_id).first()
            if system:
                article.systems.append(system)
    
    # Log usage
    log = models.UsageLog(
        action=f"review_{review.status}",
        user_name=current_user.username,
        detail=f"Article {article_id} reviewed as {review.status}"
    )
    db.add(log)
    
    db.commit()
    db.refresh(review)
    
    return {
        "id": review.id,
        "status": review.status,
        "reviewer_name": review.reviewer_name,
        "action_note": review.action_note,
        "is_related_to_plant": review.is_related_to_plant,
        "updated_at": review.updated_at,
    }
