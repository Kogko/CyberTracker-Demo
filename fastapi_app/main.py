from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import auth, dashboard, articles, reviews, groups, systems, sources, feeds, export

app = FastAPI(title="Cyber Tracker API", version="2.0")

# CORS setup for React (Vite proxy will route from 5173 to 8080)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In dev allow all, or ["http://localhost:5173", "http://127.0.0.1:5173"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Cyber Tracker FastAPI Backend"}

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(articles.router, prefix="/api/articles", tags=["articles"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["reviews"])
app.include_router(groups.router, prefix="/api/groups", tags=["groups"])
app.include_router(systems.router, prefix="/api/systems", tags=["systems"])
app.include_router(sources.router, prefix="/api/sources", tags=["sources"])
app.include_router(feeds.router, prefix="/api/feeds", tags=["feeds"])
app.include_router(export.router, prefix="/api/export", tags=["export"])
