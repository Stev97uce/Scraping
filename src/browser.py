from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright


@asynccontextmanager
async def launch_context(headless: bool, storage_state_path: str | Path | None = None) -> AsyncIterator[tuple[Playwright, Browser, BrowserContext]]:
    storage_path = Path(storage_state_path) if storage_state_path else None
    if storage_path is not None:
        storage_path.parent.mkdir(parents=True, exist_ok=True)

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(
        headless=headless,
        args=["--disable-blink-features=AutomationControlled"],
    )

    context_kwargs: dict[str, object] = {
        "locale": "es-ES",
        "viewport": {"width": 1440, "height": 1600},
    }
    if storage_path is not None:
        context_kwargs["storage_state"] = str(storage_path)

    context = await browser.new_context(**context_kwargs)

    try:
        yield playwright, browser, context
    finally:
        try:
            await context.close()
        except Exception:
            pass
        try:
            await browser.close()
        except Exception:
            pass
        try:
            await playwright.stop()
        except Exception:
            pass
