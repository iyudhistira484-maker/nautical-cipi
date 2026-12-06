"""HD / 4K CIPI SMP logo pipeline (pure Pillow, deterministic).

Master upload (image-4.png, 1774x887 RGBA) already carries true transparency, but:
- faint JPEG halo pixels sit at alpha 1..22 around the artwork;
- the solid logo body sits at alpha ~245..252 instead of 255 (making it look slightly washed out);
- the canvas has huge transparent margins.

prepare_logo_master() normalizes alpha (<=22 -> 0, >=244 -> 255, smooth ramp in between),
zeroes RGB under fully transparent pixels, and crops tightly with a small safety pad.
render_logo_glyph() then resamples DIRECTLY from that high-res master in premultiplied
alpha space (RGBa) to the final texture size — never downscale-then-upscale like v3.6 did.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def prepare_logo_master(src_path: Path, dst_path: Path, pad: int = 6) -> Image.Image:
    im = Image.open(src_path).convert("RGBA")
    r, g, b, a = im.split()
    lut = [0 if v <= 22 else (255 if v >= 244 else round((v - 22) * 255 / (244 - 22))) for v in range(256)]
    a = a.point(lut)
    bbox = a.getbbox()
    if bbox is None:
        raise ValueError(f"Logo kosong / seluruh alpha transparan: {src_path}")
    x0, y0, x1, y1 = bbox
    crop_box = (
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(im.width, x1 + pad),
        min(im.height, y1 + pad),
    )
    r, g, b, a = r.crop(crop_box), g.crop(crop_box), b.crop(crop_box), a.crop(crop_box)
    # Zero RGB where alpha == 0 so premultiplied resampling & PNG compression stay clean.
    transparent = a.point(lambda v: 255 if v == 0 else 0)
    zero = Image.new("L", a.size, 0)
    master = Image.merge(
        "RGBA",
        (
            Image.composite(zero, r, transparent),
            Image.composite(zero, g, transparent),
            Image.composite(zero, b, transparent),
            a,
        ),
    )
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    master.save(dst_path, optimize=True)
    return master


def render_logo_glyph(
    master: Image.Image,
    width: int,
    height: int,
    upscale: int = 8,
    pad_logical: int = 1,
    upscale_source: bool = False,
) -> Image.Image:
    """Fit the logo master inside (width*upscale, height*upscale) with transparent breathing room.

    Resampling happens in premultiplied RGBa so anti-aliased edges never pick up dark/light halos.
    BICUBIC is ideal when downsampling ~1.5x from the 1158x582 master (crisp, minimal ringing);
    LANCZOS is used when enlarging (e.g. 4K export).
    """
    tw, th = width * upscale, height * upscale
    margin = pad_logical * upscale
    avail_w, avail_h = max(1, tw - 2 * margin), max(1, th - 2 * margin)
    ratio = min(avail_w / master.width, avail_h / master.height)
    nw = max(1, min(avail_w, round(master.width * ratio)))
    nh = max(1, min(avail_h, round(master.height * ratio)))
    heavy_downscale = nw * 2 < master.width
    resample = (
        Image.Resampling.LANCZOS
        if upscale_source or nw > master.width or heavy_downscale
        else Image.Resampling.BICUBIC
    )
    pm = master.convert("RGBa").resize((nw, nh), resample).convert("RGBA")
    # Clamp tiny premultiplied round-trip alpha dust (alpha 1) to 0 for clean empty margins.
    rr, gg, bb, aa = pm.split()
    aa = aa.point(lambda v: 0 if v <= 1 else v)
    dust = aa.point(lambda v: 255 if v == 0 else 0)
    zero = Image.new("L", pm.size, 0)
    pm = Image.merge(
        "RGBA",
        (Image.composite(zero, rr, dust), Image.composite(zero, gg, dust), Image.composite(zero, bb, dust), aa),
    )
    canvas = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    canvas.alpha_composite(pm, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def export_logo_4k(master: Image.Image, dst_path: Path, size: tuple[int, int] = (3840, 1920)) -> Path:
    """Export a 3840x1920 (4K UHD width, 2:1 logo aspect) transparent PNG for banners/thumbnails."""
    out = render_logo_glyph(master, size[0], size[1], upscale=1, pad_logical=24, upscale_source=True)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst_path, optimize=True)
    return dst_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path, help="Raw logo PNG (RGBA)")
    parser.add_argument("dst", type=Path, help="Output clean master PNG (default assets/cipi-logo.png)")
    args = parser.parse_args()
    master = prepare_logo_master(args.src, args.dst)
    print(f"OK master: {args.dst} ({master.width}x{master.height})")


if __name__ == "__main__":
    main()
