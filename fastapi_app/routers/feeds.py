"""
ISO 27001 Threat Intelligence — Fetch feeds from all sources
- RSS Feeds (TechTalkThai, Krebs, Hacker News, BleepingComputer, CISA, Splunk)
- ThaiCERT (Web scraping)
- NCSA / สกมช (WordPress API + BeautifulSoup fallback)
- OpenRouter AI Analysis (auto-analyze new articles)
"""
import os
import json
import re
from datetime import datetime, timezone as dt_timezone
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import feedparser
import requests as req
from bs4 import BeautifulSoup

from .. import models, database, dependencies

router = APIRouter()

# ── Default RSS Sources ──
DEFAULT_SOURCES = [
    {"name": "TechTalkThai Cybersecurity", "slug": "techtalkthai-cybersecurity", "url": "https://www.techtalkthai.com/cybersecurity/feed/", "source_type": "rss"},
    {"name": "TechTalkThai", "slug": "techtalkthai", "url": "https://www.techtalkthai.com/feed/", "source_type": "rss"},
    {"name": "Splunk Security Blog", "slug": "splunk-security-blog", "url": "https://www.splunk.com/en_us/blog/security.xml", "source_type": "rss"},
    {"name": "Krebs on Security", "slug": "krebs-on-security", "url": "https://krebsonsecurity.com/feed/", "source_type": "rss"},
    {"name": "The Hacker News", "slug": "the-hacker-news", "url": "https://feeds.feedburner.com/TheHackersNews", "source_type": "rss"},
    {"name": "BleepingComputer Security", "slug": "bleepingcomputer-news", "url": "https://www.bleepingcomputer.com/feed/", "source_type": "rss"},
    {"name": "CISA Advisories", "slug": "cisa-advisories", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml", "source_type": "rss"},
]

# ── Helpers ──

def _read_env_key(key: str) -> str:
    """Read a key from .env file directly (avoids stale env in long-running processes)."""
    from pathlib import Path
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if env_path.exists():
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith(f"{key}="):
                    return line.split("=", 1)[1].strip()
        except Exception:
            pass
    return os.getenv(key, "")


def _strip_html(text: str) -> str:
    """Remove HTML tags from text and return clean plaintext."""
    if not text:
        return ""
    clean = BeautifulSoup(text, "html.parser").get_text(separator=" ")
    return " ".join(clean.split())  # collapse whitespace


def _detect_category_local(title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()
    if "windows" in text: return "windows"
    if "server" in text: return "server"
    if "microsoft" in text or "ms-" in text: return "microsoft"
    if "google" in text or "chrome" in text or "gmail" in text: return "google"
    if "macos" in text or "mac os" in text or "mac " in text or "os x" in text: return "mac"
    if "linux" in text or "ubuntu" in text or "debian" in text or "red hat" in text: return "linux"
    return "unknown"


def _analyze_with_openrouter(article_id: int, db: Session):
    """Call OpenRouter AI to analyze article risk, detect related systems, and generate summary."""
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        return

    api_key = _read_env_key("OPENROUTER_API_KEY")
    if not api_key:
        article.gemini_status = "missing_key"
        article.gemini_error = "OPENROUTER_API_KEY not set"
        db.commit()
        return

    model_name = _read_env_key("OPENROUTER_MODEL")
    fallbacks = _read_env_key("OPENROUTER_MODEL_FALLBACKS")
    model_list = [model_name] if model_name else []
    if fallbacks:
        model_list.extend([m.strip() for m in fallbacks.split(",") if m.strip()])
    if not model_list:
        model_list = ["meta-llama/llama-3.3-70b-instruct", "google/gemma-3-27b-it:free"]

    # Get all system names from DB for AI reference
    all_systems = db.query(models.System).all()
    system_names = [s.name for s in all_systems]
    system_list_str = ", ".join(system_names) if system_names else "DCS, PLC, SCADA, Email, Web Server, Active Directory, Firewall"

    text = (
        f"หัวข้อข่าว: {article.title}\n\n"
        f"เนื้อหาข่าว: {article.summary}\n\n"
        "คุณเป็นผู้เชี่ยวชาญด้านความมั่นคงปลอดภัยไซเบอร์ วิเคราะห์ข่าวนี้โดยระบุ:\n"
        "1. ภัยคุกคามคืออะไร\n"
        "2. ใครหรือระบบอะไรที่ได้รับผลกระทบ\n"
        "3. ควรระวังหรือดำเนินการอย่างไร\n\n"
        "จัดระดับความเสี่ยงเป็นหนึ่งค่าจาก [critical, high, medium, low]:\n"
        "- critical = ภัยคุกคามร้ายแรง กระทบวงกว้าง ต้องดำเนินการทันที (เช่น 0-day, ransomware แพร่กระจาย, data breach ขนาดใหญ่)\n"
        "- high = มีความเสี่ยงสูง ควรเฝ้าระวังและเตรียมรับมือ (เช่น ช่องโหว่ที่มี exploit แล้ว)\n"
        "- medium = ภัยคุกคามระดับกลาง ควรติดตาม (เช่น ช่องโหว่ที่ยังไม่มี exploit)\n"
        "- low = ความเสี่ยงต่ำ เป็นข่าวทั่วไป (เช่น ข่าวเทคโนโลยี ไม่ใช่ภัยคุกคามโดยตรง)\n\n"
        f"ระบบที่มีในองค์กร: [{system_list_str}]\n"
        "ให้ระบุว่าข่าวนี้เกี่ยวข้องกับระบบใดบ้างจากรายการข้างต้น\n\n"
        "ตอบกลับเป็น JSON ภาษาไทยสั้นกระชับ:\n"
        '{"summary": "วิเคราะห์ความเสี่ยง 2-3 ประโยค", "risk_level": "high", "related_systems": ["Email", "SCADA"]}'
    )

    article.gemini_status = "pending"
    article.gemini_error = ""
    db.commit()

    for model in model_list:
        try:
            response = req.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "คุณเป็นผู้เชี่ยวชาญด้านความมั่นคงปลอดภัยไซเบอร์ ตามมาตรฐาน ISO 27001 วิเคราะห์ข่าวภัยคุกคามและระบุระบบที่เกี่ยวข้อง"},
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.2,
                },
                timeout=30,
            )
        except Exception as exc:
            continue

        if response.status_code != 200:
            continue

        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            continue

        raw = str((choices[0].get("message") or {}).get("content") or "").strip()

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            json_match = re.search(r'\{[^}]+\}', raw, re.DOTALL)
            if json_match:
                try:
                    result = json.loads(json_match.group())
                except json.JSONDecodeError:
                    result = {"summary": raw, "risk_level": "medium", "related_systems": []}
            else:
                result = {"summary": raw, "risk_level": "medium", "related_systems": []}

        article.gemini_summary = result.get("summary", "")
        risk = result.get("risk_level", "medium").lower().strip()
        article.gemini_risk_level = risk if risk in {"critical", "high", "medium", "low"} else "medium"
        article.gemini_status = "done"
        article.gemini_error = ""

        # Auto-associate detected systems with article
        related_system_names = result.get("related_systems", [])
        matched_systems = []
        if isinstance(related_system_names, list) and related_system_names:
            for sys_name in related_system_names:
                system = db.query(models.System).filter(
                    models.System.name.ilike(sys_name.strip())
                ).first()
                if system and system not in article.systems:
                    article.systems.append(system)
                if system:
                    matched_systems.append(system)

        # Auto-assign article to groups that contain matched systems
        if matched_systems:
            all_groups = db.query(models.ArticleGroup).all()
            for grp in all_groups:
                group_system_ids = {s.id for s in grp.systems}
                if any(s.id in group_system_ids for s in matched_systems):
                    if grp not in article.groups:
                        article.groups.append(grp)

        db.commit()
        return

    article.gemini_status = "error"
    article.gemini_error = "All models failed"
    db.commit()


