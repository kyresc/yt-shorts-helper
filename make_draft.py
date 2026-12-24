import os
import random
import subprocess
import requests

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"].strip()

# 1. Fetch live hot Roblox topics with a built-in viral backup list
backup_topics = [
    "why Roblox keeps banning rare limited items",
    "secret Roblox settings that boost FPS instantly",
    "the biggest Roblox account scams happening right now",
    "forgotten Roblox events that gave away rare items",
    "how Roblox anti-cheat actually detects executors",
    "hidden Roblox features 99% of players never notice",
    "the weirdest unsolved mysteries in classic Roblox games",
    "why older Roblox games feel completely different today"
]
trend_topic = random.choice(backup_topics)

try:
    r_host = "www." + "reddit.com"
    reddit_url = f"https://{r_host}/r/roblox/hot.json?limit=10"
    r = requests.get(reddit_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=10).json()
    titles = [
        p["data"]["title"] for p in r.get("data", {}).get("children", [])
        if not p["data"].get("stickied") and len(p["data"].get("title", "")) > 15
    ]
    if titles:
        trend_topic = random.choice(titles[:6])
except Exception as e:
    print("Using backup topic pool:", e)

angles = [
    "a fast-paced 'Did You Know' Roblox fact breakdown",
    "a gripping true story or mystery behind a Roblox update",
    "3 quick Roblox tips players wish they knew sooner",
    "explaining a viral Roblox trend or controversy in 40 seconds"
]
chosen_angle = random.choice(angles)

prompt = f"""
Write a 40-second YouTube Shorts voiceover script (95-110 words) using {chosen_angle}, inspired by this topic: "{trend_topic}".

Rules:
- Start with an immediate 3-second curiosity hook (no "Hey guys" or "Welcome back").
- Keep sentences short, punchy, and easy to follow over gameplay.
- End with a natural loop or question that encourages comments.
- Format your reply into two clear sections separated by '---':
  Section 1: ONLY the exact spoken narration text (no stage directions, emojis, or labels).
  Section 2: 3 catchy YouTube Shorts title ideas + 5 relevant hashtags.
"""

# 2. Auto-discover active Gemini Flash models on your key + fallback list
g_host = "generativelanguage." + "googleapis.com"
models_to_try = ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-2.5-flash"]

try:
    list_res = requests.get(f"https://{g_host}/v1beta/models?key={GEMINI_KEY}", timeout=15).json()
    live_flash = [
        m["name"].replace("models/", "")
        for m in list_res.get("models", [])
        if "flash" in m.get("name", "") and "generateContent" in m.get("supportedGenerationMethods", [])
    ]
    if live_flash:
        models_to_try = live_flash + models_to_try
except Exception as e:
    print("Model list fetch skipped:", e)

raw_output = None
last_error = ""

for model in dict.fromkeys(models_to_try):
    try:
        gemini_url = f"https://{g_host}/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
        resp = requests.post(
            gemini_url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30
        ).json()
        if "candidates" in resp:
            raw_output = resp["candidates"][0]["content"]["parts"][0]["text"].strip()
            print(f"Success with model: {model}")
            break
        last_error = str(resp)
    except Exception as e:
        last_error = str(e)

if not raw_output:
    raise RuntimeError(f"All Gemini models failed. Details: {last_error}")

parts = raw_output.split("---")
narration = parts[0].strip()
metadata = parts[1].strip() if len(parts) > 1 else ""

with open("narration.txt", "w", encoding="utf-8") as f:
    f.write(narration)

# 3. Generate voiceover MP3 with edge-tts (with backup voice fallback)
voice_ok = False
for voice in ["en-US-ChristopherNeural", "en-US-GuyNeural", "en-GB-RyanNeural"]:
    res = subprocess.run([
        "edge-tts", "--voice", voice, "--rate=+8%",
        "--file", "narration.txt", "--write-media", "voice.mp3"
    ])
    if res.returncode == 0 and os.path.exists("voice.mp3"):
        voice_ok = True
        break

if not voice_ok:
    raise RuntimeError("edge-tts failed to generate voice.mp3")

# 4. Send the script, titles, and voice.mp3 to Discord
message = (
    f"🎬 **Daily YouTube Shorts Draft Ready!**\n"
    f"**Topic:** `{trend_topic[:80]}`\n\n"
    f"**📜 Script:**\n> {narration}\n\n"
    f"**🏷️ Titles & Hashtags:**\n{metadata}"
)

with open("voice.mp3", "rb") as audio_file:
    post_res = requests.post(
        WEBHOOK_URL,
        data={"content": message[:1950]},
        files={"file": ("voice.mp3", audio_file, "audio/mpeg")},
        timeout=30
    )
    post_res.raise_for_status()
