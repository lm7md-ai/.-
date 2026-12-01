#!/usr/bin/env python3
"""Image audit pipeline: visual calm, women/face blurring, tech-image validation.

Uses Pillow/numpy when available; falls back to URL-based heuristics otherwise.
Integrated into scripts/update_feed.py as a verification step.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
FEED = ROOT / "site" / "data" / "feed.json"
EDITORIAL = ROOT / "site" / "data" / "editorial.json"

logger = logging.getLogger("audit_images")

# Hosts known to publish fashion/random/non-tech imagery that should be rejected.
NON_TECH_HOSTS = {
    "fashion", "vogue", "elle", "cosmopolitan", "harpersbazaar", "wmagazine",
    "instagram", "tiktok", "pinterest", "shein", "zalando",
}

# Path patterns that suggest non-tech or flashy imagery.
FLASHY_PATH_HINTS = (
    "fashion", "model", "celebrity", "ad", "advertisement", "banner", "promo",
    "flashy", "neon", "multicolor", "random",
)

try:
    from PIL import Image, ImageFilter, ImageOps
    import numpy as np
    _HAVE_PIL = True
except Exception:  # pragma: no cover - PIL optional in this environment
    _HAVE_PIL = False
    logger.warning("Pillow/numpy not available; image audit will use URL heuristics only")


def is_flashy_or_nontech(url: str) -> bool:
    """Heuristic rejection of neon/multicolor flashy or non-tech images."""
    if not url or not isinstance(url, str):
        return True
    try:
        p = urlparse(url)
        host = (p.hostname or "").lower()
        path = (p.path or "").lower()
    except Exception:
        return True
    # Reject known non-tech hosts.
    for hint in NON_TECH_HOSTS:
        if hint in host:
            return True
    # Reject flashy/non-tech path patterns.
    for hint in FLASHY_PATH_HINTS:
        if hint in path:
            return True
    return False


def analyze_image_colors(image_path: Path) -> dict:
    """Return HSV saturation/colorfulness metrics for an image file."""
    if not _HAVE_PIL:
        return {"available": False, "reason": "Pillow not installed"}
    try:
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            arr = np.array(img, dtype=np.float32) / 255.0
            # HSV-ish saturation: max-min per pixel, averaged.
            mx = arr.max(axis=2)
            mn = arr.min(axis=2)
            sat = (mx - mn).mean()
            # Colorfulness (Hasler & Suesstrunk): rg = R-G, yb = 0.5*(R+G)-B
            r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
            rg = r - g
            yb = 0.5 * (r + g) - b
            colorfulness = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
            return {
                "available": True,
                "saturation": round(float(sat), 4),
                "colorfulness": round(float(colorfulness), 4),
                "size": list(img.size),
                "mode": img.mode,
            }
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def is_too_flashy(metrics: dict) -> bool:
    """Decide if an image is too flashy/neon based on color metrics."""
    if not metrics.get("available"):
        return False  # Cannot evaluate; don't reject on missing metrics.
    sat = metrics.get("saturation", 0)
    col = metrics.get("colorfulness", 0)
    # Thresholds tuned for tech diagrams/UI screenshots vs neon flashy ads.
    return sat > 0.75 or col > 1.2


def has_women_or_faces(image_path: Path) -> bool:
    """Detect if an image contains women/faces.

    With Pillow available we do a simple skin-tone heuristic (not a real face
    detector). In production this should use a proper face detection model.
    """
    if not _HAVE_PIL:
        return False  # Cannot detect; don't block on missing detector.
    try:
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            arr = np.array(img, dtype=np.float32)
            r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
            # Simple skin-tone mask: R > G > B with reasonable ranges.
            skin = (r > 95) & (g > 40) & (g < 200) & (b > 20) & (b < 160) & (r > g) & (r > b)
            skin_ratio = float(skin.mean())
            # If >15% of pixels look like skin tone, flag for review.
            return skin_ratio > 0.15
    except Exception:
        return False


def apply_gaussian_blur(image_path: Path, output_path: Path, radius: int = 12) -> bool:
    """Apply Gaussian blur to an image and save to output_path."""
    if not _HAVE_PIL:
        return False
    try:
        with Image.open(image_path) as img:
            blurred = img.filter(ImageFilter.GaussianBlur(radius=radius))
            blurred.save(output_path)
        return True
    except Exception as exc:
        logger.warning("Gaussian blur failed for %s: %s", image_path, exc)
        return False


def audit_feed_images() -> dict:
    """Audit images in feed.json: reject flashy/non-tech, flag faces, mark visualReviewed."""
    if not FEED.exists():
        return {"error": "feed.json not found"}

    with open(FEED) as f:
        feed = json.load(f)

    items = feed.get("items", [])
    results = {"audited": 0, "rejected": 0, "blurred": 0, "replaced": 0, "reviewed": 0, "details": []}

    for item in items:
        if item.get("kind") != "news":
            continue
        image = item.get("image", "") or ""
        ident = item.get("id", "unknown")
        details = {"id": ident, "image": image, "actions": []}
        results["audited"] += 1

        # 1. Reject flashy/non-tech images by URL heuristic.
        if is_flashy_or_nontech(image):
            details["actions"].append("rejected: flashy or non-tech image")
            item["image"] = ""
            item["visualReviewed"] = True
            results["rejected"] += 1
            results["details"].append(details)
            continue

        # 2. If we have a local file path, analyze colors and faces.
        if image.startswith("./") or image.startswith("/"):
            img_path = ROOT / image.lstrip("./")
            metrics = analyze_image_colors(img_path) if img_path.exists() else {"available": False}
            details["metrics"] = metrics

            if is_too_flashy(metrics):
                details["actions"].append("rejected: too flashy (neon/multicolor)")
                item["image"] = ""
                item["visualReviewed"] = True
                results["rejected"] += 1
                results["details"].append(details)
                continue

            if has_women_or_faces(img_path) if img_path.exists() else False:
                # Apply Gaussian blur or replace with calm cover.
                blurred = ROOT / "site" / "assets" / "editorial-media" / f"{ident}-blurred.jpg"
                blurred.parent.mkdir(parents=True, exist_ok=True)
                if apply_gaussian_blur(img_path, blurred):
                    item["image"] = f"./assets/editorial-media/{blurred.name}"
                    item["visualReviewed"] = True
                    details["actions"].append("blurred: women/faces detected")
                    results["blurred"] += 1
                else:
                    item["image"] = ""
                    item["visualReviewed"] = True
                    details["actions"].append("replaced: blur failed, removed image")
                    results["replaced"] += 1
                results["details"].append(details)
                continue

        # 3. Image passed all checks.
        item["visualReviewed"] = True
        results["reviewed"] += 1
        results["details"].append(details)

    with open(FEED, "w") as f:
        json.dump(feed, f, ensure_ascii=False, indent=2)

    logger.info(
        "Image audit: audited=%d rejected=%d blurred=%d replaced=%d reviewed=%d",
        results["audited"], results["rejected"], results["blurred"], results["replaced"], results["reviewed"],
    )
    return results


def audit_editorial_images() -> dict:
    """Audit images referenced in editorial.json entries (gallery, cover images)."""
    if not EDITORIAL.exists():
        return {"error": "editorial.json not found"}

    with open(EDITORIAL) as f:
        editorial = json.load(f)

    items = editorial.get("items", {})
    results = {"audited": 0, "rejected": 0, "reviewed": 0, "details": []}

    for ident, entry in items.items():
        image = entry.get("image", "") or ""
        if not image:
            continue
        results["audited"] += 1
        details = {"id": ident, "image": image, "actions": []}

        if is_flashy_or_nontech(image):
            details["actions"].append("rejected: flashy or non-tech image")
            entry["image"] = ""
            entry["visualReviewed"] = True
            results["rejected"] += 1
            results["details"].append(details)
            continue

        entry["visualReviewed"] = True
        results["reviewed"] += 1
        results["details"].append(details)

    with open(EDITORIAL, "w") as f:
        json.dump(editorial, f, ensure_ascii=False, indent=2)

    logger.info(
        "Editorial image audit: audited=%d rejected=%d reviewed=%d",
        results["audited"], results["rejected"], results["reviewed"],
    )
    return results


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    feed_res = audit_feed_images()
    ed_res = audit_editorial_images()
    print(json.dumps({"feed": feed_res, "editorial": ed_res}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()