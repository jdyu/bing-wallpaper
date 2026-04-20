"""Bing wallpaper API client."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional
from urllib.parse import urlparse

import requests

BING_HOST = "https://www.bing.com"
ARCHIVE_URL = BING_HOST + "/HPImageArchive.aspx"
USER_AGENT = "Mozilla/5.0 (compatible; BingWallpaperApp/1.0)"
DEFAULT_MKT = "zh-CN"

_INVALID_CHARS = re.compile(r'[\\/:*?"<>|\n\r\t]')


@dataclass
class WallpaperItem:
    startdate: str           # "YYYYMMDD"
    date_iso: str            # "YYYY-MM-DD"
    title: str               # 主标题
    copyright: str           # 完整版权/描述
    caption: str             # 用于文件名的来源信息
    urlbase: str             # 用于拼接不同分辨率
    preview_url: str         # 小图
    full_url: str            # 最高分辨率（优先 UHD）
    fallback_url: str        # 默认 1920x1080

    @property
    def extension(self) -> str:
        return _extension_from_url(self.full_url) or ".jpg"

    @property
    def filename(self) -> str:
        base = sanitize_filename(self.caption) or "bing"
        return f"{self.date_iso}_{base}{self.extension}"


def sanitize_filename(name: str, max_len: int = 180) -> str:
    cleaned = _INVALID_CHARS.sub("_", name).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:max_len]


def _extension_from_url(url: str) -> str:
    path = urlparse(url).path
    ext = os.path.splitext(path)[1]
    return ext if ext and len(ext) <= 5 else ""


def fetch_archive(n: int = 8, mkt: str = DEFAULT_MKT, timeout: int = 15) -> List[WallpaperItem]:
    """Fetch metadata for the past `n` days (idx=0 is today).

    Bing API returns up to 8 days via a single call.
    """
    params = {"format": "js", "idx": 0, "n": max(1, min(n, 8)), "mkt": mkt}
    r = requests.get(
        ARCHIVE_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    return [_parse_item(img) for img in data.get("images", [])]


def _parse_item(img: dict) -> WallpaperItem:
    startdate = img.get("startdate", "")
    date_iso = (
        f"{startdate[:4]}-{startdate[4:6]}-{startdate[6:]}" if len(startdate) == 8 else startdate
    )
    title = img.get("title") or ""
    copyright_ = img.get("copyright") or ""
    # Prefer copyright (which in zh-CN contains the descriptive caption) for filename
    caption = copyright_ or title or "bing"
    urlbase = img.get("urlbase", "")
    default_url = img.get("url", "")
    preview = BING_HOST + urlbase + "_400x240.jpg" if urlbase else BING_HOST + default_url
    full = BING_HOST + urlbase + "_UHD.jpg" if urlbase else BING_HOST + default_url
    fallback = BING_HOST + default_url if default_url else full
    return WallpaperItem(
        startdate=startdate,
        date_iso=date_iso,
        title=title,
        copyright=copyright_,
        caption=caption,
        urlbase=urlbase,
        preview_url=preview,
        full_url=full,
        fallback_url=fallback,
    )


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    r.raise_for_status()
    return r.content


def download_to_file(
    item: WallpaperItem,
    dest_dir: Path,
    progress: Optional[Callable[[int, int], None]] = None,
    timeout: int = 120,
) -> Path:
    """Download the highest-resolution wallpaper. Returns the final path.

    Tries UHD first, falls back to default resolution.
    """
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / item.filename
    tmp = dest.with_suffix(dest.suffix + ".part")

    last_err: Optional[Exception] = None
    for url in (item.full_url, item.fallback_url):
        if not url:
            continue
        try:
            with requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
                stream=True,
            ) as r:
                r.raise_for_status()
                total = int(r.headers.get("Content-Length") or 0)
                written = 0
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(64 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        written += len(chunk)
                        if progress:
                            progress(written, total)
            tmp.replace(dest)
            return dest
        except Exception as e:
            last_err = e
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
    raise RuntimeError(f"download failed: {last_err}")
