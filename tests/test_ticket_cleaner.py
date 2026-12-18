import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import ticket_cleaner
from ticket_cleaner import parse_created, retention_cutoff, select_expired_tickets

FORMAT = ticket_cleaner.CREATED_FORMAT


class RetentionCutoffTests(unittest.TestCase):
    def test_calendar_month_boundary(self):
        cases = [
            ((2025, 5, 31), (2025, 4, 30)),
            ((2025, 3, 31), (2025, 2, 28)),
            ((2024, 3, 31), (2024, 2, 29)),
            ((2025, 1, 15), (2024, 12, 15)),
        ]
        for today, expected in cases:
            with self.subTest(today=today):
                now = datetime(*today, 9, 30, tzinfo=timezone.utc)
                self.assertEqual(
                    retention_cutoff(now),
                    datetime(*expected, 9, 30, tzinfo=timezone.utc),
                )


class SelectExpiredTicketsTests(unittest.TestCase):
    now = datetime(2025, 3, 31, 9, 30, tzinfo=timezone.utc)  # cutoff 2025-02-28T09:30:00Z

    def test_only_tickets_created_before_cutoff_are_selected(self):
        tickets = [
            {"guid": "old", "created": "2025-02-28T09:29:59Z"},
            {"guid": "at-cutoff", "created": "2025-02-28T09:30:00Z"},
            {"guid": "recent", "created": "2025-03-30T12:00:00Z"},
        ]
        expired = select_expired_tickets(tickets, self.now)
        self.assertEqual([t["guid"] for t in expired], ["old"])

    def test_missing_or_unparseable_created_is_kept(self):
        tickets = [
            {"guid": "missing"},
            {"guid": "null", "created": None},
            {"guid": "garbage", "created": "not a date"},
            {"guid": "other-format", "created": "2024-01-01 10:00:00"},
        ]
        self.assertEqual(select_expired_tickets(tickets, self.now), [])

    def test_parse_created_reads_api_format_as_utc(self):
        self.assertEqual(
            parse_created("2025-01-02T03:04:05Z"),
            datetime(2025, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
        )


class MainRetentionTests(unittest.TestCase):
    def run_main(self, tickets, *extra_args):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.yml"
            config.write_text(
                "environment:\n  apiKey: key\n  cloudUrl: https://example.test\n",
                encoding="utf-8",
            )
            argv = ["ticket_cleaner.py", "-c", str(config), "--all", "--yes", *extra_args]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(
                ticket_cleaner, "fetch_tickets", return_value=iter(tickets)
            ), mock.patch.object(
                ticket_cleaner, "delete_ticket", return_value=204
            ) as delete, mock.patch("builtins.print"):
                self.assertEqual(ticket_cleaner.main(), 0)
        return [c.args[2] for c in delete.call_args_list]

    def tickets(self):
        now = datetime.now(timezone.utc)
        return [
            {"guid": "old", "created": (now - timedelta(days=40)).strftime(FORMAT)},
            {"guid": "recent", "created": (now - timedelta(days=2)).strftime(FORMAT)},
            {"guid": "no-date"},
        ]

    def test_main_deletes_only_tickets_older_than_one_month(self):
        self.assertEqual(self.run_main(self.tickets()), ["old"])

    def test_dry_run_deletes_nothing(self):
        self.assertEqual(self.run_main(self.tickets(), "--dry-run"), [])


if __name__ == "__main__":
    unittest.main()
