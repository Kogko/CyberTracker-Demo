from datetime import datetime
from typing import Any

import requests
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Article, Source


class Command(BaseCommand):
    help = "ดึงข่าวจากหน้าเว็บ ThaiCERT และบันทึกลงฐานข้อมูล"

    def handle(self, *args: Any, **options: Any) -> None:
        source, _ = Source.objects.get_or_create(
            slug="thaicert",
            defaults={
                "name": "ThaiCERT",
                "url": "https://www.thaicert.or.th/",
                "source_type": Source.TYPE_WEB,
            },
        )

        response = requests.get(source.url, timeout=20)
        response.raise_for_status()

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
            if href.startswith("/"):
                url = f"https://www.thaicert.or.th{href}"
            else:
                url = href

            if Article.objects.filter(source=source, url=url).exists():
                continue

            published_at = timezone.now()

            Article.objects.create(
                source=source,
                title=title,
                url=url,
                published_at=published_at,
                summary="",
            )
            created_count += 1

        self.stdout.write(f"เพิ่มข่าวจาก ThaiCERT จำนวน {created_count} รายการ")

