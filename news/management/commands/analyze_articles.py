import time
import logging
from datetime import timedelta
from typing import Any

from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Article

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "วิเคราะห์ความเสี่ยงของข่าวด้วย AI (OpenRouter) ในเบื้องหลัง"

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help="จำนวนบทความสูงสุดที่จะวิเคราะห์ต่อรอบ (ค่าเริ่มต้น: 20)",
        )
        parser.add_argument(
            "--loop",
            action="store_true",
            help="รันวนซ้ำทุก 1 ชั่วโมง",
        )
        parser.add_argument(
            "--interval",
            type=int,
            default=3600,
            help="ระยะเวลาระหว่างรอบ (วินาที) เมื่อใช้ --loop (ค่าเริ่มต้น: 3600)",
        )
        parser.add_argument(
            "--delay",
            type=int,
            default=10,
            help="หน่วงเวลาระหว่างบทความ (วินาที) เพื่อป้องกัน rate-limit (ค่าเริ่มต้น: 10)",
        )
        parser.add_argument(
            "--retry-failed",
            action="store_true",
            help="วิเคราะห์ซ้ำบทความที่เคย failed ด้วย",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        limit = options["limit"]
        loop = options["loop"]
        interval = options["interval"]
        delay = options["delay"]
        retry_failed = options["retry_failed"]

        self.stdout.write(self.style.SUCCESS(
            f"🚀 เริ่มระบบวิเคราะห์ AI — limit={limit}, delay={delay}s, "
            f"loop={'ทุก ' + str(interval) + ' วินาที' if loop else 'ไม่วนซ้ำ'}"
        ))

        while True:
            self._run_batch(limit, delay, retry_failed)

            if not loop:
                break

            next_run = timezone.localtime() + timedelta(seconds=interval)
            self.stdout.write(self.style.WARNING(
                f"\n⏰ รอบถัดไป: {next_run.strftime('%H:%M:%S')} "
                f"(อีก {interval} วินาที)"
            ))
            try:
                time.sleep(interval)
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("\n🛑 หยุดการทำงาน"))
                break

    def _run_batch(self, limit: int, delay: int, retry_failed: bool) -> None:
        self.stdout.write(f"\n{'='*50}")
        self.stdout.write(f"📊 เริ่มรอบใหม่: {timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')}")
        self.stdout.write(f"{'='*50}")

        # Find articles that need analysis
        queryset = Article.objects.exclude(gemini_status="success")

        if not retry_failed:
            queryset = queryset.exclude(gemini_status="failed")

        # Prioritize newest articles first
        articles = list(
            queryset.order_by("-published_at", "-created_at")[:limit]
        )

        if not articles:
            self.stdout.write(self.style.SUCCESS("✅ ไม่มีบทความที่ต้องวิเคราะห์"))
            return

        total = len(articles)
        success_count = 0
        fail_count = 0
        consecutive_rate_limits = 0

        for idx, article in enumerate(articles, 1):
            self.stdout.write(
                f"\n[{idx}/{total}] 🔍 วิเคราะห์: {article.title[:60]}..."
            )

            try:
                result = article.analyze_with_openrouter()

                if result:
                    risk = result.get("risk_level", "unknown")
                    summary_preview = result.get("summary", "")[:80]
                    self.stdout.write(self.style.SUCCESS(
                        f"  ✅ ระดับความเสี่ยง: {risk.upper()}"
                    ))
                    self.stdout.write(f"  📝 {summary_preview}...")
                    success_count += 1
                    consecutive_rate_limits = 0  # Reset on success
                else:
                    article.refresh_from_db(fields=["gemini_status", "gemini_error"])
                    error_msg = article.gemini_error or ""
                    self.stdout.write(self.style.ERROR(
                        f"  ❌ ล้มเหลว: {error_msg[:100]}"
                    ))
                    fail_count += 1

                    # Check if it's a rate-limit error
                    if "429" in error_msg or "rate limit" in error_msg.lower():
                        consecutive_rate_limits += 1
                        if consecutive_rate_limits >= 3:
                            # Too many rate limits in a row, wait longer
                            wait_time = min(60 * consecutive_rate_limits, 300)
                            self.stdout.write(self.style.WARNING(
                                f"  ⏳ Rate limit ติดต่อกัน {consecutive_rate_limits} ครั้ง — "
                                f"รอ {wait_time} วินาที..."
                            ))
                            time.sleep(wait_time)
                            continue

            except Exception as exc:
                self.stdout.write(self.style.ERROR(
                    f"  ❌ Exception: {exc}"
                ))
                fail_count += 1

            # Delay between requests to avoid rate-limiting
            if idx < total:
                time.sleep(delay)

        self.stdout.write(f"\n{'='*50}")
        self.stdout.write(self.style.SUCCESS(
            f"📈 สรุป: สำเร็จ {success_count}/{total}, "
            f"ล้มเหลว {fail_count}/{total}"
        ))
