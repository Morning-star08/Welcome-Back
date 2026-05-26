"""Minimal premium welcome overlay with synced voice lines."""

from __future__ import annotations

import json
import math
import os
import threading
import time
import tkinter as tk
import ctypes
from datetime import datetime

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

from greetings import PERIOD_STYLES, get_greeting, get_period

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

try:
    import pygame
except Exception:
    pygame = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VOICES_DIR = os.path.join(BASE_DIR, "voices")
CACHE_PATH = os.path.join(BASE_DIR, "weather_cache.json")
SYMBOL_PATH = os.path.join(BASE_DIR, "krish_symbol.png")

W, H = 364, 228
DISPLAY_TIME = 9500
MARGIN = 20
DEFAULT_CORNER = os.getenv("WELCOME_CORNER", "top-right").strip().lower()

DAY_NAMES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
MONTH_NAMES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
WEATHER_CODES = {
    0: "Clear",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime Fog",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Dense Drizzle",
    61: "Rain",
    63: "Heavy Rain",
    65: "Intense Rain",
    71: "Snow",
    80: "Showers",
    95: "Thunderstorm",
}

try:
    RESAMPLE_LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    RESAMPLE_LANCZOS = Image.LANCZOS

_FONT_CACHE = {}
_SYMBOL_CACHE = {}


class Rect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def clamp(value, low=0, high=255):
    return max(low, min(high, int(value)))


def mix_color(c1, c2, factor):
    return tuple(clamp(c1[i] + (c2[i] - c1[i]) * factor) for i in range(3))


def alpha(color, opacity):
    return (*color, clamp(opacity))


