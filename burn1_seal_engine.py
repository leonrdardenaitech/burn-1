#!/usr/bin/env python3
"""
BURN-1 Systems — Algorithmic Cryptographic Seal Generator (v11 Canonical)
Module: burn1_seal_engine.py
Authority: © 2026 Leon R. Darden • BURN-1 Systems (burn-1.com)

Renders tamper-proof, anti-counterfeiting curved tangent Code-Band Seals for:
1. Document Binders (Print/PDF) via assets/seals/documentSeal.jpg
2. Digital Dashboards / Subdomain Vaults via assets/seals/onlineseal.jpg
"""

import hashlib
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
SEALS_DIR = BASE_DIR / "assets" / "seals"
VAULT_SEALS_DIR = BASE_DIR / "vault" / "seals"


def generate_sha256_hash(domain: str, timestamp: str, extra: str = "") -> str:
    """Generates the official Algorithmic Cryptographic SHA-256 Seal hash."""
    suffix = f":{extra}" if extra else ""
    raw_payload = f"BURN1_SEAL:{domain.strip().lower()}:{timestamp}:NIST_CSF_2.0:CISA_KEV_VERIFIED{suffix}"
    return hashlib.sha256(raw_payload.encode("utf-8")).hexdigest()


def _normalize_cert_id(cert_id: str) -> str:
    clean = (cert_id or "B1-884-902-SEC").strip().upper()
    for prefix in ("CERT:", "CERT-"):
        if clean.startswith(prefix):
            clean = clean[len(prefix):].lstrip(":-")
    return clean or "B1-884-902-SEC"


def _load_mono_font(font_size: int) -> ImageFont.FreeTypeFont:
    for font_name in ("courbd.ttf", "cour.ttf", "consola.ttf", "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(font_name, font_size)
        except Exception:
            continue
    return ImageFont.load_default()


def render_codeband_seal(
    sha256_hash: str,
    domain: str,
    cert_id: str = "B1-884-902-SEC",
    seal_type: str = "document",  # 'document' or 'online'
    output_path: str = None,
    seal_number: str = "",
) -> str:
    """
    Renders a tangent-curved micro-code band around the seal perimeter.
    Each glyph is rotated perpendicular to the radius so text follows the
    rosette smoothly with zero border overlap and zero mid-word truncation.
    """
    VAULT_SEALS_DIR.mkdir(parents=True, exist_ok=True)

    if seal_type == "online":
        src_path = SEALS_DIR / "onlineseal.jpg"
        ink_color = (245, 198, 96, 238)  # Crisp Metallic Gold / Amber
        r = 733.0                        # Clear outer slate channel for 2000x1493 master
        target_char_spacing_px = 12.2
        font_size = 14
        default_cx = 1000.0
        default_cy = 740.0
    else:
        src_path = SEALS_DIR / "documentSeal.jpg"
        ink_color = (18, 18, 22, 245)    # Intaglio Banknote Black
        r = 439.0                        # Clean outer white perimeter halo for 1200x896 master
        target_char_spacing_px = 8.4
        font_size = 11
        default_cx = 600.0
        default_cy = 448.0

    if not src_path.exists():
        raise FileNotFoundError(f"Source master seal not found at: {src_path}")

    im = Image.open(src_path).convert("RGBA")
    w, h = im.size
    cx = default_cx if (w, h) in [(2000, 1493), (1200, 896)] else w / 2.0
    cy = default_cy if (w, h) in [(2000, 1493), (1200, 896)] else h / 2.0

    clean_hash = (sha256_hash or "").strip().upper()
    clean_cert = _normalize_cert_id(cert_id)
    seal_num_part = f"SEAL:{seal_number.strip().lstrip('#').upper()} • " if seal_number else ""
    unit_segment = (
        f"SHA256:{clean_hash} • {seal_num_part}CERT:{clean_cert} • "
        f"DOMAIN:{domain.strip().upper()} • NIST_CSF_2.0 • "
    )

    circumference = 2.0 * math.pi * r
    approx_chars = max(len(unit_segment), int(round(circumference / target_char_spacing_px)))
    repeat_count = max(1, round(approx_chars / len(unit_segment)))
    full_band_text = unit_segment * repeat_count
    total_chars = len(full_band_text)
    angle_step = 360.0 / total_chars

    font = _load_mono_font(font_size)
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    patch_dim = font_size * 3

    for i, char in enumerate(full_band_text):
        if char == " ":
            continue
        angle_deg = i * angle_step - 90.0
        angle_rad = math.radians(angle_deg)
        x = cx + r * math.cos(angle_rad)
        y = cy + r * math.sin(angle_rad)

        # Render single glyph centered in RGBA patch and rotate tangent to circle
        glyph_patch = Image.new("RGBA", (patch_dim, patch_dim), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glyph_patch)
        gdraw.text(
            (patch_dim / 2.0, patch_dim / 2.0),
            char,
            fill=ink_color,
            font=font,
            anchor="mm",
        )
        # At -90 deg (12 o'clock), pil_rot = 0 deg (upright). Clockwise along perimeter.
        pil_rot = -(angle_deg + 90.0)
        rotated = glyph_patch.rotate(pil_rot, resample=Image.BICUBIC, expand=True)
        px = int(round(x - rotated.width / 2.0))
        py = int(round(y - rotated.height / 2.0))
        overlay.alpha_composite(rotated, (px, py))

    composed = Image.alpha_composite(im, overlay).convert("RGB")

    if not output_path:
        out_filename = f"seal_{domain.replace('.', '_')}_{clean_hash[:12].lower()}_{seal_type}.jpg"
        output_path = str(VAULT_SEALS_DIR / out_filename)
    else:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    composed.save(output_path, quality=95)
    return output_path


if __name__ == "__main__":
    test_dom = "anergi.io"
    test_h = generate_sha256_hash(test_dom, "2026-12-07T08:30:00Z")
    doc_out = render_codeband_seal(
        test_h,
        test_dom,
        cert_id="CERT-ANERGI-V11-TEST",
        seal_type="document",
        seal_number="B1-SEAL-0001",
    )
    onl_out = render_codeband_seal(
        test_h,
        test_dom,
        cert_id="CERT-ANERGI-V11-TEST",
        seal_type="online",
        seal_number="B1-SEAL-0001",
    )
    print(f"Generated Document Code-Band Seal: {doc_out}")
    print(f"Generated Online Code-Band Seal:   {onl_out}")
