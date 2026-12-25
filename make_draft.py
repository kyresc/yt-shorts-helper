import os
import random
import subprocess
import xml.etree.ElementTree as ET
import requests

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"].strip()

# ==========================================
# 1. PULL REAL-TIME TRENDING TOPICS FIRST
# ==========================================
live_topics = []
banned_words = ["exploit", "executor", "hack", "cheat", "bypass", "script", "ban wave", "solara", "synapse"]

def is_safe_topic(text):
    lower = text.lower()
    return len(text) > 15 and not any(bad in lower for bad in banned_words)

# Source A: Live Hot Posts from r/roblox & r/RobloxHelp
for sub in ["roblox", "gaming"]:
    try:
        r_host = "www." + "reddit.com"
        url = f"https://{r_host}/r/{sub}/hot.json?limit=15"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=10).json()
        for post in r.get("data", {}).get("children", []):
            data = post.get("data", {})
            title = data.get("title", "").strip()
            if not data.get("stickied") and is_safe_topic(title):
                live_topics.append(f"[{sub.upper()} TRENDING] {title}")
    except Exception as e:
        print(f"Reddit {sub} fetch skipped:", e)

# Source B: Live Google Trends Daily RSS Feed
try:
    gt_host = "trends." + "google.com"
    gt_url = f"https://{gt_host}/trending/rss?geo=US"
    gt_xml = requests.get(gt_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).text
    root = ET.fromstring(gt_xml)
    for item in root.findall(".//item/title")[:10]:
        if item.text and is_safe_topic(item.text):
            live_topics.append(f"[GOOGLE TRENDING] {item.text.strip()}")
except Exception as e:
    print("Google Trends fetch skipped:", e)

# Emergency backup ONLY if all live internet feeds fail
emergency_backup = [
    "the creepiest unsolved mystery inside a classic Roblox game",
    "a wholesome Roblox story that made millions of players emotional",
    "a crazy true story about a rare Roblox item worth thousands",
    "3 mind-blowing Roblox secrets hidden in plain sight"
]

if live_topics:
    # Give Gemini a mix of up to 6 real-time trending topics so it picks the most viral one!
    sample_trends = random.sample(live_topics, min(6, len(live_topics)))
    trend_context = "Live trending topics right now:\n- " + "\n- ".join(sample_trends)
    source_label = "Live Real-Time Trends"
else:
    trend_context = "Topic idea: " + random.choice(emergency_backup)
    source_label = "Backup Pool (Live feeds unreachable)"

# ==========================================
# 2. LET GEMINI PICK THE BEST VIRAL SHORTS ANGLE
# ==========================================
prompt = f"""
You are a viral YouTube Shorts & animated story scriptwriter.
Look at these real-time trending topics and pick whichever one has the highest viral potential—or blend a trending topic with a gripping Roblox/gaming story, wild true event, mystery, or mind-blowing fact:

{trend_context}

Choose whatever storytelling style works best for an animated text-to-speech Short (dramatic story, eerie mystery, crazy true moment, or fast-paced breakdown).

STRICT SAFETY RULES:
- NEVER mention hacking, exploits, executors, cheats, or bypassing anti-cheat. Keep it 100% YouTube monetization-safe.
- Start with an explosive 3-second curiosity hook (no "Hey guys" or "Welcome back").
- Write 95 to 110 words of vivid, visual sentences (easy for an AI video generator to animate scene-by-scene).
- End with a seamless loop or engaging question that sparks comments.

Format your reply into two clear sections separated by '---':
Section 1: ONLY the exact spoken narration text (no stage directions, emojis, or labels).
Section 2: 3 viral YouTube Shorts title ideas + 5 high-traffic hashtags.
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
    f"🎬 **Daily YouTube Shorts Draft Ready!**\n"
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
