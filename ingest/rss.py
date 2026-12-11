import urllib.parse, feedparser
from .base import SourceAdapter

UA = "FloodRadar/1.0 (+contact: set FLOODRADAR_CONTACT)"


class RSSAdapter(SourceAdapter):
    """Any RSS/Atom feed (outlet feeds, Google News search feeds)."""
    def __init__(self, name, url):
        self.name, self.url = name, url

    def fetch(self):
        d = feedparser.parse(self.url, agent=UA)
        return [dict(source=self.name, title=e.get("title", ""), url=e.get("link", ""),
                     published=e.get("published", ""), summary="", lang="ar")
                for e in d.entries]


def google_news(query, lang="ar", country="EG"):
    q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={q}&hl={lang}&gl={country}&ceid={country}:{lang}"
    return RSSAdapter(f"GoogleNews:{query}", url)
