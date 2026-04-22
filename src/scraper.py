from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from urllib.parse import urlparse

from .browser import launch_context
from .config import ScraperConfig


def normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def extract_shortcode(url: str) -> str | None:
    path_parts = [part for part in urlparse(url).path.split("/") if part]
    if len(path_parts) >= 2 and path_parts[0] in {"p", "reel", "tv"}:
        return path_parts[1]
    return None


def parse_json_ld(raw: str | None) -> dict[str, object] | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


async def _get_post_urls(page, profile_url: str) -> list[str]:
    await page.goto(profile_url, wait_until="domcontentloaded")
    try:
        await page.wait_for_load_state("networkidle")
    except Exception:
        pass

    collected_links: list[str] = []
    seen_links: set[str] = set()

    for _ in range(8):
        page_links = await page.locator('a[href*="/p/"], a[href*="/reel/"], a[href*="/tv/"]').evaluate_all(
            """
            (elements) => {
              const unique = new Set();
              for (const element of elements) {
                const href = element.href || element.getAttribute('href');
                if (href && (href.includes('/p/') || href.includes('/reel/') || href.includes('/tv/'))) {
                  const url = new URL(href, window.location.origin);
                  unique.add(url.origin + url.pathname.replace(/\\/$/, ''));
                }
              }
              return Array.from(unique);
            }
            """
        )

        for link in page_links:
            if link not in seen_links:
                seen_links.add(link)
                collected_links.append(link)

        if len(collected_links) >= 10:
            break

        await page.mouse.wheel(0, 2500)
        try:
            await page.wait_for_timeout(1500)
        except Exception:
            pass

    if len(collected_links) < 10:
        page_html = await page.content()
        for match in re.finditer(r'href=["\']([^"\']*(?:/p/|/reel/|/tv/)[^"\']*)["\']', page_html):
            href = match.group(1)
            normalized = f"https://www.instagram.com{href.split('?')[0].rstrip('/')}"
            if normalized not in seen_links:
                seen_links.add(normalized)
                collected_links.append(normalized)
            if len(collected_links) >= 10:
                break

    return collected_links[:10]


async def _scrape_profile(page, profile_url: str, username: str) -> dict[str, object | None]:
    await page.goto(profile_url, wait_until="domcontentloaded")
    try:
        await page.wait_for_load_state("networkidle")
    except Exception:
        pass

    page_html = await page.content()

    try:
        display_name_raw = await page.locator("header h1").first.text_content()
    except Exception:
        display_name_raw = None
    try:
        biography_raw = await page.locator("header section").text_content()
    except Exception:
        biography_raw = None
    try:
        meta_description_raw = await page.locator('meta[property="og:description"]').get_attribute("content")
    except Exception:
        meta_description_raw = None
    try:
        title_raw = await page.locator('meta[property="og:title"]').get_attribute("content")
    except Exception:
        title_raw = None

    display_name = normalize_text(display_name_raw)
    biography = normalize_text(biography_raw)
    meta_description = normalize_text(meta_description_raw)
    title = normalize_text(title_raw)
    is_private = '"is_private":true' in page_html
    media_count_match = re.search(r'"media_count":(\d+)', page_html)
    media_count = int(media_count_match.group(1)) if media_count_match else None

    return {
        "username": username,
        "display_name": display_name or title,
        "biography": biography,
        "followers_text": meta_description,
        "following_text": meta_description,
        "posts_text": meta_description,
        "profile_url": profile_url,
        "is_private": is_private,
        "media_count": media_count,
    }


async def _scrape_post(page, url: str) -> dict[str, object | None]:
    await page.goto(url, wait_until="domcontentloaded")
    try:
        await page.wait_for_load_state("networkidle")
    except Exception:
        pass

    try:
        title_raw = await page.locator('meta[property="og:title"]').get_attribute("content")
    except Exception:
        title_raw = None
    try:
        description_raw = await page.locator('meta[property="og:description"]').get_attribute("content")
    except Exception:
        description_raw = None
    try:
        image_url_raw = await page.locator('meta[property="og:image"]').get_attribute("content")
    except Exception:
        image_url_raw = None
    try:
        published_at_raw = await page.locator("time[datetime]").get_attribute("datetime")
    except Exception:
        published_at_raw = None
    try:
        json_ld_raw = await page.locator('script[type="application/ld+json"]').first.text_content()
    except Exception:
        json_ld_raw = None

    title = normalize_text(title_raw)
    description = normalize_text(description_raw)
    image_url = normalize_text(image_url_raw)
    published_at = normalize_text(published_at_raw)
    json_ld = parse_json_ld(json_ld_raw)

    return {
        "url": url,
        "shortcode": extract_shortcode(url),
        "title": title,
        "image_url": image_url,
        "published_at": published_at,
        "description": description,
        "likes_text": title,
        "comments_text": description,
        "raw_meta": json.dumps(json_ld) if json_ld is not None else None,
    }


async def scrape_instagram_profile(config: ScraperConfig) -> dict[str, object]:
    profile_name = config.profile.lstrip("@")
    profile_url = f"https://www.instagram.com/{profile_name}/"
    storage_state = config.storage_state_path if config.storage_state_path.exists() else None

    async with launch_context(headless=True, storage_state_path=storage_state) as (_, _, context):
        page = await context.new_page()
        profile = await _scrape_profile(page, profile_url, profile_name)
        if profile.get("is_private"):
            post_urls = []
            posts = []
        else:
            post_urls = await _get_post_urls(page, profile_url)
            posts = [await _scrape_post(page, post_url) for post_url in post_urls]

        result = {
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "profile": profile,
            "posts": posts,
            "posts_notice": "Profile is private and this session does not have access to its posts." if profile.get("is_private") else None,
        }

        config.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = config.output_dir / f"{profile_name}.json"
        output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        await page.close()
        return result
