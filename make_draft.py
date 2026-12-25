import os
import random
import subprocess
import requests

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"].strip()

# ==========================================
# 1. PULL LIVE ROBLOX-ONLY TRENDING TOPICS
# ==========================================
live_roblox_topics = []
banned_words = ["exploit", "executor", "hack", "cheat", "bypass", "script", "ban wave", "solara", "synapse"]

def is_safe_roblox_topic(text):
    lower = text.lower()
    return len(text) > 15 and not any(bad in lower for bad in banned_words)

# Pull hot posts from multiple active Roblox subreddits
roblox_subs = ["roblox", "RobloxHelp", "bloxfruits", "ROBLOXmemes", "robloxgamedev"]

for sub in roblox_subs:
    try:
        r_host = "www." + "reddit.com"
        url = f"https://{r_host}/r/{sub}/hot.json?limit=12"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=10).json()
        for post in r.get("data", {}).get("children", []):
            data = post.get("data", {})
            title = data.get("title", "").strip()
            if not data.get("stickied") and is_safe_roblox_topic(title):
                live_roblox_topics.append(f"[r/{sub}] {title}")
    except Exception as e:
        print(f"r/{sub} fetch skipped:", e)

# Emergency Roblox-only backup ONLY if Reddit is completely down
emergency_roblox_backup = [
    "the creepiest unsolved mystery inside a classic Roblox game",
    "a crazy true story about a rare Roblox limited item worth thousands",
    "a wholesome Roblox story that made millions of players emotional",
    "3 hidden Roblox features and secrets 99% of players never notice",
    "the weirdest forgotten Roblox event that gave away ultra-rare items"
]

if live_roblox_topics:
    sample_trends = random.sample(live_roblox_topics, min(8, len(live_roblox_topics)))
    trend_context = "Live trending Roblox community topics right now:\n- " + "\n- ".join(sample_trends)
    source_label = "Live Roblox Trends"
else:
    trend_context = "Roblox story idea: " + random.choice(emergency_roblox_backup)
    source_label = "Roblox Backup Pool"

# ==========================================
# 2. WRITE VIRAL ROBLOX ANIMATED STORY SCRIPT
# ==========================================
prompt = f"""
You are a viral Roblox YouTube Shorts & animated story scriptwriter.
Every single video MUST be 100% about Roblox.

Look at these live trending Roblox topics and pick the most interesting one—or turn it into a gripping Roblox story, eerie Roblox mystery, crazy true player moment, or mind-blowing Roblox fact:

{trend_context}

Choose whatever storytelling style works best for an animated Roblox text-to-speech Short (dramatic Roblox story, spooky Roblox urban legend, crazy true Roblox event, or fast-paced Roblox update/secret breakdown).

STRICT RULES:
- MUST be 100% focused on Roblox. Never talk about non-Roblox tech, finance, or other games.
- NEVER mention hacking, exploits, executors, cheats, or bypassing anti-cheat. Keep it 100% YouTube monetization-safe.
- Start with an explosive 3-second curiosity hook about Roblox (no "Hey guys" or "Welcome back").
- Write 95 to 110 words of vivid, visual Roblox sentences (easy for an AI video generator to animate with Roblox characters and scenes).
- End with a seamless loop or engaging question about Roblox that sparks comments.

Format your reply into two clear sections separated by '---':
Section 1: ONLY the exact spoken narration text (no stage directions, emojis, or labels).
Section 2: 3 viral Roblox YouTube Shorts title ideas + 5 high-traffic Roblox hashtags.
"""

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

# ==========================================
# 3. GENERATE VOICEOVER MP3
# ==========================================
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

# ==========================================
# 4. SEND TO DISCORD
# ==========================================
message = (
    f"🎬 **Daily Roblox Shorts Draft Ready!**\n"
    f"**Source:** `{source_label}`\n\n"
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
