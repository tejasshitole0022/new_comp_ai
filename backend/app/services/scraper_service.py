"""
Scraper Service
───────────────
• Static sites  → Requests + BeautifulSoup
• Dynamic sites → Playwright (headless Chromium)
• Returns clean raw text per URL.
"""

import re
from typing import Optional

import requests
from bs4 import BeautifulSoup

from app.utils.logger import get_logger

logger = get_logger(__name__)

# Tags whose inner content we always discard
_NOISE_TAGS = {"script", "style", "noscript", "header", "footer", "nav", "aside", "form", "iframe"}

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _clean_html(soup: BeautifulSoup) -> str:
    """Strip noise tags and return visible text."""
    for tag in soup.find_all(_NOISE_TAGS):
        tag.decompose()
    text = soup.get_text(separator="\n")
    # Collapse whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


# ─── Static scraper ───────────────────────────────────────────────────────────

def _scrape_static(url: str) -> Optional[str]:
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=20, allow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        return _clean_html(soup)
    except requests.RequestException as exc:
        logger.warning("Static scrape failed for %s: %s", url, exc)
        return None


# ─── Dynamic scraper (Playwright) ─────────────────────────────────────────────

def _scrape_dynamic(url: str) -> Optional[str]:
    """
    Uses Playwright synchronous API.
    Falls back gracefully if Playwright is not installed.
    """
    try:
        from playwright.sync_api import sync_playwright  # lazy import
    except ImportError:
        logger.warning("Playwright not installed — skipping dynamic scrape for %s", url)
        return None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(extra_http_headers=_HEADERS)
            page.goto(url, wait_until="networkidle", timeout=30_000)
            html = page.content()
            browser.close()

        soup = BeautifulSoup(html, "html.parser")
        return _clean_html(soup)
    except Exception as exc:
        logger.warning("Dynamic scrape failed for %s: %s", url, exc)
        return None


# ─── Public API ───────────────────────────────────────────────────────────────

def _is_likely_dynamic(url: str) -> bool:
    """Heuristic: well-known SPAs and JS-heavy domains use dynamic scraping."""
    dynamic_hints = ["app.", "dashboard.", "react", "angular", "next", "vue"]
    return any(hint in url for hint in dynamic_hints)


def scrape_url(url: str) -> dict:
    """
    Scrape a single URL.
    Returns {url, text, status}.
    """
    logger.info("Scraping URL: %s", url)

    text = _scrape_static(url)

    if not text or len(text) < 200:
        logger.info("Static content too short, trying dynamic scrape: %s", url)
        text = _scrape_dynamic(url) or text

    if not text:
        return {"url": url, "text": "", "status": "failed"}

    logger.info("Scraped %d chars from %s", len(text), url)
    return {"url": url, "text": text, "status": "success"}


def scrape_urls(urls: list[str]) -> list[dict]:
    """Scrape multiple URLs and return results."""
    results = []
    for url in urls:
        result = scrape_url(url)
        results.append(result)
    return results
