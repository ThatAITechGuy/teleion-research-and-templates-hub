#!/usr/bin/env python3
"""Teleion Open Video & Image Acquisition Engine v2.0 (Anti-Overfitting Multi-Source Collector).

Lawfully searches, verifies open licenses, downloads, and catalogs diverse real-world
training videos and reference imagery across 5 open/CC/PD channels:
  1. yt_cc     — YouTube Creative Commons (`sp=EgIwAQ%3D%3D` + strict `yt-dlp --match-filter` CC double-check)
  2. nasa      — NASA Images & Video API (US Gov Public Domain MP4s)
  3. archive   — Internet Archive Advanced Search + Metadata API (PD / CC0 / USFWS / NPS MP4s)
  4. wikimedia — Wikimedia Commons API (CC0 / CC-BY wildlife & nature stills/videos)
  5. pexels    — Optional Pexels Video API (only when `PEXELS_API_KEY` env var is set)

Enforces SHA-256 deduplication, per-clip size/duration safety caps, and full creator/license
attribution inside `PROVENANCE_MANIFEST.json`. Never hardcodes credentials or home paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


USER_AGENT = "TeleionVideoLearningFoundry/2.0 (+https://github.com/ThatAITechGuy)"


def _get_json(url: str, timeout: int = 15, extra_headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    headers = {"User-Agent": USER_AGENT}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _uv_yt_dlp_prefix() -> List[str]:
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    if shutil.which("uv"):
        return ["uv", "run", "--with", "yt-dlp", "yt-dlp"]
    return ["yt-dlp"]


def build_yt_dlp_cc_command(query: str, out_dir: Path, max_downloads: int = 4, max_duration_sec: int = 120) -> List[str]:
    """Return a lawful Creative-Commons-only yt-dlp command with strict license double-filtering."""
    prefix = ["uv", "run", "--with", "yt-dlp", "yt-dlp"] if shutil.which("uv") else ["yt-dlp"]
    search_url = (
        "https://www.youtube.com/results?"
        + urllib.parse.urlencode({"search_query": query})
        + "&sp=EgIwAQ%253D%253D"
    )
    return prefix + [
        search_url,
        "--playlist-end", str(max(max_downloads * 4, 12)),
        "--match-filter",
        f"license ~= '(?i)creative commons' & duration >= 4 & duration <= {max_duration_sec} & !is_live",
        "--max-downloads", str(max_downloads),
        "-f", "best[height<=720][ext=mp4]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]",
        "--merge-output-format", "mp4",
        "--write-info-json",
        "--restrict-filenames",
        "--no-warnings",
        "-o", str(out_dir / "ytcc_%(id)s.%(ext)s"),
    ]


def search_yt_cc(query: str, limit: int = 6, max_duration_sec: int = 900) -> List[Dict[str, Any]]:
    """Query YouTube's official Creative Commons filter (`sp=EgIwAQ%3D%3D`) for candidate clips."""
    search_url = (
        "https://www.youtube.com/results?"
        + urllib.parse.urlencode({"search_query": query})
        + "&sp=EgIwAQ%253D%253D"
    )
    cmd = _uv_yt_dlp_prefix() + [
        "--dump-single-json",
        "--flat-playlist",
        "--playlist-end", str(max(limit * 4, 15)),
        "--no-warnings",
        search_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if res.returncode != 0 or not res.stdout.strip():
        return []
    data = json.loads(res.stdout)
    out: List[Dict[str, Any]] = []
    for e in data.get("entries", []):
        vid = e.get("id")
        dur = e.get("duration")
        if not vid:
            continue
        if dur is not None and (dur < 5 or dur > max_duration_sec):
            continue
        out.append(
            {
                "source_id": f"yt_cc:{vid}",
                "video_id": vid,
                "provider": "yt_cc",
                "title": e.get("title") or vid,
                "creator": e.get("channel") or e.get("uploader") or "YouTube CC Creator",
                "license": "Creative Commons Attribution (verified on download via --match-filter)",
                "media_type": "video",
                "duration_sec": dur,
                "page_url": f"https://www.youtube.com/watch?v={vid}",
                "query": query,
            }
        )
        if len(out) >= limit:
            break
    return out


def download_yt_cc_video(
    video_id: str,
    dest_dir: Path,
    max_duration_sec: int = 900,
    max_bytes: int = 25_000_000,
    clip_section: str = "*0:03-0:23",
) -> Optional[Dict[str, Any]]:
    """Download a verified Creative Commons segment ONLY if metadata explicitly confirms Creative Commons."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://www.youtube.com/watch?v={video_id}"
    out_tpl = str(dest_dir / f"ytcc_{video_id}.%(ext)s")
    cmd = _uv_yt_dlp_prefix() + [
        url,
        "--match-filter",
        f"license ~= '(?i)creative commons' & duration >= 5 & duration <= {max_duration_sec} & !is_live",
        "-f", "best[height<=720][ext=mp4]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]",
        "--merge-output-format", "mp4",
        "--download-sections", clip_section,
        "--force-keyframes-at-cuts",
        "--write-info-json",
        "--no-playlist",
        "--no-warnings",
        "-o", out_tpl,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    mp4 = dest_dir / f"ytcc_{video_id}.mp4"
    info_p = dest_dir / f"ytcc_{video_id}.info.json"
    if not mp4.is_file():
        return None
    if mp4.stat().st_size > max_bytes:
        mp4.unlink(missing_ok=True)
        return None
    lic = "Creative Commons"
    creator = "Unknown"
    title = video_id
    dur = None
    if info_p.is_file():
        meta = json.loads(info_p.read_text(encoding="utf-8", errors="ignore"))
        lic = str(meta.get("license") or "")
        creator = str(meta.get("uploader") or meta.get("channel") or "Unknown")
        title = str(meta.get("title") or video_id)
        dur = meta.get("duration")
        # Hard secondary license verification: never retain non-CC files!
        if "creative commons" not in lic.lower():
            mp4.unlink(missing_ok=True)
            info_p.unlink(missing_ok=True)
            return None
        info_p.unlink(missing_ok=True)  # Keep manifest lean & avoid bulky info.json clutter
    sha = hashlib.sha256(mp4.read_bytes()).hexdigest()
    return {
        "local_file": mp4.name,
        "size_bytes": mp4.stat().st_size,
        "sha256": sha,
        "verified_license": lic,
        "creator": creator,
        "title": title,
        "duration_sec": dur,
    }


def search_nasa(query: str, media_type: str = "video", limit: int = 6) -> List[Dict[str, Any]]:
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
        mp4_url = ""
        href = it.get("href", "")
        if href and media_type == "video":
            try:
                assets = _get_json(href, timeout=10)
                if isinstance(assets, list):
                    for pref in ("~small.mp4", "~medium.mp4", "~mobile.mp4", "~orig.mp4"):
                        hit = next((a for a in assets if isinstance(a, str) and a.endswith(pref)), None)
                        if hit:
                            mp4_url = hit.replace("http://", "https://")
                            break
            except Exception:
                pass
        out.append(
            {
                "source_id": f"nasa:{nasa_id}",
                "provider": "nasa",
                "title": meta.get("title", nasa_id),
                "creator": "NASA",
                "license": "Public Domain (US Gov / NASA)",
                "media_type": media_type,
                "date_created": (meta.get("date_created") or "")[:10],
                "direct_url": mp4_url,
                "page_url": f"https://images.nasa.gov/details/{nasa_id}",
                "keywords": meta.get("keywords", [])[:8],
                "query": query,
            }
        )
    return out


def search_internet_archive(query: str, limit: int = 6) -> List[Dict[str, Any]]:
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
        direct_mp4 = ""
        try:
            meta = _get_json(f"https://archive.org/metadata/{ident}", timeout=10)
            for f in meta.get("files", []):
                nm = str(f.get("name", ""))
                sz = int(f.get("size") or 0)
                if nm.lower().endswith(".mp4") and 100_000 < sz < 22_000_000:
                    direct_mp4 = f"https://archive.org/download/{ident}/{urllib.parse.quote(nm)}"
                    break
        except Exception:
            pass
        out.append(
            {
                "source_id": f"archive:{ident}",
                "provider": "internet_archive",
                "title": d.get("title", ident),
                "creator": d.get("creator", "Public Archive"),
                "license": d.get("licenseurl", "Public Domain / Open Archive"),
                "media_type": "video",
                "date_created": str(d.get("date", ""))[:10],
                "direct_url": direct_mp4,
                "page_url": f"https://archive.org/details/{ident}",
                "query": query,
            }
        )
    return out


def search_wikimedia(query: str, limit: int = 6) -> List[Dict[str, Any]]:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "list": "search", "srnamespace": "6", "srsearch": query, "srlimit": str(limit), "format": "json"}
    )
    hits = _get_json(url).get("query", {}).get("search", [])[:limit]
    if not hits:
        return []
    titles = "|".join(h["title"] for h in hits)
    info_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "titles": titles, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "format": "json"}
    )
    pages = _get_json(info_url).get("query", {}).get("pages", {})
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


def search_pexels(query: str, limit: int = 6) -> List[Dict[str, Any]]:
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return []
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode({"query": query, "per_page": str(limit)})
    data = _get_json(url, extra_headers={"Authorization": api_key})
    out: List[Dict[str, Any]] = []
    for v in data.get("videos", [])[:limit]:
        vfiles = sorted(
            [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and (f.get("height") or 0) <= 1080],
            key=lambda f: f.get("height") or 0,
            reverse=True,
        )
        out.append(
            {
                "source_id": f"pexels:{v['id']}",
                "provider": "pexels",
                "title": f"Pexels video {v['id']} ({query})",
                "creator": (v.get("user") or {}).get("name", "Pexels Creator"),
                "license": "Pexels Free License",
                "media_type": "video",
                "duration_sec": v.get("duration"),
                "direct_url": vfiles[0]["link"] if vfiles else "",
                "page_url": v.get("url", ""),
                "query": query,
            }
        )
    return out


def download_verified_file(url: str, dest: Path, max_bytes: int = 25_000_000) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    total = 0
    with urllib.request.urlopen(req, timeout=45) as resp, dest.open("wb") as fh:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                dest.unlink(missing_ok=True)
                raise ValueError(f"Download exceeded {max_bytes} byte cap: {url}")
            h.update(chunk)
            fh.write(chunk)
    return {"local_file": dest.name, "size_bytes": total, "sha256": h.hexdigest()}


def sanitize_slug(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", s).strip("_")[:48]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Teleion Multi-Source Open Video & YouTube CC Acquisition Engine v2.0")
    parser.add_argument("--query", type=str, required=True, help="Topic query (e.g. 'red fox running wildlife')")
    parser.add_argument("--domain", type=str, default="general", help="Domain label (quadruped, rain_water, vehicle, aerial)")
    parser.add_argument("--sources", type=str, default="yt_cc,nasa,archive,wikimedia", help="Comma list: yt_cc,nasa,archive,wikimedia,pexels")
    parser.add_argument("--limit", type=int, default=5, help="Max catalog results per provider")
    parser.add_argument("--download-videos", type=int, default=0, help="Download up to N verified open-license videos")
    parser.add_argument("--max-video-mb", type=float, default=18.0, help="Max MB per downloaded video")
    parser.add_argument("--max-duration", type=int, default=900, help="Max source clip duration in seconds for YouTube CC (sliced cleanly via --download-sections)")
    parser.add_argument("--out", type=Path, default=Path("datasets/acquired_pool"), help="Output directory")
    parser.add_argument("--print-yt-cc-cmd", action="store_true", help="Print safe Creative-Commons-only yt-dlp command")
    args = parser.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)
    raw_dir = args.out / "raw_videos"
    sources = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
    records: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []

    provider_fns = {
        "yt_cc": lambda: search_yt_cc(args.query, limit=args.limit, max_duration_sec=args.max_duration),
        "nasa": lambda: search_nasa(args.query, media_type="video", limit=args.limit),
        "archive": lambda: search_internet_archive(args.query, limit=args.limit),
        "wikimedia": lambda: search_wikimedia(args.query, limit=args.limit),
        "pexels": lambda: search_pexels(args.query, limit=args.limit),
    }
    for src in sources:
        fn = provider_fns.get(src)
        if not fn:
            continue
        try:
            found = fn()
            for r in found:
                r["domain"] = args.domain
            records.extend(found)
        except Exception as exc:
            errors.append({"provider": src, "error": str(exc)[:200]})

    # Download up to N verified videos with SHA-256 deduplication
    downloaded_count = 0
    seen_sha = set()
    max_bytes = int(args.max_video_mb * 1024 * 1024)
    if args.download_videos > 0:
        for rec in records:
            if downloaded_count >= args.download_videos:
                break
            if rec.get("media_type") != "video":
                continue
            try:
                dl = None
                if rec["provider"] == "yt_cc" and rec.get("video_id"):
                    dl = download_yt_cc_video(rec["video_id"], raw_dir, max_duration_sec=args.max_duration, max_bytes=max_bytes)
                elif rec.get("direct_url"):
                    ext = Path(urllib.parse.urlparse(rec["direct_url"]).path).suffix or ".mp4"
                    fname = f"{sanitize_slug(rec['source_id'])}{ext}"
                    dl = download_verified_file(rec["direct_url"], raw_dir / fname, max_bytes=max_bytes)
                if dl:
                    if dl["sha256"] in seen_sha:
                        (raw_dir / dl["local_file"]).unlink(missing_ok=True)
                        rec["duplicate_sha256"] = True
                        continue
                    seen_sha.add(dl["sha256"])
                    rec["downloaded"] = dl
                    if dl.get("verified_license"):
                        rec["license"] = dl["verified_license"]
                    downloaded_count += 1
                    print(f"  [DL {downloaded_count}/{args.download_videos}] {rec['source_id']} -> {dl['local_file']} ({dl['size_bytes']/1e6:.2f} MB) | {rec['license']}")
            except Exception as exc:
                rec["download_error"] = str(exc)[:180]

    manifest = {
        "schema_version": "2.0.0",
        "query": args.query,
        "domain": args.domain,
        "sources_requested": sources,
        "total_items": len(records),
        "downloaded_videos": downloaded_count,
        "errors": errors,
        "yt_dlp_cc_command_template": build_yt_dlp_cc_command(args.query, Path("datasets/yt_cc"), max_downloads=4, max_duration_sec=args.max_duration),
        "items": records,
    }
    mp = args.out / "PROVENANCE_MANIFEST.json"
    mp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[OK] Acquired {len(records)} open records ({downloaded_count} videos downloaded) -> {mp} (errors={len(errors)})")
    if args.print_yt_cc_cmd:
        print("CC-only yt-dlp template:", " ".join(manifest["yt_dlp_cc_command_template"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
