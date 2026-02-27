from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import schemas, models, database, dependencies

router = APIRouter()

@router.get("/", response_model=List[schemas.SystemResponse])
def get_systems(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    systems = db.query(models.System).order_by(models.System.name).all()
    results = []
    for s in systems:
        count = db.query(models.Article).filter(
            models.Article.systems.any(models.System.id == s.id)
        ).count()
        results.append({
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "article_count": count
        })
    return results

@router.post("/", response_model=schemas.SystemResponse)
def create_system(
    system: schemas.SystemBase,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    db_system = models.System(**system.dict())
    db.add(db_system)
    db.commit()
    db.refresh(db_system)
    
    return {
        "id": db_system.id,
        "name": db_system.name,
        "description": db_system.description,
        "article_count": 0
    }

@router.patch("/{system_id}/", response_model=schemas.SystemResponse)
def update_system(
    system_id: int,
    system: schemas.SystemBase,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    db_system = db.query(models.System).filter(models.System.id == system_id).first()
    if not db_system:
        raise HTTPException(status_code=404, detail="System not found")
        
    db_system.name = system.name
    db_system.description = system.description
    
    db.commit()
    db.refresh(db_system)
    
    count = db.query(models.Article).filter(
        models.Article.systems.any(models.System.id == db_system.id)
    ).count()
    
    return {
        "id": db_system.id,
        "name": db_system.name,
        "description": db_system.description,
        "article_count": count
    }

@router.delete("/{system_id}/")
def delete_system(
    system_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    db_system = db.query(models.System).filter(models.System.id == system_id).first()
    if not db_system:
        raise HTTPException(status_code=404, detail="System not found")
    
    # Clear associations first (many-to-many)
    db_system.articles = []
    db_system.groups = []
    db.flush()
    
    db.delete(db_system)
    db.commit()
    
    return {"success": True, "message": "System deleted successfully"}
