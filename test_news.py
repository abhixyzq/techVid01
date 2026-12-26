import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from feeds import parse, similar
from publishing import IST, publish_time, recent, send


class Checks(unittest.TestCase):
    def test_slots(self):
        for edition, hour, utc in [("morning", 7, "02:30"), ("evening", 17, "12:30")]:
            now = datetime(2026, 1, 1, hour, 15, tzinfo=IST)
            result = publish_time(now, edition)
            self.assertEqual(result.astimezone(timezone.utc).strftime("%H:%M"), utc)
            with self.assertRaises(RuntimeError):
                publish_time(now.replace(hour=hour+1), edition)
            with self.assertRaises(RuntimeError):
                publish_time(now.replace(hour=hour-2), edition)

    def test_feed(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        row = dict(title="नए मोबाइल फोन में ये खास फीचर मिलेंगे", link="https://example.com/mobile",
                   published_parsed=now.utctimetuple())
        self.assertTrue(parse(row, "test", now.timestamp()))
        self.assertFalse(parse(row, "test", now.timestamp()+86401))
        self.assertFalse(parse(row, "test", now.timestamp()-1))
        self.assertFalse(parse(dict(row, title="English only"), "test", now.timestamp()))
        self.assertTrue(similar(row["title"], row["title"] + "!"))

    def test_duplicate(self):
        yt = MagicMock()
        yt.playlistItems.return_value.list.return_value.execute.return_value = {
            "items": [{"snippet": {"description": "slot\nhttps://example.com/news"}}]}
        self.assertEqual(recent(yt, "p", "other"), {"https://example.com/news"})
        with self.assertRaises(RuntimeError):
            send(yt, "p", {"marker": "slot"}, "test.mp4")
        yt.videos.assert_not_called()

    @patch("googleapiclient.http.MediaFileUpload")
    @patch("publishing.datetime", wraps=datetime)
    def test_schedule_without_network(self, clock, media):
        clock.now.return_value = datetime(2026, 1, 1, 7, 15, tzinfo=IST)
        yt = MagicMock()
        insert = yt.videos.return_value.insert
        insert.return_value.next_chunk.return_value = (None, {
            "id": "test", "status": {"publishAt": "2026-01-01T02:30:00Z"}})
        send(yt, "p", dict(marker="today", title="Title", description="Description",
             edition="morning", release="2026-01-01T08:00:00+05:30"), "test.mp4")
        self.assertEqual(insert.call_args.kwargs["body"]["status"], {
            "privacyStatus": "private", "publishAt": "2026-01-01T02:30:00Z"})
