# -*- coding: utf-8 -*-
"""图形验证码生成。"""
import random
import string
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = r"C:\Windows\Fonts\arial.ttf"


def _load_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def create_captcha(request):
    """生成 4 位验证码，存入 session，返回 PNG 字节。"""
    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    request.session["captcha"] = code

    image = Image.new("RGB", (120, 40), (238, 242, 248))
    draw = ImageDraw.Draw(image)
    font = _load_font(26)

    for index, char in enumerate(code):
        draw.text((12 + index * 26, 6), char, font=font, fill=(31, 95, 191))

    for _ in range(4):
        points = [
            (random.randint(0, 120), random.randint(0, 40)),
            (random.randint(0, 120), random.randint(0, 40)),
        ]
        draw.line(points, fill=(150, 170, 200), width=1)

    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()
