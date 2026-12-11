import time, requests
from .base import SourceAdapter


class GDELTAdapter(SourceAdapter):
    """GDELT DOC 2.0 API (free, no key). Returns article metadata only (title + URL), not full text."""
    URL = "https://api.gdeltproject.org/api/v2/doc/doc"

    def __init__(self, query='(سيول OR فيضانات) sourcecountry:EG', maxrecords=75, timespan="3d"):
        self.name, self.q, self.n, self.span = "GDELT", query, maxrecords, timespan

    def fetch(self):
        time.sleep(6)  # GDELT asks for max 1 request / 5 s
        r = requests.get(self.URL, params=dict(query=self.q, mode="artlist", format="json",
                         maxrecords=self.n, timespan=self.span, sort="datedesc"), timeout=30)
        r.raise_for_status()
        arts = r.json().get("articles", [])
        return [dict(source="GDELT:" + a.get("domain", ""), title=a.get("title", ""), url=a.get("url", ""),
                     published=a.get("seendate", ""), summary="", lang=a.get("language", "")) for a in arts]
