"""Draw the 16:9 cover for the 403 troubleshooting article."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from amd_lab.fonts import load_font


def main() -> None:
    width, height = 1600, 900
    image = Image.new("RGB", (width, height), "#0A0E14")
    draw = ImageDraw.Draw(image)

    # Diagnostic grid.
    for x in range(0, width, 32):
        draw.line([(x, 0), (x, height)], fill="#131A24", width=1)
    for y in range(0, height, 32):
        draw.line([(0, y), (width, y)], fill="#131A24", width=1)

    # Amber caution band.
    draw.polygon([(0, 0), (96, 0), (96, height), (0, height)], fill="#F2A93B")
    for i in range(0, height, 44):
        draw.polygon([(0, i), (48, i), (24, i + 22), (0, i + 44)], fill="#0A0E14")

    # Response-body card.
    px0, py0, px1, py1 = 880, 120, 1520, 700
    draw.rounded_rectangle([px0, py0, px1, py1], radius=18, fill="#0E1520", outline="#2C3A4C", width=3)
    draw.rectangle([px0, py0, px1, py0 + 56], fill="#141E2B")
    draw.text((px0 + 24, py0 + 18), "POST /v1/chat/completions", font=load_font(22, bold=True), fill="#8FA3B8")

    lines = [
        ("HTTP 403", "#FF6B5A"),
        ('"code": "adp_enrollment_required"', "#F2A93B"),
        ('"trial_used":  10', "#7FD1A8"),
        ('"trial_limit": 10', "#7FD1A8"),
        ('"enrollment_url": "..."', "#5E7A99"),
    ]
    ly = py0 + 92
    for text, color in lines:
        draw.text((px0 + 26, ly), text, font=load_font(24, bold=True), fill=color)
        ly += 58

    # Retrying does not help: cross out the retry paths.
    for ty in (py0 + 128, py0 + 300):
        draw.line([(px0 + 20, ty + 30), (px1 - 20, ty + 30)], fill="#FF6B5A", width=2)

    # Title block.
    draw.text((140, 120), "AMD x ModelScope", font=load_font(34, bold=True), fill="#8FA3B8")
    draw.text((140, 190), "403 排查实录", font=load_font(96, bold=True), fill="#F4F1EA")
    draw.text((140, 310), "adp_enrollment_required", font=load_font(48, bold=True), fill="#F2A93B")
    draw.text((140, 396), "额度 / 资格 / 限流 三件事分开看", font=load_font(30), fill="#A9BACB")

    # Comparison strip.
    draw.rounded_rectangle([140, 640, 820, 800], radius=14, fill="#0E1520", outline="#2C3A4C", width=2)
    draw.text((168, 664), "429  admission_unavailable   可重试", font=load_font(24, bold=True), fill="#7FD1A8")
    draw.text((168, 716), "403  adp_enrollment_required 不可重试", font=load_font(24, bold=True), fill="#FF6B5A")

    # Corner ticks.
    for cx, cy, dx, dy in [(40, 40, 1, 1), (1560, 40, -1, 1), (40, 860, 1, -1), (1560, 860, -1, -1)]:
        draw.line([(cx, cy), (cx + dx * 34, cy)], fill="#F4F1EA", width=2)
        draw.line([(cx, cy), (cx, cy + dy * 34)], fill="#F4F1EA", width=2)

    path = Path("assets/cover-403.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    print(path)


    # Retrying does not help: a stamp instead of crossing out the payload text.
    draw.rounded_rectangle([px0 + 26, py0 + 250, px0 + 210, py0 + 296], radius=8,
                           outline="#FF6B5A", width=2, fill="#1A1214")
    draw.text((px0 + 44, py0 + 262), "RETRY -> 403", font=load_font(20, bold=True), fill="#FF6B5A")


if __name__ == "__main__":
    main()
