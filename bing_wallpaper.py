#!/usr/bin/env python3
"""Download today's Bing wallpaper, naming the file with Bing's caption."""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

BING_API = "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=zh-CN"
BING_HOST = "https://www.bing.com"
SAVE_DIR = Path(os.environ.get("BING_WALLPAPER_DIR", Path.home() / "Pictures" / "BingWallpapers"))
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X) BingWallpaper/1.0"

INVALID_CHARS = re.compile(r'[\\/:*?"<>|\n\r\t]')


def sanitize(name: str, max_len: int = 180) -> str:
    cleaned = INVALID_CHARS.sub("_", name).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:max_len] or "bing"


def http_get(url: str, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_metadata() -> dict:
    with http_get(BING_API) as resp:
        return json.load(resp)


def download(url: str, dest: Path) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    with http_get(url, timeout=120) as resp, open(tmp, "wb") as f:
        while chunk := resp.read(64 * 1024):
            f.write(chunk)
    tmp.replace(dest)


def update_latest(dest: Path) -> None:
    latest = SAVE_DIR / "latest.jpg"
    try:
        if latest.is_symlink() or latest.exists():
            latest.unlink()
        latest.symlink_to(dest.name)
    except OSError as e:
        print(f"warn: cannot update latest symlink: {e}", file=sys.stderr)


def log(msg: str) -> None:
    print(f"[{datetime.now().isoformat(timespec='seconds')}] {msg}", flush=True)


def main() -> int:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_metadata()
    image = data["images"][0]

    startdate = image["startdate"]  # YYYYMMDD
    date_str = f"{startdate[:4]}-{startdate[4:6]}-{startdate[6:]}"

    # zh-CN puts the descriptive title inside `copyright`, e.g.
    # "群山掩映下的圣米歇尔山修道院，法国 (© Mathew Roberts/Getty Images)"
    caption = image.get("copyright") or image.get("title") or "bing"
    filename = f"{date_str}_{sanitize(caption)}.jpg"
    dest = SAVE_DIR / filename

    if dest.exists() and dest.stat().st_size > 0:
        log(f"already have {dest.name}")
        update_latest(dest)
        return 0

    url_base = image["urlbase"]
    candidates = [
        f"{BING_HOST}{url_base}_UHD.jpg",
        f"{BING_HOST}{image['url']}",
    ]

    last_err: Exception | None = None
    for url in candidates:
        try:
            download(url, dest)
            log(f"saved {dest.name} ({dest.stat().st_size} bytes)")
            update_latest(dest)
            return 0
        except Exception as e:  # network errors, HTTP errors, etc.
            last_err = e
            log(f"try failed {url}: {e}")

    log(f"download failed: {last_err}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
