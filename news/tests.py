from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .management.commands.fetch_feeds import Command
from .models import Article, Review, Source, System


class FetchFeedsCommandTests(TestCase):
    def test_create_default_sources_when_none_exist(self) -> None:
        self.assertEqual(Source.objects.count(), 0)
        command = Command()
        with patch("news.management.commands.fetch_feeds.feedparser.parse") as mocked_parse:
            mocked_parse.return_value = type("Feed", (), {"entries": []})()
            command.handle()
        self.assertGreaterEqual(Source.objects.filter(source_type=Source.TYPE_RSS).count(), 3)

    def test_create_articles_from_feed_entries(self) -> None:
        source = Source.objects.create(
            name="Test Source",
            slug="test-source",
            url="https://example.com/feed/",
            source_type=Source.TYPE_RSS,
        )
        created = datetime(2026, 1, 1, 12, 0, 0, tzinfo=dt_timezone.utc)
        entry = {
            "link": "https://example.com/article-1",
            "title": "Test Article",
            "summary": "Example summary",
            "published_parsed": (2026, 1, 1, 12, 0, 0, 0, 1, -1),
        }
        feed_obj = type("Feed", (), {"entries": [entry]})()
        command = Command()
        with patch("news.management.commands.fetch_feeds.feedparser.parse") as mocked_parse:
            mocked_parse.return_value = feed_obj
            command.handle()
        article = Article.objects.get(source=source)
        self.assertEqual(article.title, "Test Article")
        self.assertEqual(article.url, "https://example.com/article-1")
        self.assertEqual(article.summary, "Example summary")
        self.assertIsNotNone(article.published_at)
        self.assertEqual(article.published_at.year, created.year)


class ArticleListViewTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(username="tester", password="password123")
        self.client.force_login(self.user)
        self.source = Source.objects.create(
            name="Test Source",
            slug="test-source",
            url="https://example.com/feed/",
            source_type=Source.TYPE_RSS,
        )
        self.system = System.objects.create(name="Test System")
        self.article1 = Article.objects.create(
            source=self.source,
            title="Ransomware attack on factory",
            url="https://example.com/a1",
            published_at=timezone.now(),
            summary="Incident related to factory network",
            cve_id="CVE-2026-0001",
            severity="High",
        )
        self.article2 = Article.objects.create(
            source=self.source,
            title="General security update",
            url="https://example.com/a2",
            published_at=timezone.now(),
            summary="General update",
        )
        review = Review.objects.create(
            article=self.article1,
            reviewer_name="Tester",
            is_related_to_plant=True,
            status=Review.STATUS_PENDING,
        )
        self.article1.systems.add(self.system)
        self.review = review

    def test_list_view_search_by_keyword(self) -> None:
        url = reverse("news:article_list")
        response = self.client.get(url, {"q": "ransomware"})
        self.assertEqual(response.status_code, 200)
        articles = list(response.context["articles"])
        self.assertIn(self.article1, articles)
        self.assertNotIn(self.article2, articles)

    def test_list_view_filter_by_status_and_related(self) -> None:
        url = reverse("news:article_list")
        response = self.client.get(url, {"status": Review.STATUS_PENDING, "related": "yes"})
        self.assertEqual(response.status_code, 200)
        articles = list(response.context["articles"])
        self.assertIn(self.article1, articles)
        self.assertNotIn(self.article2, articles)


class FetchFeedsViewTests(TestCase):
    def test_post_fetch_triggers_command_and_redirects(self) -> None:
        user = User.objects.create_user(username="tester", password="password123")
        self.client.force_login(user)
        url = reverse("news:fetch_feeds")
        with patch("news.views.call_command") as mocked_call_command:
            response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("news:article_list"))
        mocked_call_command.assert_any_call("fetch_feeds")
        mocked_call_command.assert_any_call("fetch_thaicert")
