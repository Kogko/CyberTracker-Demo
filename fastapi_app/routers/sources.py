from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/", response_model=List[schemas.SourceResponse])
def get_sources(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    sources = db.query(models.Source).order_by(models.Source.name).all()
    results = []
    for s in sources:
        count = db.query(models.Article).filter(models.Article.source_id == s.id).count()
        results.append({
            "id": s.id,
            "name": s.name,
            "slug": s.slug,
            "url": s.url,
            "source_type": s.source_type,
            "article_count": count
        })
    return results
