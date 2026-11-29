#!/usr/bin/env python3
"""Download Quiet Home wallpapers and logos locally.

Nothing is downloaded on the TV. Files land in ignored folders below
launcher/assets/ and are packaged by ./dev build. Uses macOS `sips` when
available, or Pillow (`PIL`) on Linux/Windows.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "launcher/assets"
LIMIT = 40 * 1024 * 1024
UA = {"User-Agent": "QuietHomeArt/0.1 (personal TV launcher)"}


def download(url):
    if not url.startswith("https://"):
        raise ValueError("Sources must use HTTPS.")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Refusing a redirect to an insecure URL.")
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Download exceeds the size limit.")
    return data


def commons_info(title, width):
    time.sleep(2)  # Commons rate-limits bursts.
    query = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "imageinfo", "format": "json",
                                    "iiprop": "url|size|extmetadata", "iiurlwidth": width})
    pages = json.loads(download("https://commons.wikimedia.org/w/api.php?" + query))["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise ValueError("Not found on Commons: " + title)
    return page["imageinfo"][0]


def plain(text):
    return re.sub(r"<[^>]+>", "", text or "").strip()


def sips(*args):
    subprocess.run(["sips", *args], check=True, capture_output=True)


def _pillow():
    try:
        from PIL import Image
    except ImportError as error:
        raise RuntimeError("Install Pillow (`pip install pillow`) to resize images when macOS `sips` is unavailable.") from error
    return Image


def cover(data, dest, width, height, quality="80"):
    """Scale to cover width x height, centre-crop, save as JPEG."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("sips"):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in"
            src.write_bytes(data)
            out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(src)],
                                 check=True, capture_output=True, text=True).stdout
            w = int(re.search(r"pixelWidth: (\d+)", out).group(1))
            h = int(re.search(r"pixelHeight: (\d+)", out).group(1))
            scale = max(width / w, height / h)
            sips("--resampleHeightWidth", str(math.ceil(h * scale)), str(math.ceil(w * scale)), str(src))
            sips("--cropToHeightWidth", str(height), str(width), str(src))
            sips("-s", "format", "jpeg", "-s", "formatOptions", quality, str(src), "--out", str(dest))
        return
    Image = _pillow()
    with Image.open(io.BytesIO(data)) as img:
        img = img.convert("RGB")
        scale = max(width / img.width, height / img.height)
        nw, nh = math.ceil(img.width * scale), math.ceil(img.height * scale)
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        left, top = (nw - width) // 2, (nh - height) // 2
        img.crop((left, top, left + width, top + height)).save(dest, format="JPEG", quality=int(quality))


def fit(data, dest, max_size):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("sips"):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in"
            src.write_bytes(data)
            sips("-Z", str(max_size), "-s", "format", "png", str(src), "--out", str(dest))
        return
    Image = _pillow()
    with Image.open(io.BytesIO(data)) as img:
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        img.save(dest, format="PNG")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wallpapers", action="store_true")
    p.add_argument("--logos", action="store_true")
    args = p.parse_args()
    if not (args.wallpapers or args.logos):
        p.error("Choose --wallpapers and/or --logos.")
    sources = json.loads((ROOT / "launcher/home-art-sources.json").read_text())
    receipts_path = ROOT / ".local/home-art-receipts.json"
    receipts = json.loads(receipts_path.read_text()) if receipts_path.exists() else {}
    failures = []

    if args.wallpapers:
        folder = ASSETS / "wallpapers"
        for n, entry in enumerate(sources["wallpapers"], 1):
            if (folder / f"{n:02d}.jpg").exists():
                continue  # Delete a file to fetch it again.
            try:
                info = commons_info(entry["file"], 3840)
                aspect = info["width"] / info["height"]
                info = commons_info(entry["file"], max(1920, math.ceil(1080 * aspect)))
                time.sleep(2)
                raw = download(info["thumburl"])
                dest = folder / f"{n:02d}.jpg"
                cover(raw, dest, 1920, 1080)
                meta = info.get("extmetadata", {})
                receipts["wallpapers/" + dest.name] = {
                    "source": entry["page"], "author": plain(meta.get("Artist", {}).get("value")),
                    "license": meta.get("LicenseShortName", {}).get("value", entry["license"]),
                    "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}
                print("Wallpaper", dest.name, "<-", entry["file"])
            except Exception as error:
                failures.append(entry["file"])
                print(entry["file"], error)

    if args.logos:
        for entry in sources["logos"]:
            if (ASSETS / entry["asset"]).exists():
                continue
            try:
                info = commons_info(entry["file"], entry["width"])
                dest = ASSETS / entry["asset"]
                fit(download(info["thumburl"]), dest, entry["width"])
                receipts[entry["asset"]] = {"source": entry["page"],
                                            "license": info.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")}
                print("Logo", entry["asset"])
            except Exception as error:
                failures.append(entry["file"])
                print(entry["file"], error)

    receipts_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    receipts_path.write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + "\n")
    if failures:
        raise SystemExit("Failed: " + ", ".join(failures))


if __name__ == "__main__":
    main()
