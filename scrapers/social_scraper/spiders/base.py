from __future__ import annotations

import re
from urllib.parse import urljoin

import scrapy
from scrapy_playwright.page import PageMethod


class BaseSocialSpider(scrapy.Spider):
    platform = "generic"
    custom_settings = {"PLAYWRIGHT_INCLUDE_PAGE": False}

    def __init__(
        self,
        profile_url: str | None = None,
        limit: int = 10,
        use_cookies: str | bool | None = None,
        storage_state_file: str | None = None,
        headless: str | bool | None = None,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.profile_url = profile_url
        self.limit = self._safe_limit(limit)
        self.use_cookies = self._to_bool(use_cookies, default=True)
        self.storage_state_file = storage_state_file
        self.headless = self._to_bool(headless, default=True)
        self.playwright_context_name = f"{self.platform}_context"
        self.playwright_context_kwargs = {}

        if self.use_cookies and self.storage_state_file:
            self.playwright_context_kwargs["storage_state"] = self.storage_state_file

    def _safe_limit(self, value, default: int = 10) -> int:
        try:
            parsed = int(value)
            return max(1, parsed)
        except Exception:
            return default

    def _to_bool(self, value, default=False) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}

    def start_requests(self):
        if not self.profile_url:
            raise ValueError("Debes enviar -a profile_url=<url>")

        meta = {
            "playwright": True,
            "playwright_context": self.playwright_context_name,
            "playwright_page_methods": self.playwright_page_methods(),
        }
        if self.playwright_context_kwargs:
            meta["playwright_context_kwargs"] = self.playwright_context_kwargs

        yield scrapy.Request(self.profile_url, meta=meta, callback=self.parse)

    def playwright_page_methods(self):
        return [
            PageMethod("wait_for_load_state", "domcontentloaded"),
            PageMethod("wait_for_timeout", 3000),
            PageMethod("evaluate", "window.scrollBy(0, document.body.scrollHeight)"),
            PageMethod("wait_for_timeout", 2500),
        ]

    def absolute_url(self, base: str, maybe_relative: str | None) -> str | None:
        if not maybe_relative:
            return None
        return urljoin(base, maybe_relative)

    def clean_text(self, value: str | None) -> str:
        if not value:
            return ""
        value = re.sub(r"\s+", " ", value)
        return value.strip()

    def extract_hashtags(self, text: str | None) -> list[str]:
        if not text:
            return []
        return list(dict.fromkeys(re.findall(r'#[\wáéíóúÁÉÍÓÚñÑ_]+', text)))

    def extract_mentions(self, text: str | None) -> list[str]:
        if not text:
            return []
        return list(dict.fromkeys(re.findall(r'@[\w._]+', text)))

    def parse_count(self, value: str | None) -> int | None:
        if value is None:
            return None

        raw = str(value).strip().lower()
        if not raw:
            return None

        raw = raw.replace("\xa0", " ")
        raw = raw.replace(",", ".")
        raw = raw.replace("me gusta", "")
        raw = raw.replace("likes", "")
        raw = raw.replace("like", "")
        raw = raw.replace("comentarios", "")
        raw = raw.replace("comments", "")
        raw = raw.replace("personas", "")
        raw = raw.replace("others", "")
        raw = raw.replace("más", "")
        raw = raw.strip()

        match = re.search(r"(\d+(?:\.\d+)?)\s*(mil|k|m|millones)?", raw)
        if not match:
            digits = re.sub(r"[^\d]", "", raw)
            return int(digits) if digits else None

        number_txt = match.group(1)
        suffix = (match.group(2) or "").lower()

        try:
            number = float(number_txt)
        except Exception:
            digits = re.sub(r"[^\d]", "", number_txt)
            return int(digits) if digits else None

        if suffix in {"mil", "k"}:
            return int(number * 1000)

        if suffix in {"m", "millones"}:
            return int(number * 1_000_000)

        # Caso 1.227 => 1227
        if "." in number_txt:
            parts = number_txt.split(".")
            if len(parts[-1]) == 3:
                joined = "".join(parts)
                if joined.isdigit():
                    return int(joined)

        return int(number)

    def make_item(self, **kwargs):
        text = self.clean_text(kwargs.get("text", ""))

        return {
            "platform": self.platform,
            "profile_url": self.profile_url,
            "profile_name": kwargs.get("profile_name"),
            "post_id": kwargs.get("post_id"),
            "post_url": kwargs.get("post_url"),
            "published_at": kwargs.get("published_at"),
            "text": text,
            "hashtags": kwargs.get("hashtags", self.extract_hashtags(text)),
            "mentions": kwargs.get("mentions", self.extract_mentions(text)),
            "likes": kwargs.get("likes"),
            "comments": kwargs.get("comments"),
            "shares": kwargs.get("shares"),
            "views": kwargs.get("views"),
            "content_type": kwargs.get("content_type"),
            "media_urls": kwargs.get("media_urls", []),
            "language": kwargs.get("language"),
            "metadata": kwargs.get("metadata", {}),
        }