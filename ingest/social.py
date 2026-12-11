"""Social media adapters: INTERFACE ONLY, disabled by default.

Nothing here scrapes. Scraping X/Facebook/Instagram violates their terms. To use social data you need an
official, paid or approved API and a contract that allows your use. Plug it in by implementing fetch().
 - X (Twitter) API v2: recent search needs a paid tier (Basic is about 200 USD/month at the time of writing;
   check current pricing). Redistribution of tweet text is restricted by the developer terms.
 - Meta (Facebook/Instagram): no public keyword search; Content Library API is for approved researchers only.
 - Telegram public channels: official Bot/MTProto API can read channels you join; check channel owners' terms.
"""
from .base import SourceAdapter


class SocialAdapter(SourceAdapter):
    enabled = False

    def __init__(self, name="social", token=None):
        self.name, self.token = name, token

    def fetch(self):
        if not self.token:
            return []
        raise NotImplementedError("Implement with an official API client and check the platform terms.")
