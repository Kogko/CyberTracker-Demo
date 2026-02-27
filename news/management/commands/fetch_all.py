from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "ดึงข่าวจากทุกแหล่งข่าว (RSS, ThaiCERT, สกมช) "
        "และวิเคราะห์ AI ครบจบในคำสั่งเดียว — ISO 27001 Threat Intelligence"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--analyze",
            action="store_true",
            help="วิเคราะห์ AI หลังดึงข่าวเสร็จ",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help="จำนวนบทความที่จะวิเคราะห์ AI (ค่าเริ่มต้น: 20)",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write(self.style.SUCCESS(
            "🛡️  ISO 27001 Threat Intelligence — ดึงข่าวทุกแหล่ง"
        ))
        self.stdout.write(self.style.SUCCESS("=" * 50))

        # 1. RSS Feeds (TechTalkThai, Krebs, Hacker News, BleepingComputer, CISA)
        self.stdout.write(self.style.WARNING("\n📡 [1/3] ดึงข่าวจาก RSS Feeds..."))
        try:
            call_command("fetch_feeds", stdout=self.stdout, stderr=self.stderr)
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"  ❌ RSS error: {exc}"))

        # 2. ThaiCERT
        self.stdout.write(self.style.WARNING("\n🇹🇭 [2/3] ดึงข่าวจาก ThaiCERT..."))
        try:
            call_command("fetch_thaicert", stdout=self.stdout, stderr=self.stderr)
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"  ❌ ThaiCERT error: {exc}"))

        # 3. NCSA (สกมช)
        self.stdout.write(self.style.WARNING("\n🏛️  [3/3] ดึงข่าวจาก สกมช (NCSA)..."))
        try:
            call_command("fetch_ncsa", stdout=self.stdout, stderr=self.stderr)
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"  ❌ NCSA error: {exc}"))

        self.stdout.write(self.style.SUCCESS("\n✅ ดึงข่าวทุกแหล่งเสร็จสิ้น"))

        # 4. AI Analysis (optional)
        if options["analyze"]:
            limit = options["limit"]
            self.stdout.write(self.style.WARNING(
                f"\n🤖 วิเคราะห์ AI สำหรับข่าวใหม่ (สูงสุด {limit} รายการ)..."
            ))
            try:
                call_command(
                    "analyze_articles",
                    limit=limit,
                    retry_failed=True,
                    stdout=self.stdout,
                    stderr=self.stderr,
                )
            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"  ❌ AI error: {exc}"))

        self.stdout.write(self.style.SUCCESS("\n🎉 เสร็จสิ้นทั้งหมด"))
