"""Draw the 16:9 Gallery cover without external assets."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from amd_lab.fonts import load_font


def main() -> None:
    width, height = 1600, 900
    image = Image.new("RGB", (width, height), "#090C11")
    draw = ImageDraw.Draw(image)

    # Blueprint grid.
    for x in range(0, width, 40):
        draw.line([(x, 0), (x, height)], fill="#121821", width=1)
    for y in range(0, height, 40):
        draw.line([(0, y), (width, y)], fill="#121821", width=1)

    # Red signal band.
    draw.polygon([(0, 0), (540, 0), (360, height), (0, height)], fill="#ED1C24")
    draw.polygon([(540, 0), (575, 0), (395, height), (360, height)], fill="#F2C94C")

    # Chip die.
    die = (900, 170, 1460, 730)
    draw.rounded_rectangle(die, radius=28, fill="#111820", outline="#33404F", width=4)
    inner = (940, 210, 1420, 690)
    draw.rounded_rectangle(inner, radius=16, fill="#0B1118", outline="#ED1C24", width=3)

    cell = 54
    gap = 6
    start_x, start_y = 970, 240
    for row in range(8):
        for col in range(8):
            x = start_x + col * (cell + gap)
            y = start_y + row * (cell + gap)
            shade = "#1B2632" if (row + col) % 3 else "#243442"
            draw.rounded_rectangle([x, y, x + cell, y + cell], radius=5, fill=shade)

    # HBM stacks.
    for index in range(4):
        y = 245 + index * 112
        draw.rounded_rectangle([895, y, 930, y + 88], radius=6, fill="#F2C94C")
        draw.rounded_rectangle([1430, y, 1465, y + 88], radius=6, fill="#F2C94C")

    # Pins.
    for offset in range(60, 520, 26):
        draw.line([(die[0] - 18, die[1] + offset), (die[0], die[1] + offset)], fill="#ED1C24", width=4)
        draw.line([(die[2], die[1] + offset), (die[2] + 18, die[1] + offset)], fill="#ED1C24", width=4)

    draw.text((76, 92), "AMD × MODELSCOPE / 2.0", font=load_font(28, bold=True), fill="#090C11")
    draw.text((76, 220), "双模型", font=load_font(126, bold=True), fill="#F4F1EA")
    draw.text((76, 350), "实测", font=load_font(126, bold=True), fill="#F4F1EA")
    draw.text((82, 520), "GLM-5.3-Flash", font=load_font(36, bold=True), fill="#090C11")
    draw.text((82, 568), "DeepSeek-V4-Flash-Vision", font=load_font(28, bold=True), fill="#090C11")

    draw.text((900, 770), "5 SCENARIOS", font=load_font(24, bold=True), fill="#F2C94C")
    draw.text((1110, 770), "10 CALLS", font=load_font(24, bold=True), fill="#F2C94C")
    draw.text((1290, 770), "1 HARNESS", font=load_font(24, bold=True), fill="#F2C94C")
    draw.text(
        (900, 815),
        "Streaming · TTFT · JSON · Vision · Long context",
        font=load_font(24),
        fill="#8D9AA8",
    )

    # Small corner marks.
    for x, y, dx, dy in [(40, 40, 1, 1), (1560, 40, -1, 1), (40, 860, 1, -1), (1560, 860, -1, -1)]:
        draw.line([(x, y), (x + dx * 36, y)], fill="#F4F1EA", width=2)
        draw.line([(x, y), (x, y + dy * 36)], fill="#F4F1EA", width=2)

    path = Path("assets/cover.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    print(path)


if __name__ == "__main__":
    main()
