# -*- coding: utf-8 -*-
"""把二维码包成一张宣传海报：顶部说明用途，底部中间放二维码"""
import math
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(r"D:\毕业设计")
DATA = ROOT / "data"
OUT = DATA / "扫码海报.png"
MASCOT = DATA / "poster" / "mascot.png"
URL = (DATA / "访问地址.txt").read_text(encoding="utf-8-sig").strip().strip("\ufeff")

W, H = 1200, 1720
TEAL_DARK = (6, 51, 60)
TEAL = (15, 107, 122)
MINT = (143, 227, 218)
INK = (18, 58, 71)
GREY = (110, 140, 150)

F_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
F_REG = "C:/Windows/Fonts/msyh.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


def vgradient(size, stops):
    """竖向多段渐变，stops 为 (位置0-1, 颜色) 列表"""
    w, h = size
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                k = (t - p0) / max(p1 - p0, 1e-6)
                px[0, y] = tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3))
                break
    return img.resize((w, h), Image.LANCZOS)


def soft_circle(canvas, xy, r, color, alpha=255):
    """柔和光斑：留出足够边距再模糊，避免出现方形硬边"""
    pad = int(r * 1.5)
    size = (r + pad) * 2
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse((pad, pad, pad + r * 2, pad + r * 2), fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.8))
    canvas.alpha_composite(layer, (int(xy[0] - r - pad), int(xy[1] - r - pad)))


base = vgradient((W, H), [
    (0.00, (5, 42, 50)),
    (0.18, (10, 66, 76)),
    (0.40, (15, 107, 122)),
    (0.62, (32, 137, 146)),
    (0.80, (196, 235, 232)),
    (1.00, (238, 250, 249)),
]).convert("RGBA")
canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
canvas.alpha_composite(base)
draw = ImageDraw.Draw(canvas)

# 主体背后的柔光，让牙齿从背景里浮出来
soft_circle(canvas, (600, 830), 300, (198, 245, 240), 80)
draw = ImageDraw.Draw(canvas)

# 细线气泡
for (cx, cy, r) in [(940, 300, 22), (250, 520, 20), (1060, 980, 16), (150, 660, 13)]:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 70), width=2)

# 顶部标签
f_label = font(F_REG, 32)
label = "口 腔 健 康 科 普 · 在 线 问 答"
tw = draw.textlength(label, font=f_label)
draw.text(((W - tw) / 2, 112), label, font=f_label, fill=(255, 255, 255, 170))

# 主标题
f_title = font(F_BOLD, 104)
line1 = "牙齿不舒服？"
tw = draw.textlength(line1, font=f_title)
draw.text(((W - tw) / 2, 176), line1, font=f_title, fill=(255, 255, 255, 255))

line2_a, line2_b = "问", "一句就懂"
f_title2 = font(F_BOLD, 104)
wa = draw.textlength(line2_a, font=f_title2)
wb = draw.textlength(line2_b, font=f_title2)
x0 = (W - (wa + wb)) / 2
draw.text((x0, 302), line2_a, font=f_title2, fill=MINT + (255,))
draw.text((x0 + wa, 302), line2_b, font=f_title2, fill=(255, 255, 255, 255))

# 副标题
f_sub = font(F_REG, 34)
s = "拔牙 · 补牙 · 洗牙 · 牙疼 · 孩子磕掉牙"
tw = draw.textlength(s, font=f_sub)
draw.text(((W - tw) / 2, 452), s, font=f_sub, fill=(235, 250, 249, 215))

# 吉祥物
if MASCOT.exists():
    m = Image.open(MASCOT).convert("RGBA")
    mw = 640
    m = m.resize((mw, int(m.height * mw / m.width)), Image.LANCZOS)
    canvas.alpha_composite(m, (int((W - mw) / 2), 552))
    draw = ImageDraw.Draw(canvas)

# 二维码卡片
card_x0, card_x1 = 168, W - 168
card_y0, card_y1 = 1150, 1600
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(shadow).rounded_rectangle(
    (card_x0 + 6, card_y0 + 14, card_x1 + 6, card_y1 + 14), radius=44, fill=(6, 60, 70, 70))
shadow = shadow.filter(ImageFilter.GaussianBlur(18))
canvas.alpha_composite(shadow)
draw = ImageDraw.Draw(canvas)
draw.rounded_rectangle((card_x0, card_y0, card_x1, card_y1), radius=44,
                       fill=(255, 255, 255, 255), outline=(226, 242, 241, 255), width=3)

f_card = font(F_BOLD, 42)
head = "手机扫码，直接开口问"
tw = draw.textlength(head, font=f_card)
draw.text(((W - tw) / 2, card_y0 + 38), head, font=f_card, fill=INK)

# 二维码
qr = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_H)
qr.add_data(URL)
qr.make(fit=True)
qimg = qr.make_image(fill_color="#0F4D59", back_color="white").convert("RGB")
qsize = 300
qimg = qimg.resize((qsize, qsize), Image.LANCZOS)
qy = card_y0 + 108
canvas.alpha_composite(qimg.convert("RGBA"), (int((W - qsize) / 2), qy))
draw = ImageDraw.Draw(canvas)

f_tip = font(F_REG, 27)
tip = "微信扫一扫 / 相机扫码"
tw = draw.textlength(tip, font=f_tip)
draw.text(((W - tw) / 2, qy + qsize + 22), tip, font=f_tip, fill=GREY)

# 页脚
f_foot = font(F_REG, 25)
foot = "仅作科普，不替代就诊　|　资料来自卫健委与三甲口腔医院公开科普"
tw = draw.textlength(foot, font=f_foot)
draw.text(((W - tw) / 2, 1645), foot, font=f_foot, fill=(105, 138, 148, 235))

canvas.convert("RGB").save(OUT, quality=95)
print("saved", OUT, OUT.stat().st_size)
print("url", URL)