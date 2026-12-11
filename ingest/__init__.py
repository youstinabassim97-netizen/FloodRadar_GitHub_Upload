from .rss import RSSAdapter, google_news
from .gdelt import GDELTAdapter
from .social import SocialAdapter


def default_adapters(cfg):
    ads = [google_news(q) for q in cfg["queries"]]
    for i, u in enumerate(cfg["rss_urls"]):
        ads.append(RSSAdapter(f"RSS{i+1}", u))
    if cfg["gdelt"]:
        ads.append(GDELTAdapter())
    ads.append(SocialAdapter("social-disabled"))
    return ads
