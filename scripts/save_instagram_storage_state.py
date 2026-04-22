from pathlib import Path
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
AUTH_DIR = ROOT / "auth"
STATE_FILE = AUTH_DIR / "instagram_storage_state.json"


def main() -> None:
    AUTH_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://www.instagram.com/accounts/login/", wait_until="domcontentloaded")
        print("Inicia sesión manualmente en Instagram.")
        input("Cuando ya estés logueado y veas tu feed o perfil, presiona ENTER aquí...")
        context.storage_state(path=str(STATE_FILE))
        browser.close()

    print(f"Storage state guardado en: {STATE_FILE}")


if __name__ == "__main__":
    main()
