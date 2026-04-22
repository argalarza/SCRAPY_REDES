from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import scrapy
from scrapy_playwright.page import PageMethod

from social_scraper.spiders.base import BaseSocialSpider


class InstagramProfileSpider(BaseSocialSpider):
    name = "instagram_profile"
    platform = "instagram"
    allowed_domains = ["instagram.com", "www.instagram.com"]

    def parse(self, response):
        profile_name = self._extract_profile_name(response.url)
        post_urls = self._extract_post_urls_from_profile(response)

        for post_url in post_urls[: self.limit]:
            meta = {
                "playwright": True,
                "playwright_context": self.playwright_context_name,
                "profile_name": profile_name,
                "playwright_page_methods": [
                    PageMethod("wait_for_load_state", "domcontentloaded"),
                    PageMethod("wait_for_timeout", 3500),
                ],
            }
            if self.playwright_context_kwargs:
                meta["playwright_context_kwargs"] = self.playwright_context_kwargs

            yield scrapy.Request(
                url=post_url,
                callback=self.parse_post,
                meta=meta,
                dont_filter=True,
            )

    def parse_post(self, response):
        profile_name = response.meta.get("profile_name") or self._extract_profile_name(self.profile_url or response.url)
        post_id = self.extract_post_id(response.url)

        html = response.text
        text = ""
        published_at = None
        likes = None
        comments = None
        views = None
        media_urls = []
        content_type = "post"

        # 1) Caption visible
        h1_text = response.css('article h1[dir="auto"] *::text, article h1[dir="auto"]::text').getall()
        h1_text = [t.strip() for t in h1_text if t and t.strip()]
        if h1_text:
            text = " ".join(h1_text)

        # 2) Caption desde JSON embebido si visible falla
        if not text:
            text = self._extract_caption_from_html(html) or ""

        # 3) Fecha
        published_at = response.css("time::attr(datetime)").get() or self._extract_timestamp_from_html(html)

        # 4) Likes / comments / views desde HTML embebido
        likes = self._extract_likes_from_html(html)
        comments = self._extract_comments_from_html(html)
        views = self._extract_views_from_html(html)

        # 5) Fallback meta description
        meta_description = response.css(
            'meta[property="og:description"]::attr(content), meta[name="description"]::attr(content)'
        ).get()

        if meta_description:
            if likes is None:
                likes = self._extract_metric(
                    meta_description,
                    [
                        r"([\d\.,]+)\s+Likes",
                        r"A\s+([\d\.,]+)\s+personas\s+les\s+gusta",
                        r"Liked by .*? and ([\d\.,]+) others",
                        r"Les gusta a .*? y ([\d\.,]+) personas más",
                    ],
                )

            if comments is None:
                comments = self._extract_metric(
                    meta_description,
                    [
                        r"([\d\.,]+)\s+Comments",
                        r"([\d\.,]+)\s+comentarios",
                    ],
                )

            if not text:
                text = self.clean_text(meta_description)

        # 6) Media
        og_image = response.css('meta[property="og:image"]::attr(content)').get()
        og_video = response.css('meta[property="og:video"]::attr(content)').get()

        if og_image:
            media_urls.append(og_image)
        if og_video:
            media_urls.append(og_video)
            content_type = "reel" if "/reel/" in response.url else "video"

        if "/reel/" in response.url:
            content_type = "reel"
        elif '"GraphSidecar"' in html:
            content_type = "carousel"
        elif '"GraphVideo"' in html or '"is_video":true' in html:
            content_type = "video"

        media_urls = list(dict.fromkeys([u for u in media_urls if u]))
        text = self.clean_text(text) or "[caption_no_disponible]"

        yield self.make_item(
            profile_name=profile_name,
            post_id=post_id,
            post_url=response.url,
            published_at=published_at,
            text=text,
            likes=likes,
            comments=comments,
            views=views,
            content_type=content_type,
            media_urls=media_urls,
            metadata={"source": "post_page_parse"},
        )

    def _extract_post_urls_from_profile(self, response) -> list[str]:
        anchors = response.css('a[href*="/p/"]::attr(href), a[href*="/reel/"]::attr(href)').getall()
        seen = set()
        post_urls = []

        for href in anchors:
            if not href:
                continue

            full_url = urljoin(response.url, href.split("?")[0])

            if full_url in seen:
                continue

            seen.add(full_url)
            post_urls.append(full_url)

            if len(post_urls) >= self.limit:
                break

        return post_urls

    def _extract_caption_from_html(self, html: str) -> str | None:
        patterns = [
            r'"edge_media_to_caption":\{"edges":\[\{"node":\{"text":"(.*?)"\}\}\]\}',
            r'"caption":"(.*?)"',
        ]

        for pattern in patterns:
            match = re.search(pattern, html, re.DOTALL)
            if match:
                return self._decode_escaped_text(match.group(1))
        return None

    def _extract_timestamp_from_html(self, html: str) -> str | None:
        match = re.search(r'"taken_at_timestamp":(\d+)', html)
        if match:
            try:
                ts = int(match.group(1))
                return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
            except Exception:
                return None

        match = re.search(r'"uploadDate":"([^"]+)"', html)
        if match:
            return match.group(1)

        return None

    def _extract_likes_from_html(self, html: str) -> int | None:
        patterns = [
            r'"like_count":\s*(\d+)',
            r'"edge_media_preview_like":\{"count":(\d+)\}',
            r'"edge_liked_by":\{"count":(\d+)\}',
            r'"likers_count":\s*(\d+)',
        ]
        return self._extract_first_int(html, patterns)

    def _extract_comments_from_html(self, html: str) -> int | None:
        patterns = [
            r'"comment_count":\s*(\d+)',
            r'"edge_media_to_parent_comment":\{"count":(\d+)',
            r'"edge_media_to_comment":\{"count":(\d+)',
        ]
        return self._extract_first_int(html, patterns)

    def _extract_views_from_html(self, html: str) -> int | None:
        patterns = [
            r'"video_view_count":\s*(\d+)',
            r'"view_count":\s*(\d+)',
            r'"play_count":\s*(\d+)',
        ]
        return self._extract_first_int(html, patterns)

    def _extract_first_int(self, text: str, patterns: list[str]) -> int | None:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except Exception:
                    continue
        return None

    def _decode_escaped_text(self, text: str) -> str:
        try:
            return bytes(text, "utf-8").decode("unicode_escape")
        except Exception:
            return text

    def extract_post_id(self, url: str) -> str | None:
        match = re.search(r"/(p|reel)/([^/]+)/?", url)
        return match.group(2) if match else None

    def _extract_profile_name(self, url: str) -> str:
        cleaned = (url or "").rstrip("/")
        parts = cleaned.split("/")
        return parts[-1] if parts else ""

    def _extract_metric(self, text: str, patterns: list[str]) -> int | None:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1)
                parsed = self.parse_count(value)
                if parsed is not None:
                    return parsed
        return None