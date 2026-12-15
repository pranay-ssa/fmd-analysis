"""Side-by-side sheet of the two defective pictures the model called Clear."""
import os

from PIL import Image, ImageDraw, ImageFont

D = "reports/clear_tag_20261214/false_clear"
PANEL_W = 1150
GAP = 28
MARGIN = 28
TITLE_H = 128
CAP_H = 132
BG = (255, 255, 255)
INK = (38, 38, 38)
MUTED = (95, 95, 95)
NAVY = (31, 56, 100)

font_dir = "C:/Users/Abcom/AppData/Local/Programs/Python/Python312/Lib/site-packages/matplotlib/mpl-data/fonts/ttf"
if not os.path.isdir(font_dir):
    import matplotlib
    font_dir = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(os.path.join(font_dir, name), size)


items = [
    ("false_clear_lens_off_center.png",
     "Labelled Lens Off Center",
     "lens centre 102 px right and 121 px low of frame centre",
     "model: Clear 1.000   Lens Off Center 0.016"),
    ("false_clear_dirty_camera.png",
     "Labelled Dirty Camera",
     "dust and smudge visible on the lens and its top housing",
     "model: Clear 1.000   Dirty Camera 0.039"),
]

images = [Image.open(os.path.join(D, f)).convert("RGB") for f, *_ in items]
panel_h = int(PANEL_W * images[0].height / images[0].width)
canvas_w = MARGIN * 2 + PANEL_W * 2 + GAP
canvas_h = TITLE_H + panel_h + CAP_H + MARGIN
canvas = Image.new("RGB", (canvas_w, canvas_h), BG)
draw = ImageDraw.Draw(canvas)

draw.text((MARGIN, 26), "Two defective pictures the model called Clear", font=font(38, True), fill=NAVY)
draw.text((MARGIN, 80), "From the 1,356 defective test pictures; one each. Neither carries a defect tag at the model's cuts.",
          font=font(24), fill=MUTED)

x = MARGIN
for im, (_, title, detail, scores) in zip(images, items):
    im = im.resize((PANEL_W, panel_h), Image.LANCZOS)
    canvas.paste(im, (x, TITLE_H))
    draw.rectangle([x, TITLE_H, x + PANEL_W - 1, TITLE_H + panel_h - 1], outline=(210, 210, 210))
    ty = TITLE_H + panel_h + 18
    draw.text((x, ty), title, font=font(30, True), fill=INK)
    draw.text((x, ty + 42), detail, font=font(23), fill=MUTED)
    draw.text((x, ty + 76), scores, font=font(23), fill=NAVY)
    x += PANEL_W + GAP

out = os.path.join(D, "false_clear_sheet.png")
canvas.save(out, optimize=True)
print(out, canvas.size, round(os.path.getsize(out) / 1e6, 2), "MB")
