from __future__ import annotations

import asyncio
import getpass
from pathlib import Path

from .browser import launch_context
from .config import ScraperConfig


def _prompt_for_credentials() -> tuple[str, str] | None:
    email = input("Usuario o correo de Instagram: ").strip()
    if not email:
        return None

    password = getpass.getpass("Contraseña de Instagram: ").strip()
    if not password:
        return None

    return email, password


async def _wait_for_manual_login() -> None:
    await asyncio.to_thread(
        input,
        "Inicia sesión en Instagram en la ventana abierta y presiona Enter aquí para guardar la sesión.",
    )


async def _close_optional_dialogs(page) -> None:
    for label in ("Ahora no", "Not Now", "Cancelar"):
        button = page.get_by_role("button", name=label)
        try:
            if await button.count() > 0:
                await button.first.click(timeout=2000)
        except Exception:
            continue


async def authenticate(config: ScraperConfig, credentials: tuple[str, str] | None = None) -> None:
    Path(config.storage_state_path).parent.mkdir(parents=True, exist_ok=True)

    async with launch_context(headless=False) as (_, _, context):
        page = await context.new_page()

        try:
            await page.goto("https://www.instagram.com/accounts/login/", wait_until="domcontentloaded")
            await asyncio.sleep(1)

            if credentials is not None:
                instagram_email, instagram_password = credentials
                
                # Llenar credenciales
                try:
                    email_input = page.get_by_label("Phone number, username, or email address")
                    await email_input.fill(instagram_email, timeout=5000)
                except Exception:
                    pass
                
                try:
                    password_input = page.get_by_label("Password")
                    await password_input.fill(instagram_password, timeout=5000)
                except Exception:
                    pass
                
                # Click en Log in
                try:
                    login_button = page.get_by_role("button", name="Log in")
                    await login_button.click(timeout=5000)
                except Exception:
                    pass
                
                print("✓ Credenciales enviadas. Instagram está procesando...")
                
                # Esperar a que Instagram complete la autenticación
                # El navegador permanecerá abierto permitiendo 2FA, captcha, etc.
                try:
                    await page.wait_for_load_state("networkidle", timeout=120000)  # 2 minutos
                except Exception:
                    pass
                
                await asyncio.sleep(2)
                await _close_optional_dialogs(page)
                
                print("✓ Autenticación completada. Guardando sesión...")
            
            # Guardar estado de sesión
            try:
                await page.wait_for_url("**/feed/**", timeout=5000)
            except Exception:
                pass
            
            await asyncio.sleep(1)
            await context.storage_state(path=str(config.storage_state_path))
            print(f"✓ Sesión guardada en {config.storage_state_path}")
            
        finally:
            try:
                await page.close()
            except Exception:
                pass