# ── 1. RSS Feeds ──

def _fetch_rss_feeds(db: Session) -> int:
    """Fetch articles from RSS sources (TechTalkThai, Krebs, HackerNews, etc.)"""
    sources = db.query(models.Source).filter(models.Source.source_type == "rss").all()

    if not sources:
        for data in DEFAULT_SOURCES:
            existing = db.query(models.Source).filter(models.Source.slug == data["slug"]).first()
            if not existing:
                db.add(models.Source(**data))
        db.commit()
        sources = db.query(models.Source).filter(models.Source.source_type == "rss").all()

    created_count = 0
    for source in sources:
        try:
            feed = feedparser.parse(source.url)
            for entry in feed.entries:
                link = entry.get("link")
                title = entry.get("title") or ""
                if not link or not title:
                    continue

                existing = db.query(models.Article).filter(
                    models.Article.source_id == source.id, models.Article.url == link
                ).first()
                if existing:
                    continue

                published_at = None
                ps = entry.get("published_parsed") or entry.get("updated_parsed")
                if isinstance(ps, tuple):
                    published_at = datetime(*ps[:6], tzinfo=dt_timezone.utc)

                summary = _strip_html(entry.get("summary", ""))
                category = _detect_category_local(title, summary)

                db.add(models.Article(
                    source_id=source.id, title=title, url=link,
                    published_at=published_at, summary=summary, category=category,
                ))
                created_count += 1
        except Exception:
            continue

    db.commit()
    return created_count


# ── 2. ThaiCERT (Web Scraping) ──

