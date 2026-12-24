import os
import random
import subprocess
import requests

GEMINI_KEY = os.environ["GEMINI_API_KEY"]
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]

# 1. Fetch live hot Roblox topics so your Shorts stay relevant
trend_topic = "secret Roblox features most players miss"
try:
    r_host = "www." + "reddit.com"
    reddit_url = f"https://{r_host}/r/roblox/hot.json?limit=8"
    r = requests.get(reddit_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
    titles = [
        p["data"]["title"] for p in r["data"]["children"]
        if not p["data"]["stickied"] and len(p["data"]["title"]) > 15
    ]
    if titles:
        trend_topic = random.choice(titles[:5])
except Exception as e:
    print("Trend fetch skipped:", e)

# Pick a random high-retention angle so every video feels fresh
angles = [
    "a fast-paced 'Did You Know' Roblox fact breakdown",
    "a crazy true story or mystery behind a Roblox update",
    "3 quick Roblox tips players wish they knew sooner",
    "explaining a viral Roblox trend or controversy in 40 seconds"
]
chosen_angle = random.choice(angles)

# 2. Ask free Gemini API for a hook-driven YouTube Shorts script + title/tags
g_host = "generativelanguage." + "googleapis.com"
gemini_url = f"https://{g_host}/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_KEY}"

prompt = f"""
Write a 40-second YouTube Shorts voiceover script (around 95-110 words) using {chosen_angle}, inspired by this trending Roblox topic: "{trend_topic}".

Rules:
- Start with an immediate 3-second curiosity hook (no "Hey guys" or "Welcome back").
- Keep sentences short, punchy, and easy to follow over gameplay.
- End with a natural loop or question that encourages comments.
- Format your reply into two clear sections separated by '---':
  Section 1: ONLY the exact spoken narration text (no stage directions, emojis, or labels).
  Section 2: 3 catchy YouTube Shorts title ideas + 5 relevant hashtags.
"""

resp = requests.post(
    gemini_url,
    json={"contents": [{"parts": [{"text": prompt}]}]},
    timeout=30
).json()

raw_output = resp["candidates"][0]["content"]["parts"][0]["text"].strip()
parts = raw_output.split("---")
narration = parts[0].strip()
metadata = parts[1].strip() if len(parts) > 1 else ""

with open("narration.txt", "w", encoding="utf-8") as f:
    f.write(narration)

# 3. Generate clean, natural voiceover MP3 using free edge-tts
subprocess.run([
    "edge-tts",
    "--voice", "en-US-ChristopherNeural",
    "--rate=+8%",
    "--file", "narration.txt",
    "--write-media", "voice.mp3"
], check=True)

# 4. Send the script, title ideas, and voice.mp3 directly to your Discord channel
message = (
    f"🎬 **Daily YouTube Shorts Draft Ready!**\n"
    f"**Trend Inspiration:** `{trend_topic[:80]}`\n\n"
    f"**📜 Script:**\n> {narration}\n\n"
    f"**🏷️ Titles & Hashtags:**\n{metadata}"
)

with open("voice.mp3", "rb") as audio_file:
    requests.post(
        WEBHOOK_URL,
        data={"content": message[:1950]},
        files={"file": ("voice.mp3", audio_file, "audio/mpeg")},
        timeout=30
    )
