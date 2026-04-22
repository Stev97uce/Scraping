# Instagram Scraper

Scraper de Instagram con Python, Playwright, persistencia de sesión por cookies y salida JSON.

## Flujo

1. Ejecuta `python -m src.cli auth` para iniciar sesión y guardar el estado.
2. Ejecuta `python -m src.cli scrape --profile usuario` para extraer el perfil.
3. La salida se guarda en `output/<profile>.json`.
4. Ejecuta `pytest` para validar la normalización y la configuración base.

## Instalación

```text
pip install -r requirements.txt
```

Después instala el navegador de Playwright:

```text
playwright install
```
## Notas

- No se guardan credenciales en el código.
- Las credenciales se escriben manualmente al ejecutar `python -m src.cli auth`.
- La sesión se reutiliza desde `storage/instagram-state.json`.
- Si la sesión expira, vuelve a ejecutar `python -m src.cli auth`.
