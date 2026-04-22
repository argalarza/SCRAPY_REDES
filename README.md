# Instagram Scraper Pro (MVP)

Proyecto simplificado y profesional para extraer hasta 10 publicaciones de un perfil de Instagram usando:

- Scrapy
- Playwright
- Cookies / storage state
- FastAPI
- Frontend HTML/CSS/JS

## 1. Crear entorno virtual

```bash
python -m venv .venv
```

### Windows PowerShell

```bash
.venv\Scripts\Activate.ps1
```

## 2. Instalar dependencias

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## 3. Generar cookies / storage state

```bash
python scripts/save_instagram_storage_state.py
```

Esto guardará el archivo en:

```text
auth/instagram_storage_state.json
```

## 4. Levantar backend

Desde la raíz del proyecto:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

## 5. Levantar frontend

En otra terminal:

```bash
cd frontend
python -m http.server 5500
```

Abre:

```text
http://localhost:5500
```

## 6. Qué hace

- El usuario pega una URL de perfil
- Se ejecuta el scraping de hasta 10 publicaciones
- Se muestran KPIs y tarjetas en el frontend

## Nota

Instagram cambia mucho su estructura. Este proyecto está preparado como MVP funcional, pero puede requerir ajustes futuros en el spider si Instagram modifica el DOM o sus respuestas internas.
