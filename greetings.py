"""Shared greeting data for the welcome screen and pre-generated voice lines."""

from __future__ import annotations

import random

GREETING_LIBRARY = {
    "morning": [
        {
            "headline": "GOOD MORNING, SIR",
            "subline": "Welcome back.",
            "spoken": "Good morning, sir. Welcome back.",
        },
        {
            "headline": "GOOD MORNING, KRISH",
            "subline": "Good to have you.",
            "spoken": "Good morning, Krish. Good to have you.",
        },
        {
            "headline": "MORNING, SIR",
            "subline": "Hope you slept well.",
            "spoken": "Morning, sir. Hope you slept well.",
        },
        {
            "headline": "GOOD MORNING, KRISH",
            "subline": "Welcome back.",
            "spoken": "Good morning, Krish. Welcome back.",
        },
    ],
    "afternoon": [
        {
            "headline": "WELCOME BACK, SIR",
            "subline": "",
            "spoken": "Welcome back, sir.",
        },
        {
            "headline": "GOOD AFTERNOON, KRISH",
            "subline": "Welcome back.",
            "spoken": "Good afternoon, Krish. Welcome back.",
        },
        {
            "headline": "HEY, SIR",
            "subline": "Good to see you.",
            "spoken": "Hey sir. Good to see you.",
        },
        {
            "headline": "GOOD AFTERNOON, KRISH",
            "subline": "Good to have you.",
            "spoken": "Good afternoon, Krish. Good to have you.",
        },
    ],
    "evening": [
        {
            "headline": "GOOD EVENING, SIR",
            "subline": "Welcome back.",
            "spoken": "Good evening, sir. Welcome back.",
        },
        {
            "headline": "EVENING, KRISH",
            "subline": "Good to have you back.",
            "spoken": "Evening, Krish. Good to have you back.",
        },
        {
            "headline": "HEY, SIR",
            "subline": "Good evening.",
            "spoken": "Hey sir. Good evening.",
        },
        {
            "headline": "WELCOME BACK, KRISH",
            "subline": "Good evening.",
            "spoken": "Welcome back, Krish. Good evening.",
        },
    ],
    "night": [
        {
            "headline": "WELCOME BACK, SIR",
            "subline": "Late night.",
            "spoken": "Welcome back, sir. Late night.",
        },
        {
            "headline": "HEY, KRISH",
            "subline": "Still going strong.",
            "spoken": "Hey Krish. Still going strong.",
        },
        {
            "headline": "WELCOME BACK, SIR",
            "subline": "Good night.",
            "spoken": "Welcome back, sir. Good night.",
        },
        {
            "headline": "LATE NIGHT, KRISH",
            "subline": "Welcome back.",
            "spoken": "Late night, Krish. Welcome back.",
        },
    ],
}

PERIOD_STYLES = {
    "morning": {
        "label": "Morning Sequence",
        "mood": "Fresh light over Pokhara",
        "accent": (255, 197, 92),
        "accent_soft": (255, 229, 176),
        "highlight": (255, 245, 232),
        "top_bg": (17, 26, 44),
        "bottom_bg": (80, 109, 144),
        "panel": (15, 22, 36),
        "panel_edge": (255, 208, 122),
    },
    "afternoon": {
        "label": "Afternoon Sequence",
        "mood": "Warm focus and clear skies",
        "accent": (255, 151, 84),
        "accent_soft": (255, 217, 186),
        "highlight": (255, 242, 236),
        "top_bg": (40, 20, 20),
        "bottom_bg": (124, 67, 39),
        "panel": (32, 16, 16),
        "panel_edge": (255, 166, 110),
    },
    "evening": {
        "label": "Evening Sequence",
        "mood": "City lights and cool air",
        "accent": (92, 227, 214),
        "accent_soft": (178, 251, 244),
        "highlight": (236, 255, 252),
        "top_bg": (8, 22, 30),
        "bottom_bg": (27, 66, 76),
        "panel": (8, 19, 26),
        "panel_edge": (102, 232, 220),
    },
    "night": {
        "label": "Night Sequence",
        "mood": "Quiet focus after hours",
        "accent": (154, 164, 255),
        "accent_soft": (216, 220, 255),
        "highlight": (245, 246, 255),
        "top_bg": (10, 12, 30),
        "bottom_bg": (28, 36, 78),
        "panel": (12, 14, 34),
        "panel_edge": (161, 172, 255),
    },
}


def get_period(hour: int) -> str:
    if 0 <= hour < 5:
        return "night"
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    return "evening"


def get_greeting(period: str, rng: random.Random | None = None):
    chooser = rng or random
    options = GREETING_LIBRARY[period]
    idx = chooser.randrange(len(options))
    item = options[idx].copy()
    item["key"] = f"{period}_{idx}"
    item["period"] = period
    return item


def build_voice_quotes():
    quotes = {}
    for period, entries in GREETING_LIBRARY.items():
        for idx, entry in enumerate(entries):
            quotes[f"{period}_{idx}"] = entry["spoken"]
    return quotes
