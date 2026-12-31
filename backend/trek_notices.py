"""Read small public notice summaries. A missing report never implies an open trail."""
import re
from datetime import datetime, timezone
from html.parser import HTMLParser

import requests
from flask import Blueprint, jsonify

trek_notices = Blueprint("trek_notices", __name__)

RSS = "https://sachet.ndma.gov.in/cap_public_website/rss/rss_"
SOURCES = {
    "uttarakhand": RSS + "uttarakhand.xml",
    "himachal": RSS + "india.xml",
    "kashmir": RSS + "india.xml",
    "nepal": "https://ntb.gov.np/en/latest-travel-updates",
    "bhutan": "https://bhutan.travel/announcements",
}
# India-wide reports often mention district names only. This is a partial filter.
KEYWORDS = {
    "himachal": r"himachal|kullu|lahaul|spiti|manali|हिमाचल|कुल्लू|लाहौल|स्पीति|मनाली",
    "kashmir": r"kashmir|ganderbal|bandipor|srinagar|sonamarg|कश्मीर|गांदरबल|श्रीनगर|کشمیر|گاندربل",
}


class NoticeText(HTMLParser):
    """Collect only heading/date text from the published HTML, never markup."""
    def __init__(self):
        super().__init__()
        self.active = None
        self.blocks = []
        self.date = ""

    def handle_starttag(self, tag, attrs):
        if tag in {"dd", "dt", "h1", "h4"}:
            self.active, self.parts = tag, []

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)
        elif re.fullmatch(r"\d{1,2} [A-Za-z]{3,9} 20\d{2}", data.strip()):
            self.date = data.strip()

    def handle_endtag(self, tag):
        if tag == self.active:
            line = " ".join(" ".join(self.parts).split())
            if line:
                self.blocks.append((tag, line, self.date))
            self.active = None


def parse_notices(region, html):
    page = NoticeText()
    page.feed(html)
    reports = []
    if region == "nepal":
        headings = [line for tag, line, _ in page.blocks if tag == "h1"]
        if "Travel Safety Information" not in headings:
            raise ValueError("Unknown travel bulletin")
        for heading in headings[headings.index("Travel Safety Information") + 1:]:
            if heading != "Travel Safety Information":
                reports.append({"title": heading[:200], "published": ""})
    elif region == "bhutan":
        if not any(t == "h1" and line == "Announcement" for t, line, _ in page.blocks):
            raise ValueError("Unknown announcements page")
        reports = [{"title": line[:200], "published": stamp}
                   for tag, line, stamp in page.blocks if tag == "h4"]
    else:
        if "CAP Disaster Alert Feeds" not in html:
            raise ValueError("Unknown alert format")
        for item, date in zip(page.blocks, page.blocks[1:]):
            tag, message, _ = item
            if tag != "dd" or date[0] != "dt":
                continue
            if region in KEYWORDS and not re.search(KEYWORDS[region], message, re.I):
                continue
            record = {"title": message[:480] + ("…" if len(message) > 480 else ""),
                      "published": date[1][:60]}
            if record not in reports:
                reports.append(record)
    return reports[:3]


def public_notices(region):
    # NTB embeds large images after the text. Limit decompressed bytes and duration.
    with requests.get(SOURCES[region], timeout=(3, 6), stream=True, allow_redirects=False,
                      headers={"User-Agent": "WanderAgent/1.0 (https://wanderagent-web.vercel.app)"}) as r:
        if r.status_code != 200:
            raise ValueError("Unavailable")
        data = bytearray()
        for part in r.iter_content(16384):
            data.extend(part)
            if len(data) >= 524288:
                break
    return parse_notices(region, data.decode("utf-8", errors="replace"))


@trek_notices.get("/api/treks/notices/<region>")
def notices(region):
    if region not in SOURCES:
        return jsonify(message="No such bulletin source."), 404
    try:
        items = public_notices(region)
    except (requests.RequestException, ValueError):
        return jsonify(message="Bulletin unavailable. Check the official source directly."), 503
    response = jsonify(region=region, items=items, checked=datetime.now(timezone.utc).isoformat())
    response.headers["Cache-Control"] = "public, max-age=60, s-maxage=300"
    return response
