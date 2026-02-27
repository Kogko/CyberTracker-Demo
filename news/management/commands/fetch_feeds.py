from datetime import datetime, timezone as dt_timezone
from typing import Any

import feedparser
from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Article, Source


class Command(BaseCommand):
    help = "ดึงข่าวจากแหล่งข่าวที่เป็น RSS และบันทึกลงฐานข้อมูล"

    def handle(self, *args: Any, **options: Any) -> None:
        sources = Source.objects.filter(source_type=Source.TYPE_RSS)
        if not sources.exists():
            default_sources = [
                # --- แหล่งข่าวไทย ---
                {
                    "name": "TechTalkThai Cybersecurity",
                    "slug": "techtalkthai-cybersecurity",
                    "url": "https://www.techtalkthai.com/cybersecurity/feed/",
                },
                {
                    "name": "TechTalkThai",
                    "slug": "techtalkthai",
                    "url": "https://www.techtalkthai.com/feed/",
                },
                {
                    "name": "NCSA Thailand",
                    "slug": "ncsa-thailand",
                    "url": "https://www.ncsa.or.th/home",
                    "source_type": Source.TYPE_WEB,
                },
                # --- แหล่งข่าวสากล ---
                {
                    "name": "Splunk Security Blog",
                    "slug": "splunk-security-blog",
                    "url": "https://www.splunk.com/en_us/blog/security.xml",
                },
                {
                    "name": "Krebs on Security",
                    "slug": "krebs-on-security",
                    "url": "https://krebsonsecurity.com/feed/",
                },
                {
                    "name": "The Hacker News",
                    "slug": "the-hacker-news",
                    "url": "https://feeds.feedburner.com/TheHackersNews",
                },
                {
                    "name": "BleepingComputer Security",
                    "slug": "bleepingcomputer-news",
                    "url": "https://www.bleepingcomputer.com/feed/",
                },
                {
                    "name": "CISA Advisories",
                    "slug": "cisa-advisories",
                    "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml",
                },
            ]
            for data in default_sources:
                Source.objects.get_or_create(
                    slug=data["slug"],
                    defaults={
                        "name": data["name"],
                        "url": data["url"],
                        "source_type": data.get("source_type", Source.TYPE_RSS),
                    },
                )
            sources = Source.objects.filter(source_type=Source.TYPE_RSS)
            if not sources.exists():
                self.stdout.write("ไม่สามารถสร้างแหล่งข่าวเริ่มต้นสำหรับ RSS ได้")
                return

        created_count = 0
        for source in sources:
            self.stdout.write(f"กำลังดึงข้อมูลจาก {source.name}...")
            feed = feedparser.parse(source.url)
            for entry in feed.entries:
                link = entry.get("link")
                title = entry.get("title") or ""

                if not link or not title:
                    continue

                if Article.objects.filter(source=source, url=link).exists():
                    continue

                published_at = None
                published_struct = entry.get("published_parsed") or entry.get("updated_parsed")
                if isinstance(published_struct, tuple):
                    published_at = timezone.make_aware(
                        datetime(*published_struct[:6]),
                        timezone=dt_timezone.utc,
                    )

                summary = entry.get("summary", "")

                Article.objects.create(
                    source=source,
                    title=title,
                    url=link,
                    published_at=published_at,
                    summary=summary,
                )
                created_count += 1

        self.stdout.write(f"เพิ่มข่าวใหม่จำนวน {created_count} รายการ")
