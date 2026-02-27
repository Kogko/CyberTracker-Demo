from typing import Any

import requests
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Article, Source


class Command(BaseCommand):
    help = "ดึงข่าวจาก สกมช (NCSA) และบันทึกลงฐานข้อมูล"

    NCSA_URLS = [
        {
            "url": "https://www.ncsa.or.th/category/advisory/",
            "name": "สกมช Advisory",
        },
        {
            "url": "https://www.ncsa.or.th/category/cybernews/",
            "name": "สกมช Cyber News",
        },
    ]

    def handle(self, *args: Any, **options: Any) -> None:
        source, _ = Source.objects.get_or_create(
            slug="ncsa-thailand",
            defaults={
                "name": "สกมช (NCSA Thailand)",
                "url": "https://www.ncsa.or.th/",
                "source_type": Source.TYPE_WEB,
            },
        )

        # NCSA is a React SPA — try fetching their JSON API instead
        created_count = 0

        # Try the NCSA WordPress REST API (some NCSA pages still serve via WP)
        api_endpoints = [
            "https://www.ncsa.or.th/wp-json/wp/v2/posts?categories=advisory&per_page=20",
            "https://www.ncsa.or.th/wp-json/wp/v2/posts?per_page=20",
        ]

        for api_url in api_endpoints:
            try:
                resp = requests.get(api_url, timeout=15, headers={
                    "User-Agent": "Mozilla/5.0 CyberTracker/1.0"
                })
                if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("application/json"):
                    posts = resp.json()
                    if isinstance(posts, list):
                        for post in posts:
                            title = post.get("title", {}).get("rendered", "").strip()
                            link = post.get("link", "")
                            excerpt = post.get("excerpt", {}).get("rendered", "")
                            
                            if not title or not link:
                                continue
                            if Article.objects.filter(source=source, url=link).exists():
                                continue
                            
                            # Clean HTML from excerpt
                            clean_excerpt = BeautifulSoup(excerpt, "html.parser").get_text().strip()
                            
                            Article.objects.create(
                                source=source,
                                title=title,
                                url=link,
                                published_at=timezone.now(),
                                summary=clean_excerpt[:500],
                            )
                            created_count += 1
                        if created_count > 0:
                            self.stdout.write(self.style.SUCCESS(
                                f"เพิ่มข่าวจาก สกมช (API) จำนวน {created_count} รายการ"
                            ))
                            return
            except Exception as exc:
                self.stdout.write(f"  API ไม่สำเร็จ: {exc}")

        # Fallback: try BeautifulSoup scraping
        for page_info in self.NCSA_URLS:
            try:
                resp = requests.get(page_info["url"], timeout=20, headers={
                    "User-Agent": "Mozilla/5.0 CyberTracker/1.0"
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
                    # Only keep advisory/news-related links
                    if "ncsa.or.th" not in href and not href.startswith("/"):
                        continue

                    if href.startswith("/"):
                        url = f"https://www.ncsa.or.th{href}"
                    else:
                        url = href

                    if Article.objects.filter(source=source, url=url).exists():
                        continue

                    Article.objects.create(
                        source=source,
                        title=text[:200],
                        url=url,
                        published_at=timezone.now(),
                        summary="",
                    )
                    created_count += 1

            except Exception as exc:
                self.stdout.write(self.style.ERROR(
                    f"ดึงข้อมูลจาก {page_info['name']} ไม่สำเร็จ: {exc}"
                ))

        self.stdout.write(f"เพิ่มข่าวจาก สกมช จำนวน {created_count} รายการ")
