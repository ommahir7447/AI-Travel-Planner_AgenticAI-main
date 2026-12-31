import unittest
from unittest.mock import patch

import requests

from app import app
from trek_notices import parse_notices


class TrekNoticesTests(unittest.TestCase):
    def test_filter_by_district_and_language(self):
        feed = "CAP Disaster Alert Feeds" + "".join(
            f"<dd><a>{text}</a></dd><dt><span>Wed, 30 Dec 2026 09:34:09 GMT</span></dt>"
            for text in ["Chamoli", "Kullu and Manali", "Ganderbal", "कुल्लू", "Ganderbal"]
        )
        self.assertEqual(["Kullu and Manali", "कुल्लू"], [m["title"] for m in parse_notices("himachal", feed)])
        self.assertEqual(["Ganderbal"], [m["title"] for m in parse_notices("kashmir", feed)])
        self.assertEqual(3, len(parse_notices("uttarakhand", feed)))
        self.assertEqual([], parse_notices("kashmir", "CAP Disaster Alert Feeds"))

    def test_tourism_pages(self):
        np = "<h1>About</h1><h1>Travel Safety Information</h1><h1>Flood &amp; access</h1>"
        self.assertEqual([dict(title="Flood & access", published="")], parse_notices("nepal", np))
        bh = "<h1>Announcement</h1><p>1 May 2026</p><h4>New accommodation rules</h4>"
        self.assertEqual("1 May 2026", parse_notices("bhutan", bh)[0]["published"])
        for region in ["nepal", "bhutan", "uttarakhand"]:
            with self.assertRaises(ValueError):
                parse_notices(region, "<html>Maintenance</html>")

    @patch("trek_notices.public_notices")
    def test_api_allowlist_and_failures(self, get):
        client = app.test_client()
        self.assertEqual(404, client.get("/api/treks/notices/unlisted").status_code)
        get.assert_not_called()
        get.return_value = []
        response = client.get("/api/treks/notices/nepal")
        self.assertEqual(response.json["items"], [])
        self.assertIn("checked", response.json)
        self.assertIn("s-maxage=300", response.headers["Cache-Control"])
        get.side_effect = requests.Timeout("internal URL")
        failed = client.get("/api/treks/notices/nepal")
        self.assertEqual(503, failed.status_code)
        self.assertNotIn("internal URL", failed.text)
