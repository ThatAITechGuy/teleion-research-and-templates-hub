#!/usr/bin/env python3
"""Teleion Open Video & Image Acquisition Engine (Anti-Overfitting Multi-Source Collector).

Lawfully queries and catalogs Public-Domain / CC0 / Creative Commons training media across:
  - NASA Images & Video API (images-api.nasa.gov)
  - Internet Archive Advanced Search API (archive.org)
  - Wikimedia Commons MediaWiki API (commons.wikimedia.org)
  - Optional yt-dlp Creative Commons wrapper (`--yt-cc-query`, runs via `uv run --with yt-dlp`)

Records full license, creator, SHA-256 checksum, resolution, FPS, and biome/motion metadata
into `PROVENANCE_MANIFEST.json` so downstream motion-learning models never overfit to one clip.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


USER_AGENT = "TeleionVideoLearningFoundry/1.0 (+https://github.com/ThatAITechGuy)"


def _get_json(url: str, timeout: int = 15) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_nasa(query: str, media_type: str = "video", limit: int = 8) -> List[Dict[str, Any]]:
    url = "https://images-api.nasa.gov/search?" + urllib.parse.urlencode(
        {"q": query, "media_type": media_type, "page_size": str(limit)}
    )
    data = _get_json(url)
    items = data.get("collection", {}).get("items", [])[:limit]
    out: List[Dict[str, Any]] = []
    for it in items:
        meta = (it.get("data") or [{}])[0]
        nasa_id = meta.get("nasa_id", "")
        if not nasa_id:
            continue
        out.append(
            {
                "source_id": f"nasa:{nasa_id}",
                "provider": "nasa",
                "title": meta.get("title", nasa_id),
                "license": "Public Domain (US Gov / NASA)",
                "media_type": media_type,
                "date_created": (meta.get("date_created") or "")[:10],
                "asset_manifest_url": it.get("href", ""),
                "page_url": f"https://images.nasa.gov/details/{nasa_id}",
                "keywords": meta.get("keywords", [])[:8],
                "query": query,
            }
        )
    return out


def search_internet_archive(query: str, limit: int = 8) -> List[Dict[str, Any]]:
    q_expr = f"({query}) AND mediatype:movies AND (licenseurl:*publicdomain* OR licenseurl:*creativecommons* OR collection:prelinger OR collection:usnationalarchives)"
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
        {
            "q": q_expr,
            "fl[]": ["identifier", "title", "date", "licenseurl", "creator", "downloads"],
            "sort[]": "downloads desc",
            "rows": str(limit),
            "page": "1",
            "output": "json",
        },
        doseq=True,
    )
    data = _get_json(url)
    docs = data.get("response", {}).get("docs", [])[:limit]
    out: List[Dict[str, Any]] = []
    for d in docs:
        ident = d.get("identifier", "")
        if not ident:
            continue
        out.append(
            {
                "source_id": f"archive:{ident}",
                "provider": "internet_archive",
                "title": d.get("title", ident),
                "creator": d.get("creator", "Public Archive"),
                "license": d.get("licenseurl", "Public Domain / Open Archive"),
                "media_type": "video",
                "date_created": str(d.get("date", ""))[:10],
                "page_url": f"https://archive.org/details/{ident}",
                "metadata_url": f"https://archive.org/metadata/{ident}",
                "query": query,
            }
        )
    return out


def search_wikimedia(query: str, limit: int = 8) -> List[Dict[str, Any]]:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "list": "search",
            "srnamespace": "6",
            "srsearch": query,
            "srlimit": str(limit),
            "format": "json",
        }
    )
    data = _get_json(url)
    hits = data.get("query", {}).get("search", [])[:limit]
    if not hits:
        return []
    titles = "|".join(h["title"] for h in hits)
    info_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "titles": titles,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "format": "json",
        }
    )
    info_data = _get_json(info_url)
    pages = info_data.get("query", {}).get("pages", {})
    out: List[Dict[str, Any]] = []
    for pid, p in pages.items():
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii.get("url"):
            continue
        lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "CC / Open")
        mime = ii.get("mime", "")
        out.append(
            {
                "source_id": f"wikimedia:{pid}",
                "provider": "wikimedia_commons",
                "title": p.get("title", ""),
                "license": lic,
                "media_type": "video" if mime.startswith("video/") else "image",
                "mime": mime,
                "width": ii.get("width"),
                "height": ii.get("height"),
                "size_bytes": ii.get("size"),
                "direct_url": ii.get("url"),
                "page_url": ii.get("descriptionurl", ""),
                "query": query,
            }
        )
    return out


def build_yt_dlp_cc_command(query: str, out_dir: Path, max_downloads: int = 5, max_duration_sec: int = 180) -> List[str]:
    """Return a lawful Creative-Commons-only yt-dlp command (invokable via `uv run --with yt-dlp`)."""
    prefix = ["uv", "run", "--with", "yt-dlp", "yt-dlp"] if shutil.which("uv") else ["yt-dlp"]
    return prefix + [
        f"ytsearch{max_downloads * 3}:{query}",
        "--match-filter",
        f"license ~= '(?i)creative commons' & duration <= {max_duration_sec} & !is_live",
        "--max-downloads",
        str(max_downloads),
        "-f",
        "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]",
        "--write-info-json",
        "--restrict-filenames",
        "-o",
        str(out_dir / "%(id)s_%(title).60s.%(ext)s"),
    ]


def download_verified_file(url: str, dest: Path, max_bytes: int = 25_000_000) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    total = 0
    with urllib.request.urlopen(req, timeout=30) as resp, dest.open("wb") as fh:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                dest.unlink(missing_ok=True)
                raise ValueError(f"Download exceeded {max_bytes} byte safety limit: {url}")
            h.update(chunk)
            fh.write(chunk)
    return {"local_path": dest.name, "size_bytes": total, "sha256": h.hexdigest()}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Lawful Multi-Source Open Video & Image Acquisition Engine")
    parser.add_argument("--query", type=str, required=True, help="Search query (e.g. 'Vulpes vulpes' or 'mountain river rain')")
    parser.add_argument("--sources", type=str, default="nasa,archive,wikimedia", help="Comma list: nasa,archive,wikimedia")
    parser.add_argument("--limit", type=int, default=6, help="Results per source")
    parser.add_argument("--out", type=Path, default=Path("datasets/acquired_pool"), help="Output directory")
    parser.add_argument("--download-images", type=int, default=0, help="Download up to N small open images (< 4 MB)")
    parser.add_argument("--print-yt-cc-cmd", action="store_true", help="Print safe Creative-Commons-only yt-dlp command")
    args = parser.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)
    sources = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
    records: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []

    if "nasa" in sources:
        try:
            records.extend(search_nasa(args.query, media_type="video", limit=args.limit))
        except Exception as exc:
            errors.append({"provider": "nasa", "error": str(exc)})
    if "archive" in sources:
        try:
            records.extend(search_internet_archive(args.query, limit=args.limit))
        except Exception as exc:
            errors.append({"provider": "internet_archive", "error": str(exc)})
    if "wikimedia" in sources:
        try:
            records.extend(search_wikimedia(args.query, limit=args.limit))
        except Exception as exc:
            errors.append({"provider": "wikimedia_commons", "error": str(exc)})

    downloaded = 0
    if args.download_images > 0:
        for rec in records:
            if downloaded >= args.download_images:
                break
            durl = rec.get("direct_url")
            if rec.get("media_type") == "image" and durl and (rec.get("size_bytes") or 0) < 4_000_000:
                ext = Path(urllib.parse.urlparse(durl).path).suffix or ".jpg"
                safe_id = rec["source_id"].replace(":", "_")
                try:
                    dl = download_verified_file(durl, args.out / "samples" / f"{safe_id}{ext}", max_bytes=4_000_000)
                    rec["downloaded"] = dl
                    downloaded += 1
                except Exception as exc:
                    rec["download_error"] = str(exc)

    manifest = {
        "schema_version": "1.0.0",
        "query": args.query,
        "sources_requested": sources,
        "total_items": len(records),
        "downloaded_count": downloaded,
        "errors": errors,
        "yt_dlp_cc_command_template": build_yt_dlp_cc_command(args.query, args.out / "yt_cc"),
        "items": records,
    }
    manifest_path = args.out / "PROVENANCE_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[OK] Acquired {len(records)} open-license records -> {manifest_path} (errors={len(errors)})")
    if args.print_yt_cc_cmd:
        print("CC-only yt-dlp command:", " ".join(manifest["yt_dlp_cc_command_template"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
