"""
Run this once to pre-generate all voice files.
After this, the welcome app plays instantly with no internet needed.
"""

import asyncio
import os

import edge_tts

from greetings import build_voice_quotes

VOICE = "en-US-AriaNeural"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "voices")
os.makedirs(OUTPUT_DIR, exist_ok=True)

QUOTES = build_voice_quotes()


async def generate():
    total = len(QUOTES)
    for i, (name, text) in enumerate(QUOTES.items(), 1):
        path = os.path.join(OUTPUT_DIR, f"{name}.mp3")
        if os.path.exists(path):
            print(f"[{i}/{total}] Skipping {name} (already exists)")
            continue
        print(f"[{i}/{total}] Generating: {text}")
        communicate = edge_tts.Communicate(text, voice=VOICE, rate="-5%", volume="+10%")
        await communicate.save(path)
        print(f"           Saved -> {name}.mp3")


asyncio.run(generate())
print("\nAll voice files ready. The welcome app will now run instantly.")
