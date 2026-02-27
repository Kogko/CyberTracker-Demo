import os
import json
from typing import Optional

import requests
from django.db import models


class Source(models.Model):
    TYPE_RSS = "rss"
    TYPE_API = "api"
    TYPE_WEB = "web"

    TYPE_CHOICES = [
        (TYPE_RSS, "RSS"),
        (TYPE_API, "API"),
        (TYPE_WEB, "Web"),
    ]

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    url = models.URLField()
    source_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_RSS)

    def __str__(self) -> str:
        return self.name


class System(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.name


class ArticleGroup(models.Model):
    """User-defined groups/tags for organizing articles"""
    COLOR_CHOICES = [
        ("#ef4444", "แดง"),
        ("#f59e0b", "ส้ม"),
        ("#3b82f6", "น้ำเงิน"),
        ("#22c55e", "เขียว"),
        ("#a855f7", "ม่วง"),
        ("#ec4899", "ชมพู"),
        ("#14b8a6", "เขียวมรกต"),
        ("#6366f1", "ม่วงคราม"),
        ("#64748b", "เทา"),
    ]
    name = models.CharField(max_length=100, unique=True)
    color = models.CharField(max_length=10, default="#3b82f6", choices=COLOR_CHOICES)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Article(models.Model):
    CATEGORY_WINDOWS = "windows"
    CATEGORY_SERVER = "server"
    CATEGORY_MICROSOFT = "microsoft"
    CATEGORY_GOOGLE = "google"
    CATEGORY_MAC = "mac"
    CATEGORY_LINUX = "linux"
    CATEGORY_UNKNOWN = "unknown"

    CATEGORY_CHOICES = [
        (CATEGORY_WINDOWS, "Windows"),
        (CATEGORY_SERVER, "Server"),
        (CATEGORY_MICROSOFT, "Microsoft"),
        (CATEGORY_GOOGLE, "Google"),
        (CATEGORY_MAC, "Mac"),
        (CATEGORY_LINUX, "Linux"),
        (CATEGORY_UNKNOWN, "Unknown"),
    ]

    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="articles")
    title = models.CharField(max_length=500)
    url = models.URLField()
    published_at = models.DateTimeField(null=True, blank=True)
    summary = models.TextField(blank=True)
    gemini_summary = models.TextField(blank=True)
    gemini_risk_level = models.CharField(max_length=20, blank=True)
    gemini_status = models.CharField(max_length=20, blank=True)
    gemini_error = models.TextField(blank=True)
    cve_id = models.CharField(max_length=100, blank=True)
    severity = models.CharField(max_length=50, blank=True)
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_UNKNOWN,
    )
    systems = models.ManyToManyField(System, related_name="articles", blank=True)
    groups = models.ManyToManyField(ArticleGroup, related_name="articles", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.title

    def detect_category_local(self) -> str:
        text = f"{self.title} {self.summary}".lower()

        if "windows" in text:
            return self.CATEGORY_WINDOWS
        if "server" in text:
            return self.CATEGORY_SERVER
        if "microsoft" in text or "ms-" in text:
            return self.CATEGORY_MICROSOFT
        if "google" in text or "chrome" in text or "gmail" in text:
            return self.CATEGORY_GOOGLE
        if "macos" in text or "mac os" in text or "mac " in text or "os x" in text:
            return self.CATEGORY_MAC
        if "linux" in text or "ubuntu" in text or "debian" in text or "red hat" in text:
            return self.CATEGORY_LINUX

        return self.CATEGORY_UNKNOWN

    def _get_openrouter_models(self) -> list[str]:
        # Read from .env file directly to avoid stale environment variables in long-running processes
        from pathlib import Path
        import os
        
        env_path = Path(__file__).resolve().parent.parent / ".env"
        primary = ""
        fallbacks = ""
        
        if env_path.exists():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("OPENROUTER_MODEL="):
                        primary = line.split("=", 1)[1].strip()
                    elif line.startswith("OPENROUTER_MODEL_FALLBACKS="):
                        fallbacks = line.split("=", 1)[1].strip()
            except Exception:
                pass
                
        # Fallback to os.environ if not found in .env
        primary = primary or (os.getenv("OPENROUTER_MODEL") or "").strip()
        if not primary:
            primary = "meta-llama/llama-3.3-70b-instruct:free"
            
        fallback_raw = fallbacks or (os.getenv("OPENROUTER_MODEL_FALLBACKS") or "")
        fallback_list = [item.strip() for item in fallback_raw.split(",") if item.strip()]
        
        models = [primary, *fallback_list]
        seen = set()
        ordered: list[str] = []
        for model in models:
            if model in seen:
                continue
            seen.add(model)
            ordered.append(model)
        return ordered

    def detect_category_with_openrouter(self) -> Optional[str]:
        api_key = os.getenv("OPENROUTER_API_KEY")
        models = self._get_openrouter_models()

        if not api_key:
            return None

        text = (
            f"หัวข้อข่าว: {self.title}\n\n"
            f"สรุปข่าว: {self.summary}\n\n"
            "ให้คุณจัดหมวดหมู่ข่าวนี้เป็นหนึ่งค่าจากรายการต่อไปนี้เท่านั้น "
            "[windows, server, microsoft, google, mac, linux, unknown] "
            "ตอบกลับเฉพาะตัวเลือกเป็นภาษาอังกฤษตัวพิมพ์เล็กหนึ่งคำเท่านั้น"
        )

        retryable_statuses = {429, 502, 503}
        for model_name in models:
            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model_name,
                        "messages": [
                            {
                                "role": "system",
                                "content": "คุณเป็นผู้ช่วยจัดหมวดหมู่ข่าวไซเบอร์",
                            },
                            {"role": "user", "content": text},
                        ],
                        "temperature": 0,
                    },
                    timeout=15,
                )
                if response.status_code != 200:
                    if response.status_code in retryable_statuses:
                        continue
                    return None
                data = response.json()
                choices = data.get("choices") or []
                if not choices:
                    continue
                message = choices[0].get("message") or {}
                raw = str(message.get("content") or "").strip().lower()
                value = raw.split()[0] if raw else ""
                allowed = {
                    self.CATEGORY_WINDOWS,
                    self.CATEGORY_SERVER,
                    self.CATEGORY_MICROSOFT,
                    self.CATEGORY_GOOGLE,
                    self.CATEGORY_MAC,
                    self.CATEGORY_LINUX,
                    self.CATEGORY_UNKNOWN,
                }
                if value in allowed:
                    return value
            except Exception:
                continue

        return None

    def analyze_with_openrouter(self) -> Optional[dict]:
        from pathlib import Path
        
        # Read API key from .env directly to avoid stale env in long-running processes
        api_key = ""
        env_path = Path(__file__).resolve().parent.parent / ".env"
        if env_path.exists():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("OPENROUTER_API_KEY="):
                        api_key = line.split("=", 1)[1].strip()
                        break
            except Exception:
                pass
        api_key = api_key or os.getenv("OPENROUTER_API_KEY") or ""
        models = self._get_openrouter_models()

        if not api_key:
            self.gemini_status = "missing_key"
            self.gemini_error = "OPENROUTER_API_KEY not set"
            self.save(update_fields=["gemini_status", "gemini_error"])
            return None

        text = (
            f"หัวข้อข่าว: {self.title}\n\n"
            f"เนื้อหาข่าว: {self.summary}\n\n"
            "วิเคราะห์ความเสี่ยงด้านไซเบอร์ของข่าวนี้ โดยระบุ:\n"
            "1. ภัยคุกคามคืออะไร\n"
            "2. ใครหรือระบบอะไรที่ได้รับผลกระทบ\n"
            "3. ควรระวังหรือดำเนินการอย่างไร\n\n"
            "จัดระดับความเสี่ยงเป็นหนึ่งค่าจาก [critical, high, medium, low]\n"
            "- critical = ภัยคุกคามร้ายแรง กระทบวงกว้าง ต้องดำเนินการทันที\n"
            "- high = มีความเสี่ยงสูง ควรเฝ้าระวังและเตรียมรับมือ\n"
            "- medium = ภัยคุกคามระดับกลาง ควรติดตาม\n"
            "- low = ความเสี่ยงต่ำ เป็นข่าวทั่วไป\n\n"
            "ตอบกลับเป็น JSON ภาษาไทยสั้นกระชับ 2-3 ประโยค:\n"
            '{"summary": "วิเคราะห์ความเสี่ยง...", "risk_level": "high"}'
        )

        try:
            self.gemini_status = "pending"
            self.gemini_error = ""
            self.save(update_fields=["gemini_status", "gemini_error"])
            url = "https://openrouter.ai/api/v1/chat/completions"
            retryable_statuses = {400, 404, 429, 502, 503, 500, 504}
            last_error = ""
            for model_name in models:
                try:
                    response = requests.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": model_name,
                            "messages": [
                                {
                                    "role": "system",
                                    "content": "คุณเป็นผู้ช่วยด้านความมั่นคงปลอดภัยไซเบอร์",
                                },
                                {"role": "user", "content": text},
                            ],
                            "temperature": 0.2,
                        },
                        timeout=30,
                    )
                except Exception as exc:
                    last_error = str(exc)
                    continue
                if response.status_code != 200:
                    last_error = f"HTTP {response.status_code} ({model_name}): {response.text[:1000]}"
                    # Always try fallback models if the current one fails for any reason
                    continue

                data = response.json()
                choices = data.get("choices") or []
                if not choices:
                    last_error = "No choices in response"
                    continue
                message = choices[0].get("message") or {}
                raw = str(message.get("content") or "").strip()
                if not raw:
                    last_error = "Empty response content"
                    continue
                break
            else:
                self.gemini_status = "failed"
                self.gemini_error = last_error or "OpenRouter unavailable"
                self.save(update_fields=["gemini_status", "gemini_error"])
                return None

            summary = ""
            risk_level = ""
            parsed = None
            try:
                parsed = json.loads(raw)
            except Exception:
                try:
                    start = raw.index("{")
                    end = raw.rindex("}") + 1
                    parsed = json.loads(raw[start:end])
                except Exception:
                    parsed = None

            if parsed is not None:
                summary = str(parsed.get("summary") or "").strip()
                risk_level = str(parsed.get("risk_level") or "").strip().lower()

            if not summary:
                summary = raw

            if not risk_level:
                lowered = raw.lower()
                if "critical" in lowered:
                    risk_level = "critical"
                elif "high" in lowered:
                    risk_level = "high"
                elif "medium" in lowered:
                    risk_level = "medium"
                elif "low" in lowered:
                    risk_level = "low"

            allowed_levels = {"critical", "high", "medium", "low"}
            if risk_level not in allowed_levels:
                risk_level = ""

            self.gemini_summary = summary
            self.gemini_risk_level = risk_level
            self.gemini_status = "success"
            self.gemini_error = ""
            self.save(
                update_fields=[
                    "gemini_summary",
                    "gemini_risk_level",
                    "gemini_status",
                    "gemini_error",
                ]
            )

            return {"summary": summary, "risk_level": risk_level}
        except Exception as exc:
            self.gemini_status = "failed"
            self.gemini_error = str(exc)
            self.save(update_fields=["gemini_status", "gemini_error"])
            return None

    def save(self, *args, **kwargs) -> None:
        if not self.category or self.category == self.CATEGORY_UNKNOWN:
            ai_category = self.detect_category_with_openrouter()
            if ai_category:
                self.category = ai_category
            else:
                self.category = self.detect_category_local()
        super().save(*args, **kwargs)


class Review(models.Model):
    STATUS_PENDING = "pending"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_DONE = "done"

    STATUS_CHOICES = [
        (STATUS_PENDING, "รอดำเนินการ"),
        (STATUS_IN_PROGRESS, "กำลังดำเนินการ"),
        (STATUS_DONE, "ดำเนินการแล้ว"),
    ]

    article = models.OneToOneField(Article, on_delete=models.CASCADE, related_name="review")
    reviewer_name = models.CharField(max_length=150)
    is_related_to_plant = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    action_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Review for {self.article_id}"


class UsageLog(models.Model):
    ACTION_REVIEW_SAVED = "review_saved"
    ACTION_EXPORT_REVIEWS = "export_reviews"

    action = models.CharField(max_length=100)
    user_name = models.CharField(max_length=150, blank=True)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.action} at {self.created_at.isoformat()}"


class UserProfile(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="profile")
    department = models.CharField(max_length=150, blank=True)

    def __str__(self) -> str:
        return f"{self.user.username}"
