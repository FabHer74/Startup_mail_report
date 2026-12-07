import unittest
from datetime import date
from unittest.mock import patch

from ddgs.exceptions import DDGSException, TimeoutException

from mistral_research import (
    NewsDigest,
    NewsPoint,
    _make_news_items,
    filter_recent_results,
    search_startup_news,
)


class RecentNewsTests(unittest.TestCase):
    def setUp(self):
        self.start_date = date(2026, 12, 5)
        self.end_date = date(2026, 12, 6)

    def test_filters_old_undated_and_duplicate_search_results(self):
        results = [
            {
                "date": "2026-12-06T09:00:00+00:00",
                "title": "Current story",
                "body": "Recent event.",
                "url": "https://news.example/current",
            },
            {
                "date": "2026-12-04T09:00:00+00:00",
                "title": "Old story",
                "body": "Old event.",
                "url": "https://news.example/old",
            },
            {
                "date": "",
                "title": "Undated story",
                "body": "No publication date.",
                "url": "https://news.example/undated",
            },
            {
                "date": "2026-12-05",
                "title": "Duplicate result",
                "body": "Same URL.",
                "url": "https://news.example/current",
            },
        ]

        filtered = filter_recent_results(results, self.start_date, self.end_date)

        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["url"], "https://news.example/current")

    def test_keeps_publication_date_when_timestamp_has_timezone_offset(self):
        result = {
            "date": "2026-12-05T00:00:00+01:00",
            "title": "December fifth story",
            "body": "Recent event.",
            "url": "https://news.example/december-fifth",
        }

        filtered = filter_recent_results([result], self.start_date, self.end_date)

        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["published_date"], "2026-12-05")

    @patch("mistral_research.ChatMistralAI")
    @patch("mistral_research.DDGS")
    def test_searches_both_english_and_french(self, ddgs_mock, mistral_mock):
        english_url = "https://news.example/english"
        french_url = "https://news.example/french"
        ddgs_mock.return_value.news.side_effect = [
            [
                {
                    "date": "2026-12-06T09:00:00+00:00",
                    "title": "English news",
                    "body": "Recent English story.",
                    "url": english_url,
                }
            ],
            [
                {
                    "date": "2026-12-05T09:00:00+00:00",
                    "title": "Actualité française",
                    "body": "Actualité récente.",
                    "url": french_url,
                }
            ],
        ]
        structured_model = (
            mistral_mock.return_value.with_structured_output.return_value
        )
        structured_model.invoke.return_value = NewsDigest(
            news=[
                NewsPoint(
                    source_url=english_url,
                    headline="English news",
                    summary="A recent development.",
                ),
                NewsPoint(
                    source_url=french_url,
                    headline="French news",
                    summary="A recent development.",
                ),
            ]
        )

        news = search_startup_news(
            "Example Startup",
            "mistral-medium-latest",
            self.start_date,
            self.end_date,
            mistral_api_key="test-key",
        )

        self.assertEqual(len(news), 2)
        self.assertEqual(
            mistral_mock.call_args.kwargs["api_key"],
            "test-key",
        )
        calls = ddgs_mock.return_value.news.call_args_list
        self.assertEqual([call.kwargs["region"] for call in calls], ["us-en", "fr-fr"])
        self.assertEqual(
            [call.kwargs["backend"] for call in calls],
            ["auto", "auto"],
        )
        prompt = str(structured_model.invoke.call_args.args)
        self.assertIn(english_url, prompt)
        self.assertIn(french_url, prompt)

    @patch("mistral_research.time.sleep")
    @patch("mistral_research.ChatMistralAI")
    @patch("mistral_research.DDGS")
    def test_retries_timeout_and_continues_with_other_language(
        self, ddgs_mock, mistral_mock, sleep_mock
    ):
        french_url = "https://news.example/french"
        ddgs_mock.return_value.news.side_effect = [
            TimeoutException("request timed out"),
            TimeoutException("request timed out"),
            [
                {
                    "date": "2026-12-05T09:00:00+00:00",
                    "title": "Actualité française",
                    "body": "Actualité récente.",
                    "url": french_url,
                }
            ],
        ]
        structured_model = (
            mistral_mock.return_value.with_structured_output.return_value
        )
        structured_model.invoke.return_value = NewsDigest(
            news=[
                NewsPoint(
                    source_url=french_url,
                    headline="French news",
                    summary="A recent development.",
                )
            ]
        )

        with self.assertLogs("mistral_research", level="WARNING"):
            news = search_startup_news(
                "Example Startup",
                "mistral-medium-latest",
                self.start_date,
                self.end_date,
                mistral_api_key="test-key",
            )

        self.assertEqual(len(news), 1)
        self.assertEqual(news[0].source_url, french_url)
        self.assertEqual(ddgs_mock.return_value.news.call_count, 3)
        self.assertEqual(
            ddgs_mock.call_args.kwargs["timeout"],
            30,
        )
        sleep_mock.assert_called_once_with(2)

    @patch("mistral_research.time.sleep")
    @patch("mistral_research.ChatMistralAI")
    @patch("mistral_research.DDGS")
    def test_retries_connection_reset_once_then_stops_ddg_requests(
        self, ddgs_mock, mistral_mock, sleep_mock
    ):
        ddgs_mock.return_value.news.side_effect = [
            DDGSException("h2 connection driver error: connection reset"),
            DDGSException("h2 connection driver error: connection reset"),
        ]

        with self.assertLogs("mistral_research", level="WARNING"):
            with self.assertRaisesRegex(RuntimeError, "connection reset"):
                search_startup_news(
                    "Example Startup",
                    "mistral-medium-latest",
                    self.start_date,
                    self.end_date,
                    mistral_api_key="test-key",
                )

        self.assertEqual(ddgs_mock.return_value.news.call_count, 2)
        sleep_mock.assert_called_once_with(30)
        mistral_mock.assert_not_called()

    def test_only_summarizes_urls_from_fresh_search_results(self):
        fresh = {
            "published_date": "2026-12-06",
            "title": "Current story",
            "body": "Recent event.",
            "url": "https://news.example/current",
        }
        old = {
            "published_date": "2026-12-04",
            "title": "Old story",
            "body": "Old event.",
            "url": "https://news.example/old",
        }
        digest = NewsDigest(
            news=[
                NewsPoint(
                    source_url=fresh["url"],
                    headline="Current story",
                    summary="The company announced a recent development.",
                ),
                NewsPoint(
                    source_url=old["url"],
                    headline="Old story",
                    summary="An older development.",
                ),
                NewsPoint(
                    source_url="https://news.example/fabricated",
                    headline="Unverified story",
                    summary="No matching search result.",
                ),
            ]
        )

        news = _make_news_items(
            digest,
            [fresh, old],
            self.start_date,
            self.end_date,
        )

        self.assertEqual(len(news), 1)
        self.assertEqual(news[0].source_url, fresh["url"])

    def test_limits_each_startup_to_ten_news_points(self):
        results = [
            {
                "published_date": "2026-12-06",
                "title": f"Story {index}",
                "body": "Recent event.",
                "url": f"https://news.example/{index}",
            }
            for index in range(12)
        ]
        digest = NewsDigest(
            news=[
                NewsPoint(
                    source_url=result["url"],
                    headline=result["title"],
                    summary="A recent event.",
                )
                for result in results
            ]
        )

        news = _make_news_items(
            digest,
            results,
            self.start_date,
            self.end_date,
        )

        self.assertEqual(len(news), 10)

    @patch("mistral_research.ChatMistralAI")
    @patch("mistral_research.DDGS")
    def test_skips_mistral_when_search_has_no_recent_results(
        self, ddgs_mock, mistral_mock
    ):
        ddgs_mock.return_value.news.return_value = [
            {
                "date": "2026-12-04T09:00:00+00:00",
                "title": "Old story",
                "body": "Old event.",
                "url": "https://news.example/old",
            }
        ]

        news = search_startup_news(
            "Example Startup",
            "mistral-medium-latest",
            self.start_date,
            self.end_date,
            mistral_api_key="test-key",
        )

        self.assertEqual(news, [])
        mistral_mock.assert_not_called()
        self.assertEqual(
            ddgs_mock.return_value.news.call_args.kwargs["backend"],
            "auto",
        )

    @patch("mistral_research.ChatMistralAI")
    @patch("mistral_research.DDGS")
    def test_summarizes_only_fresh_search_results(self, ddgs_mock, mistral_mock):
        fresh_url = "https://news.example/current"
        old_url = "https://news.example/old"
        ddgs_mock.return_value.news.return_value = [
            {
                "date": "2026-12-06T09:00:00+00:00",
                "title": "Current story",
                "body": "Recent event.",
                "url": fresh_url,
            },
            {
                "date": "2026-12-04T09:00:00+00:00",
                "title": "Old story",
                "body": "Old event.",
                "url": old_url,
            },
        ]
        structured_model = mistral_mock.return_value.with_structured_output.return_value
        structured_model.invoke.return_value = NewsDigest(
            news=[
                NewsPoint(
                    source_url=fresh_url,
                    headline="Current story",
                    summary="The company announced a recent development.",
                )
            ]
        )

        news = search_startup_news(
            "Example Startup",
            "mistral-medium-latest",
            self.start_date,
            self.end_date,
            mistral_api_key="test-key",
        )

        self.assertEqual(len(news), 1)
        self.assertEqual(news[0].source_url, fresh_url)
        prompt = str(structured_model.invoke.call_args.args)
        self.assertIn(fresh_url, prompt)
        self.assertNotIn(old_url, prompt)


if __name__ == "__main__":
    unittest.main()