def _fetch_thaicert(db: Session) -> int:
    """Scrape ThaiCERT website for cybersecurity threat advisories."""
    source = db.query(models.Source).filter(models.Source.slug == "thaicert").first()
    if not source:
        source = models.Source(
            name="ThaiCERT", slug="thaicert",
            url="https://www.thaicert.or.th/", source_type="web"
        )
        db.add(source)
        db.commit()
        db.refresh(source)

    try:
        response = req.get(source.url, timeout=20, headers={
            "User-Agent": "Mozilla/5.0 CyberTracker/1.0 ISO27001"
        })
        response.raise_for_status()
    except Exception:
        return 0

    soup = BeautifulSoup(response.text, "html.parser")
    links = []
    for anchor in soup.find_all("a"):
        href = anchor.get("href")
        text = (anchor.get_text() or "").strip()
        if not href or not text:
            continue
        if "ประจำวัน" not in text and "ภัยคุกคาม" not in text:
            continue
        if href.startswith("#"):
            continue
        links.append((text, href))

    created_count = 0
    for title, href in links:
        url = f"https://www.thaicert.or.th{href}" if href.startswith("/") else href

        existing = db.query(models.Article).filter(
            models.Article.source_id == source.id, models.Article.url == url
        ).first()
        if existing:
            continue

        category = _detect_category_local(title, "")
        db.add(models.Article(
            source_id=source.id, title=title, url=url,
            published_at=datetime.now(dt_timezone.utc), summary="", category=category,
        ))
        created_count += 1

    db.commit()
    return created_count


# ── 3. NCSA / สกมช (WordPress API + BS4 fallback) ──

NCSA_URLS = [
    {"url": "https://www.ncsa.or.th/category/advisory/", "name": "สกมช Advisory"},
    {"url": "https://www.ncsa.or.th/category/cybernews/", "name": "สกมช Cyber News"},
]

def _fetch_ncsa(db: Session) -> int:
    """Fetch from NCSA (สกมช) via WordPress REST API, with BeautifulSoup fallback."""
    source = db.query(models.Source).filter(models.Source.slug == "ncsa-thailand").first()
    if not source:
        source = models.Source(
            name="สกมช (NCSA Thailand)", slug="ncsa-thailand",
            url="https://www.ncsa.or.th/", source_type="web"
        )
        db.add(source)
        db.commit()
        db.refresh(source)

    created_count = 0

    # Try WordPress REST API first
    api_endpoints = [
        "https://www.ncsa.or.th/wp-json/wp/v2/posts?categories=advisory&per_page=20",
        "https://www.ncsa.or.th/wp-json/wp/v2/posts?per_page=20",
    ]

    for api_url in api_endpoints:
        try:
            resp = req.get(api_url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 CyberTracker/1.0 ISO27001"
            })
            if resp.status_code == 200 and "application/json" in resp.headers.get("content-type", ""):
                posts = resp.json()
                if isinstance(posts, list):
                    for post in posts:
                        title = post.get("title", {}).get("rendered", "").strip()
                        link = post.get("link", "")
                        excerpt = post.get("excerpt", {}).get("rendered", "")

                        if not title or not link:
                            continue
                        existing = db.query(models.Article).filter(
                            models.Article.source_id == source.id, models.Article.url == link
                        ).first()
                        if existing:
                            continue

                        clean_excerpt = BeautifulSoup(excerpt, "html.parser").get_text().strip()
                        category = _detect_category_local(title, clean_excerpt)

                        db.add(models.Article(
                            source_id=source.id, title=title, url=link,
                            published_at=datetime.now(dt_timezone.utc),
                            summary=clean_excerpt[:500], category=category,
                        ))
                        created_count += 1
                    if created_count > 0:
                        db.commit()
                        return created_count
        except Exception:
            continue

    # Fallback: BeautifulSoup scraping
    for page_info in NCSA_URLS:
        try:
            resp = req.get(page_info["url"], timeout=20, headers={
                "User-Agent": "Mozilla/5.0 CyberTracker/1.0 ISO27001"
            })
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            for anchor in soup.find_all("a"):
                href = anchor.get("href")
                text = (anchor.get_text() or "").strip()

                if not href or not text or len(text) < 10:
                    continue
                if href.startswith("#") or href.startswith("javascript"):
                    continue
                if "ncsa.or.th" not in href and not href.startswith("/"):
                    continue

                url = f"https://www.ncsa.or.th{href}" if href.startswith("/") else href

                existing = db.query(models.Article).filter(
                    models.Article.source_id == source.id, models.Article.url == url
                ).first()
                if existing:
                    continue

                category = _detect_category_local(text, "")
                db.add(models.Article(
                    source_id=source.id, title=text[:200], url=url,
                    published_at=datetime.now(dt_timezone.utc),
                    summary="", category=category,
                ))
                created_count += 1
        except Exception:
            continue

    db.commit()
    return created_count


