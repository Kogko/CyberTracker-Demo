from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# Common responses
class SuccessResponse(BaseModel):
    success: bool = True
    message: str = "Operation successful"

# Auth
class LoginRequest(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    first_name: Optional[str] = ""
    last_name: Optional[str] = ""
    email: Optional[str] = ""
    department: str = ""

# Source
class SourceBase(BaseModel):
    name: str
    slug: str
    url: str
    source_type: str

class SourceResponse(SourceBase):
    id: int
    article_count: int = 0
    class Config:
        from_attributes = True

# Systems
class SystemBase(BaseModel):
    name: str
    description: Optional[str] = ""

class SystemResponse(SystemBase):
    id: int
    article_count: int = 0
    class Config:
        from_attributes = True

# Groups
class ArticleGroupBase(BaseModel):
    name: str
    color: str = "#3b82f6"
    description: Optional[str] = ""
    system_ids: Optional[List[int]] = None

class ArticleGroupSystemItem(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True

class ArticleGroupResponse(ArticleGroupBase):
    id: int
    article_count: int = 0
    created_at: datetime
    systems: List[ArticleGroupSystemItem] = []
    class Config:
        from_attributes = True

# Review
class ReviewBase(BaseModel):
    status: str
    reviewer_name: str
    action_note: Optional[str] = ""

class ReviewResponse(ReviewBase):
    id: int
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class ReviewUpdate(BaseModel):
    status: Optional[str] = None
    reviewer_name: Optional[str] = None
    action_note: Optional[str] = None
    is_related_to_plant: Optional[bool] = None
    system_ids: Optional[List[int]] = None

# Articles
class ArticleListResponse(BaseModel):
    id: int
    title: str
    url: str
    summary: str
    severity: str
    cve_id: str
    category: str
    risk_level: str
    risk_score: int
    source_name: str
    source_slug: str
    review_status: Optional[str] = None
    groups: List[dict]
    systems: List[dict] = []
    published_at: Optional[datetime]
    created_at: datetime
    class Config:
        from_attributes = True

class ArticleDetailResponse(BaseModel):
    id: int
    title: str
    url: str
    summary: str
    content: Optional[str] = "" # Mapping to summary for now
    severity: str
    cve_id: str
    cvss_score: str = "" # Add logic later
    category: str
    affected_products: str = ""
    risk_level: str
    risk_score: int
    ai_analysis: str = "" # Mapping to gemini_summary
    source: Optional[SourceResponse]
    systems: List[SystemResponse]
    groups: List[ArticleGroupResponse]
    review: Optional[ReviewResponse]
    published_at: Optional[datetime]
    created_at: datetime
    class Config:
        from_attributes = True

# Pagination wrapper
class PaginatedArticleResponse(BaseModel):
    count: int
    next: Optional[str] = None
    previous: Optional[str] = None
    results: List[ArticleListResponse]
