"""Draw the 16:9 cover for the reasoning token-budget article."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from amd_lab.fonts import load_font


def main() -> None:
    width, height = 1600, 900
    image = Image.new("RGB", (width, height), "#0B1017")
    draw = ImageDraw.Draw(image)

    # Faint measurement grid.
    for x in range(0, width, 40):
        draw.line([(x, 0), (x, height)], fill="#141C27", width=1)
    for y in range(0, height, 40):
        draw.line([(0, y), (width, y)], fill="#141C27", width=1)

    # Two stacked budget bars: reasoning vs content.
    bar_x, bar_w = 120, 900
    # Track.
    draw.rounded_rectangle([bar_x, 300, bar_x + bar_w, 372], radius=8, fill="#16202C", outline="#2E3D4E", width=2)
    # reasoning_content fills nearly the whole track (amber).
    draw.rounded_rectangle([bar_x, 300, bar_x + 860, 372], radius=8, fill="#E8A33D")
    # content is empty: only a sliver at the far right (teal).
    draw.rounded_rectangle([bar_x + 860, 300, bar_x + 900, 372], radius=8, fill="#4FD1A5")
    draw.text((bar_x, 258), "max_tokens  =  768", font=load_font(30, bold=True), fill="#F4F1EA")
    draw.text((bar_x, 392), "reasoning_content  768", font=load_font(26, bold=True), fill="#E8A33D")
    draw.text((bar_x + 470, 392), "content  0", font=load_font(26, bold=True), fill="#4FD1A5")

    # Title block.
    draw.text((120, 96), "GLM-5.3-Flash  x  DeepSeek-V4-Flash", font=load_font(32, bold=True), fill="#8FA3B8")
    draw.text((120, 152), "推理吃光预算", font=load_font(92, bold=True), fill="#F4F1EA")
    draw.text((120, 470), "finish_reason = length", font=load_font(40, bold=True), fill="#E8A33D")
    draw.text((120, 530), "content 长度 0    reasoning 长度 2822", font=load_font(28), fill="#A9BACB")

    # Bottom rule cards.
    draw.rounded_rectangle([120, 640, 700, 790], radius=14, fill="#101927", outline="#2E3D4E", width=2)
    draw.text((150, 664), "看 finish_reason", font=load_font(26, bold=True), fill="#4FD1A5")
    draw.text((150, 706), "length 就是预算问题", font=load_font(22), fill="#A9BACB")

    draw.rounded_rectangle([740, 640, 1320, 790], radius=14, fill="#101927", outline="#2E3D4E", width=2)
    draw.text((770, 664), "修 max_tokens", font=load_font(26, bold=True), fill="#4FD1A5")
    draw.text((770, 706), "不是改 prompt", font=load_font(22), fill="#A9BACB")

    # Corner ticks.
    for cx, cy, dx, dy in [(40, 40, 1, 1), (1560, 40, -1, 1), (40, 860, 1, -1), (1560, 860, -1, -1)]:
        draw.line([(cx, cy), (cx + dx * 34, cy)], fill="#F4F1EA", width=2)
        draw.line([(cx, cy), (cx, cy + dy * 34)], fill="#F4F1EA", width=2)

    path = Path("assets/cover-token-budget.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    print(path)


if __name__ == "__main__":
    main()