# ── API Endpoint ──

@router.post("/fetch/")
def fetch_feeds(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    ISO 27001 Threat Intelligence — ดึงข่าวจากทุกแหล่ง
    1. RSS Feeds (TechTalkThai, Krebs, HackerNews, BleepingComputer, CISA, Splunk)
    2. ThaiCERT (Web scraping)
    3. NCSA / สกมช (WordPress API + scraping fallback)
    4. AI Analysis (OpenRouter — วิเคราะห์ข่าวใหม่อัตโนมัติ)
    """
    results = {"rss": 0, "thaicert": 0, "ncsa": 0, "ai_analyzed": 0, "errors": []}

    # 1. RSS Feeds
    try:
        results["rss"] = _fetch_rss_feeds(db)
    except Exception as e:
        results["errors"].append(f"RSS: {str(e)}")

    # 2. ThaiCERT
    try:
        results["thaicert"] = _fetch_thaicert(db)
    except Exception as e:
        results["errors"].append(f"ThaiCERT: {str(e)}")

    # 3. NCSA / สกมช
    try:
        results["ncsa"] = _fetch_ncsa(db)
    except Exception as e:
        results["errors"].append(f"NCSA: {str(e)}")

    total_new = results["rss"] + results["thaicert"] + results["ncsa"]

    # 4. AI Analysis for unanalyzed articles (up to 20)
    new_articles = db.query(models.Article).filter(
        models.Article.gemini_status.in_(["", None])
    ).order_by(models.Article.created_at.desc()).limit(20).all()

    for article in new_articles:
        try:
            _analyze_with_openrouter(article.id, db)
            results["ai_analyzed"] += 1
        except Exception:
            continue

    # Log usage
    log = models.UsageLog(
        action="fetch_all_iso27001",
        user_name=current_user.username,
        detail=f"RSS: {results['rss']}, ThaiCERT: {results['thaicert']}, NCSA: {results['ncsa']}, AI: {results['ai_analyzed']}"
    )
    db.add(log)
    db.commit()

    return {
        "success": True,
        "message": (
            f"🛡️ ISO 27001 Threat Intelligence\n"
            f"📡 RSS: +{results['rss']} ข่าว\n"
            f"🇹🇭 ThaiCERT: +{results['thaicert']} ข่าว\n"
            f"🏛️ สกมช (NCSA): +{results['ncsa']} ข่าว\n"
            f"🤖 AI วิเคราะห์: {results['ai_analyzed']} รายการ\n"
            f"📊 รวมข่าวใหม่: {total_new} รายการ"
        ),
        "details": results
    }


from fastapi import Query as FastQuery

@router.post("/reanalyze/")
def reanalyze_articles(
    limit: int = FastQuery(default=20, le=50),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(dependencies.get_current_user)
):
    """
    Re-analyze articles with AI to detect related systems.
    Also auto-assigns groups based on existing system associations.
    """
    from sqlalchemy import func
    from sqlalchemy.orm import joinedload

    # Step 1: Auto-assign groups for articles that ALREADY have systems but no groups
    all_groups = db.query(models.ArticleGroup).options(
        joinedload(models.ArticleGroup.systems)
    ).all()

    articles_with_systems = db.query(models.Article).options(
        joinedload(models.Article.systems),
        joinedload(models.Article.groups)
    ).filter(models.Article.systems.any()).all()

    groups_assigned = 0
    for article in articles_with_systems:
        article_system_ids = {s.id for s in article.systems}
        for grp in all_groups:
            group_system_ids = {s.id for s in grp.systems}
            if article_system_ids & group_system_ids:  # intersection
                if grp not in article.groups:
                    article.groups.append(grp)
                    groups_assigned += 1
    db.commit()

    # Step 2: Re-analyze articles with NO systems yet
    articles_no_systems = db.query(models.Article).outerjoin(
        models.article_systems
    ).group_by(models.Article.id).having(
        func.count(models.article_systems.c.system_id) == 0
    ).order_by(models.Article.published_at.desc()).limit(limit).all()

    analyzed = 0
    errors = 0
    for article in articles_no_systems:
        try:
            _analyze_with_openrouter(article.id, db)
            analyzed += 1
        except Exception:
            errors += 1
            continue

    # Log usage
    log = models.UsageLog(
        action="reanalyze_articles",
        user_name=current_user.username,
        detail=f"Re-analyzed {analyzed} articles, {errors} errors, {groups_assigned} groups assigned"
    )
    db.add(log)
    db.commit()

    return {
        "success": True,
        "message": f"🤖 วิเคราะห์ใหม่ {analyzed} ข่าว สำเร็จ\n📁 จัดกลุ่มอัตโนมัติ {groups_assigned} รายการ",
        "analyzed": analyzed,
        "errors": errors,
        "groups_assigned": groups_assigned,
    }

