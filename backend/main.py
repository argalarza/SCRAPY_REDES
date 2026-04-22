from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
SCRAPERS_DIR = BASE_DIR / "scrapers"
RAW_FILE = DATA_DIR / "raw_posts.jsonl"

app = FastAPI(title="Instagram Scraper API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CrawlRequest(BaseModel):
    profile_url: str
    limit: int = Field(default=10, ge=1, le=10)
    headless: bool = True
    use_cookies: bool = True
    storage_state_file: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/crawl")
def crawl(req: CrawlRequest):
    spider = "instagram_profile"

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if RAW_FILE.exists():
        RAW_FILE.unlink()

    storage_state = req.storage_state_file or str(
        BASE_DIR / "auth" / "instagram_storage_state.json"
    )

    cmd = [
        sys.executable,
        "-m",
        "scrapy",
        "crawl",
        spider,
        "-a",
        f"profile_url={req.profile_url}",
        "-a",
        f"limit={req.limit}",
        "-a",
        f"headless={str(req.headless).lower()}",
        "-a",
        f"use_cookies={str(req.use_cookies).lower()}",
        "-a",
        f"storage_state_file={storage_state}",
        "-s",
        f'FEEDS={{"{RAW_FILE.as_posix()}": {{"format": "jsonlines", "encoding": "utf8"}}}}',
    ]

    result = subprocess.run(
        cmd,
        cwd=SCRAPERS_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Error ejecutando el spider",
                "stderr": result.stderr[-4000:],
                "stdout": result.stdout[-4000:],
                "command": cmd,
            },
        )

    return {
        "success": True,
        "returncode": result.returncode,
        "stdout": result.stdout[-4000:],
        "stderr": result.stderr[-4000:],
        "output_file": str(RAW_FILE),
        "command": cmd,
        "message": "Scraping completado correctamente",
    }


@app.get("/posts")
def get_posts():
    if not RAW_FILE.exists():
        return {"posts": []}

    posts = []
    with open(RAW_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                posts.append(json.loads(line))
            except Exception:
                continue

    return {"posts": posts}