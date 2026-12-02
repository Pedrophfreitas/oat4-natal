import json
import math
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


summary = json.loads(Path("work/natal-entrega.json").read_text(encoding="utf-8"))
rows = summary["series"]
colors = {"success": "#14785A", "errors": "#24245C", "client": "#D5741D", "server": "#AD315F"}


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)


def plot(keys, names, output):
    image = Image.new("RGB", (1480, 655), "white")
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 115, 62, 1434, 480
    high = max(row[k] for row in rows for k in keys if row[k] is not None)
    scale = 10 ** math.floor(math.log10(max(1, high / 4)))
    step = next(scale * x for x in (1, 2, 2.5, 5, 10) if 4 * scale * x >= high)
    ceiling = step * 4
    dx = (right - left) / (len(rows) - 1) if len(rows) > 1 else 0
    label = font(27)
    for i, row in enumerate(rows):
        if all(row[k] is None for k in keys):
            x = left + i * dx
            draw.rectangle((max(left, x-dx/2), top, min(right, x+dx/2), bottom), fill="#EEEDF6")
    for i in range(5):
        y = bottom - i * (bottom-top)/4
        draw.line((left, y, right, y), fill="#DCDBE7", width=2)
        draw.text((left-15, y), f"{int(i*step):,}".replace(",", "."), fill="#55556B", font=label, anchor="rm")
    label_indices = sorted({round(i * (len(rows)-1)/4) for i in range(5)})
    for i in label_indices:
        dt = datetime.fromisoformat(rows[i]["time"])
        anchor = "lt" if i == 0 else "rt" if i == len(rows) - 1 else "mt"
        draw.text((left + i*dx, bottom+21), dt.strftime("%d/%m %H:%M"), fill="#55556B", font=label, anchor=anchor)
    draw.text((left, 16), "Requisições / hora", fill="#16163B", font=font(29, True))
    for key in keys:
        previous = None
        for i, row in enumerate(rows):
            value = row[key]
            if value is None:
                previous = None
                continue
            x, y = left + i*dx, bottom - value/ceiling*(bottom-top)
            if previous is not None:
                draw.line((*previous, x, y), fill=colors[key], width=5)
            draw.ellipse((x-4,y-4,x+4,y+4), fill=colors[key])
            previous = (x,y)
    for i, (key, name) in enumerate(zip(keys, names)):
        x = left + 225*i
        draw.line((x, 580, x+50, 580), fill=colors[key], width=6)
        draw.text((x+63, 580), name, fill="#16163B", font=font(29, True), anchor="lm")
    draw.rectangle((910, 563, 950, 599), fill="#EEEDF6")
    draw.text((962, 581), "Horas sem dados", fill="#363650", font=label, anchor="lm")
    image.save(output)


plot(["success"], ["HTTP 2xx"], "work/natal-sucesso.png")
plot(["errors","client","server"], ["Total","HTTP 4xx","HTTP 5xx"], "work/natal-erros.png")