def get_font(size, role="regular"):
    key = (size, role)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    candidates = {
        "regular": [
            "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ],
        "medium": [
            "C:/Windows/Fonts/segoeuisb.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
        "display": [
            "C:/Windows/Fonts/segoeuisb.ttf",
            "C:/Windows/Fonts/bahnschrift.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
        "mono": [
            "C:/Windows/Fonts/consola.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ],
    }
    for path in candidates.get(role, []) + candidates["regular"]:
        if os.path.exists(path):
            _FONT_CACHE[key] = ImageFont.truetype(path, size)
            return _FONT_CACHE[key]
    _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def get_work_area(root):
    if os.name == "nt":
        try:
            # Use the Windows work area so placement stays aligned with the usable desktop.
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            rect = Rect()
            if user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
                return rect.left, rect.top, rect.right, rect.bottom
        except Exception:
            pass

    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def resolve_corner_position(root, corner):
    left, top, right, bottom = get_work_area(root)
    safe_corner = corner if corner in {
        "top-left", "top-right", "bottom-left", "bottom-right"
    } else "top-right"

    x = left + MARGIN if "left" in safe_corner else right - W - MARGIN
    y = top + MARGIN if "top" in safe_corner else bottom - H - MARGIN
    return safe_corner, x, y


def get_entry_offset(corner):
    offset = 18
    dx = offset if "right" in corner else -offset
    dy = offset if "bottom" in corner else -offset
    return dx, dy


def fit_and_center(image, size):
    return ImageOps.contain(image, (size, size), method=RESAMPLE_LANCZOS)


def get_symbol(size):
    cached = _SYMBOL_CACHE.get(size)
    if cached is not None:
        return cached.copy()
    if not os.path.exists(SYMBOL_PATH):
        return None
    symbol = Image.open(SYMBOL_PATH).convert("RGBA")
    symbol = fit_and_center(symbol, size)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    offset = ((size - symbol.width) // 2, (size - symbol.height) // 2)
    canvas.alpha_composite(symbol, offset)
    _SYMBOL_CACHE[size] = canvas
    return canvas.copy()


def draw_ambient_background(style, phase):
    base_top = mix_color(style["top_bg"], (5, 7, 11), 0.55)
    base_bottom = mix_color(style["bottom_bg"], (9, 10, 16), 0.6)
    img = Image.new("RGB", (W, H), base_top)
    draw = ImageDraw.Draw(img)

    for y in range(H):
        blend = y / max(1, H - 1)
        draw.line([(0, y), (W, y)], fill=mix_color(base_top, base_bottom, blend))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse(
        [-55, -75, 165, 145],
        fill=alpha(style["accent"], 26),
    )
    glow_draw.ellipse(
        [W - 150, H - 130, W + 40, H + 30],
        fill=alpha(style["accent_soft"], 16),
    )

    dot_x = 50 + math.sin(phase * 0.75) * 10
    dot_y = 54 + math.cos(phase * 0.9) * 8
    glow_draw.ellipse([dot_x - 18, dot_y - 18, dot_x + 18, dot_y + 18], fill=alpha(style["accent_soft"], 24))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    return Image.alpha_composite(img.convert("RGBA"), glow)


def draw_card(base, style):
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle([18, 20, W - 14, H - 14], radius=28, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))

    img = Image.alpha_composite(base, shadow)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)

    card_fill = alpha(mix_color(style["panel"], (8, 10, 14), 0.42), 214)
    card_edge = alpha(mix_color(style["accent_soft"], (255, 255, 255), 0.2), 42)
    draw.rounded_rectangle([14, 14, W - 18, H - 18], radius=26, fill=card_fill, outline=card_edge, width=1)

    accent_fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    accent_draw = ImageDraw.Draw(accent_fill)
    accent_draw.rounded_rectangle([14, 14, W - 18, 86], radius=26, fill=alpha(style["accent"], 14))
    accent_fill = accent_fill.filter(ImageFilter.GaussianBlur(18))

    img = Image.alpha_composite(img, accent_fill)
    img = Image.alpha_composite(img, card)
    return img


def draw_symbol(img, style, phase):
    cx, cy = 66, 72
    pulse = 1 + 0.035 * math.sin(phase * 1.25)

    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    halo_draw = ImageDraw.Draw(halo)
    halo_draw.ellipse(
        [cx - 36 * pulse, cy - 36 * pulse, cx + 36 * pulse, cy + 36 * pulse],
        fill=alpha(style["accent"], 34),
    )
    halo = halo.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, halo)

    symbol = get_symbol(54)
    if symbol is not None:
        img.alpha_composite(symbol, (cx - symbol.width // 2, cy - symbol.height // 2))
    else:
        draw = ImageDraw.Draw(img)
        font = get_font(22, "display")
        draw.text((cx - 8, cy - 13), "K", font=font, fill=alpha(style["highlight"], 230))

    return img


def shrink_text(text, max_chars):
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return text[: max_chars - 3].rstrip() + "..."


def build_weather_note(weather_text, style):
    if not weather_text:
        return style["mood"]

    raw = weather_text.lower()
    temp = None
    digits = "".join(ch if ch.isdigit() else " " for ch in raw).split()
    if digits:
        try:
            temp = int(digits[0])
        except ValueError:
            temp = None

    if "thunder" in raw:
        return "Storm energy in the distance"
    if "snow" in raw:
        return "Cold air and quiet streets"
    if "rain" in raw or "drizzle" in raw or "showers" in raw:
        return "Soft rain and a slower rhythm"
    if "fog" in raw:
        return "Muted light and a hazy horizon"
    if "overcast" in raw:
        return "Cloud cover and a steady calm"
    if "partly cloudy" in raw:
        if temp is not None and temp >= 27:
            return "Warm skies with a little cloud"
        if temp is not None and temp <= 14:
            return "Cool light under broken clouds"
        return "Broken clouds and an easy glow"
    if "clear" in raw:
        if temp is not None and temp >= 29:
            return "Warm skies and bright air"
        if temp is not None and temp <= 12:
            return "Clear skies and crisp air"
        return "Clear skies and open light"

    if temp is not None and temp >= 29:
        return "Warm air and a bright horizon"
    if temp is not None and temp <= 12:
        return "Cool air and a quiet skyline"
    return style["mood"]


def build_context_line(now, weather_text):
    day_name = DAY_NAMES[now.weekday()].title()
    hour = now.hour

    if hour < 5:
        time_note = "Quiet hours"
    elif hour < 12:
        time_note = "Morning start"
    elif hour < 17:
        time_note = "Afternoon focus"
    elif hour < 21:
        time_note = "Evening reset"
    else:
        time_note = "Night mode"

    if weather_text:
        raw = weather_text.lower()
        if "rain" in raw or "drizzle" in raw or "showers" in raw:
            weather_note = "Rain outside"
        elif "thunder" in raw:
            weather_note = "Stormy weather"
        elif "fog" in raw:
            weather_note = "Fog across the city"
        elif "snow" in raw:
            weather_note = "Cold snowy air"
        elif "partly cloudy" in raw:
            weather_note = "Partly cloudy"
        elif "overcast" in raw:
            weather_note = "Overcast skies"
        elif "clear" in raw:
            weather_note = "Clear skies"
        else:
            weather_note = raw.title()
        return f"{day_name}  |  {time_note}  |  {weather_note}"

    return f"{day_name}  |  {time_note}  |  Ready when you are"


def render_base(state):
    style = state["style"]
    progress = max(0.0, min(state["progress"], 1.0))
    weather_text = state["weather"].upper() if state["weather"] else "WEATHER STANDBY"
    weather_text = shrink_text(weather_text, 26)
    weather_note = build_weather_note(state["weather"], style)

    img = draw_ambient_background(style, state["phase"])
    img = draw_card(img, style)
    img = draw_symbol(img, style, state["phase"])
    draw = ImageDraw.Draw(img)

    label_color = mix_color(style["accent_soft"], style["highlight"], 0.25)
    body_color = style["highlight"]
    muted_color = mix_color(style["accent_soft"], style["highlight"], 0.4)

    draw.text((108, 40), state["visible_headline"], font=get_font(24, "display"), fill=body_color)
    draw.text((108, 71), state["time_str"], font=get_font(17, "medium"), fill=label_color)
    draw.text((108, 94), state["date_str"], font=get_font(11, "mono"), fill=muted_color)
    draw.text((108, 111), shrink_text(weather_note, 34), font=get_font(10, "regular"), fill=label_color)
    draw.text((28, 132), shrink_text(state["context_line"], 48), font=get_font(10, "mono"), fill=muted_color)

    if state["subline"]:
        draw.text((28, 150), state["subline"], font=get_font(14, "regular"), fill=label_color)

    chip_top = 176 if state["subline"] else 160
    chip_bottom = chip_top + 32
    chip_right = W - 28
    chip_left = 28
    draw.rounded_rectangle(
        [chip_left, chip_top, chip_right, chip_bottom],
        radius=14,
        fill=alpha(mix_color(style["panel"], (6, 7, 10), 0.45), 205),
        outline=alpha(style["accent_soft"], 44),
        width=1,
    )
    draw.text((42, chip_top + 9), "POKHARA", font=get_font(11, "mono"), fill=muted_color)
    draw.text((112, chip_top + 9), weather_text, font=get_font(11, "mono"), fill=label_color)

    bar_left = 28
    bar_top = H - 20
    bar_right = W - 28
    draw.rounded_rectangle(
        [bar_left, bar_top, bar_right, bar_top + 4],
        radius=2,
        fill=alpha((255, 255, 255), 18),
    )
    if progress > 0:
        draw.rounded_rectangle(
            [bar_left, bar_top, bar_left + (bar_right - bar_left) * progress, bar_top + 4],
            radius=2,
            fill=alpha(style["accent"], 220),
        )

    hint_bbox = draw.textbbox((0, 0), "Esc to close", font=get_font(10, "mono"))
    hint_width = hint_bbox[2] - hint_bbox[0]
    draw.text((W - 28 - hint_width, chip_top - 16), "Esc to close",
              font=get_font(10, "mono"), fill=alpha(muted_color, 180))

    return img


def fetch_weather(callback):
    def _fetch():
        try:
            if os.path.exists(CACHE_PATH):
                with open(CACHE_PATH, encoding="utf-8") as handle:
                    cache = json.load(handle)
                if time.time() - cache.get("ts", 0) < 1800:
                    callback(cache.get("text", ""))
                    return

            import requests

            response = requests.get(
                "https://api.open-meteo.com/v1/forecast"
                "?latitude=28.2096&longitude=83.9856"
                "&current=temperature_2m,weather_code"
                "&timezone=Asia/Kathmandu",
                timeout=5,
            )
            response.raise_for_status()
            current = response.json()["current"]
            temp = round(current["temperature_2m"])
            code = current.get("weather_code", current.get("weathercode"))
            condition = WEATHER_CODES.get(code, "")
            text = f"{temp}C  {condition}" if condition else f"{temp}C"
            with open(CACHE_PATH, "w", encoding="utf-8") as handle:
                json.dump({"text": text, "ts": time.time()}, handle)
            callback(text)
        except Exception:
            callback("")

    threading.Thread(target=_fetch, daemon=True).start()


class WelcomeApp:
    def __init__(self):
        self.weather = ""
        self.char_count = 0
        self.closing = False
        self.alpha = 0.0
        self.phase = 0.0
        self.start_ts = time.time()
        self.audio_ready = False

        self.refresh_time_info()
        self.init_audio()

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.0)
        self.root.configure(bg="#08090d")
        self.corner, self.target_x, self.target_y = resolve_corner_position(self.root, DEFAULT_CORNER)
        self.entry_dx, self.entry_dy = get_entry_offset(self.corner)
        self.window_x = self.target_x + self.entry_dx
        self.window_y = self.target_y + self.entry_dy
        self.apply_geometry()

        self.canvas = tk.Canvas(self.root, width=W, height=H, bg="#08090d", highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda _event: self.close())
        self.root.bind("<Escape>", lambda _event: self.close())

        self.tk_img = ImageTk.PhotoImage(render_base(self.build_state()))
        self.img_id = self.canvas.create_image(0, 0, image=self.tk_img, anchor="nw")

        fetch_weather(self.on_weather)
        self.fade_in()
        self.typewriter()
        self.animate()
        self.schedule_clock_update()
        threading.Thread(target=self.speak, daemon=True).start()
        self.root.after(DISPLAY_TIME, self.close)
        self.root.mainloop()

    def init_audio(self):
        if pygame is None:
            return
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
            self.audio_ready = True
        except Exception as exc:
            print(f"Audio disabled: {exc}")
            self.audio_ready = False

    def refresh_time_info(self):
        now = datetime.now()
        self.time_str = now.strftime("%I:%M %p")
        self.date_str = f"{DAY_NAMES[now.weekday()]}  {now.day:02d} {MONTH_NAMES[now.month - 1]}  {now.year}"
        if not hasattr(self, "greeting"):
            period = get_period(now.hour)
            self.greeting = get_greeting(period)
            self.style = PERIOD_STYLES[period]
            self.headline = self.greeting["headline"].title()
            self.subline = self.greeting["subline"]
            self.quote_key = self.greeting["key"]
        self.context_line = build_context_line(now, self.weather)

    def build_state(self):
        elapsed = time.time() - self.start_ts
        progress = 1 - elapsed / (DISPLAY_TIME / 1000)
        return {
            "style": self.style,
            "phase": self.phase,
            "progress": progress,
            "time_str": self.time_str,
            "date_str": self.date_str,
            "subline": self.subline,
            "visible_headline": self.headline[:self.char_count],
            "context_line": self.context_line,
            "weather": self.weather,
        }

    def redraw(self):
        img = render_base(self.build_state())
        self.tk_img = ImageTk.PhotoImage(img)
        self.canvas.itemconfig(self.img_id, image=self.tk_img)

    def apply_geometry(self):
        self.root.geometry(f"{W}x{H}+{round(self.window_x)}+{round(self.window_y)}")

    def typewriter(self):
        if self.closing:
            return
        if self.char_count < len(self.headline):
            self.char_count += 1
            self.redraw()
            self.root.after(34, self.typewriter)
        else:
            self.redraw()

    def animate(self):
        if self.closing:
            return
        self.phase += 0.09
        self.redraw()
        self.root.after(110, self.animate)

    def schedule_clock_update(self):
        if self.closing:
            return
        self.refresh_time_info()
        self.redraw()
        self.root.after(1000, self.schedule_clock_update)

    def on_weather(self, text):
        self.weather = text
        if not self.closing:
            self.root.after(0, self.redraw)

    def fade_in(self):
        if self.closing:
            return
        if self.alpha < 1.0:
            self.alpha = min(1.0, self.alpha + 0.09)
            self.window_x += (self.target_x - self.window_x) * 0.3
            self.window_y += (self.target_y - self.window_y) * 0.3
            self.root.attributes("-alpha", self.alpha)
            self.apply_geometry()
            self.root.after(26, self.fade_in)
        else:
            self.window_x = self.target_x
            self.window_y = self.target_y
            self.apply_geometry()

    def speak(self):
        if not self.audio_ready:
            return
        time.sleep(0.75)
        try:
            path = os.path.join(VOICES_DIR, f"{self.quote_key}.mp3")
            if not os.path.exists(path):
                return
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
        except Exception as exc:
            print(f"Voice error: {exc}")

    def close(self):
        if self.closing:
            return
        self.closing = True

        def fade():
            alpha_value = self.root.attributes("-alpha")
            if alpha_value > 0:
                self.window_x += self.entry_dx * 0.08
                self.window_y += self.entry_dy * 0.08
                self.apply_geometry()
                self.root.attributes("-alpha", max(0, alpha_value - 0.14))
                self.root.after(18, fade)
                return
            if self.audio_ready:
                try:
                    pygame.mixer.music.stop()
                    pygame.mixer.quit()
                except Exception:
                    pass
            self.root.destroy()

        fade()


if __name__ == "__main__":
    WelcomeApp()
