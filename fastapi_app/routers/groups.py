from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/", response_model=List[schemas.ArticleGroupResponse])
def get_groups(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    groups = db.query(models.ArticleGroup).order_by(models.ArticleGroup.name).all()
    results = []
    for g in groups:
        count = db.query(models.Article).filter(
            models.Article.groups.any(models.ArticleGroup.id == g.id)
        ).count()
        results.append({
            "id": g.id,
            "name": g.name,
            "color": g.color,
            "description": g.description,
            "created_at": g.created_at,
            "article_count": count,
            "systems": [{"id": s.id, "name": s.name} for s in g.systems],
        })
    return results

@router.post("/", response_model=schemas.ArticleGroupResponse)
def create_group(
    group: schemas.ArticleGroupBase,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    existing = db.query(models.ArticleGroup).filter(models.ArticleGroup.name == group.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Group with this name already exists")
        
    db_group = models.ArticleGroup(
        name=group.name, color=group.color, description=group.description or ""
    )
    db.add(db_group)
    db.flush()

    # Associate systems
    if group.system_ids:
        for sys_id in group.system_ids:
            system = db.query(models.System).filter(models.System.id == sys_id).first()
            if system:
                db_group.systems.append(system)
    
    db.commit()
    db.refresh(db_group)
    
    return {
        "id": db_group.id,
        "name": db_group.name,
        "color": db_group.color,
        "description": db_group.description,
        "created_at": db_group.created_at,
        "article_count": 0,
        "systems": [{"id": s.id, "name": s.name} for s in db_group.systems],
    }

@router.patch("/{group_id}/", response_model=schemas.ArticleGroupResponse)
def update_group(
    group_id: int,
    group: schemas.ArticleGroupBase,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    db_group = db.query(models.ArticleGroup).filter(models.ArticleGroup.id == group_id).first()
    if not db_group:
        raise HTTPException(status_code=404, detail="Group not found")
        
    if group.name != db_group.name:
        existing = db.query(models.ArticleGroup).filter(models.ArticleGroup.name == group.name).first()
        if existing:
            raise HTTPException(status_code=400, detail="Group with this name already exists")
            
    db_group.name = group.name
    db_group.color = group.color
    db_group.description = group.description or ""

    # Update system associations
    if group.system_ids is not None:
        db_group.systems = []
        for sys_id in group.system_ids:
            system = db.query(models.System).filter(models.System.id == sys_id).first()
            if system:
                db_group.systems.append(system)
    
    db.commit()
    db.refresh(db_group)
    
    count = db.query(models.Article).filter(
        models.Article.groups.any(models.ArticleGroup.id == db_group.id)
    ).count()
    
    return {
        "id": db_group.id,
        "name": db_group.name,
        "color": db_group.color,
        "description": db_group.description,
        "created_at": db_group.created_at,
        "article_count": count,
        "systems": [{"id": s.id, "name": s.name} for s in db_group.systems],
    }

@router.delete("/{group_id}/")
def delete_group(
    group_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    db_group = db.query(models.ArticleGroup).filter(models.ArticleGroup.id == group_id).first()
    if not db_group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Clear associations first (many-to-many)
    db_group.articles = []
    db_group.systems = []
    db.flush()
    
    db.delete(db_group)
    db.commit()
    
    return {"success": True, "message": "Group deleted successfully"}
