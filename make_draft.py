import os
import random
import subprocess
import xml.etree.ElementTree as ET
import requests

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"].strip()

# ==========================================
# 1. RESEARCH LIVE "IN THIS TOWN" STORY TRENDS
# ==========================================
live_story_ideas = []

# Pull real-time "In This Town Roblox Story" titles/ideas via Google News/YouTube RSS
try:
    g_news = "news." + "google.com"
    rss_url = f"https://{g_news}/rss/search?q=%22in+this+town%22+roblox+story&hl=en-US&gl=US&ceid=US:en"
    xml_text = requests.get(rss_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).text
    root = ET.fromstring(xml_text)
    for item in root.findall(".//item/title")[:10]:
        if item.text:
            clean = item.text.split(" - ")[0].strip()
            if len(clean) > 12:
                live_story_ideas.append(clean)
except Exception as e:
    print("Live story search skipped:", e)

# Proven viral "In This Town" real-life-style premises as backup/inspiration
viral_town_rules = [
    "short names are only allowed awake during the day, and long names only wake up at night",
    "nobody remembers what happened yesterday—everyone wakes up with blank memories every morning, except me",
    "every lie you tell turns into a visible mark on your face that never washes off",
    "everyone has a number above their head showing how many times they will say 'sorry' before their voice disappears forever",
    "failing even one school exam gets you locked away by the principal forever",
    "everyone only gets 100 words to speak each month, and rich kids buy extra words from poor kids",
    "a pinky promise is physically unbreakable—and I accidentally made two I couldn't both keep",
    "everyone wears a mask hiding their real emotion, and taking it off in public is illegal",
    "every person is born with a stopwatch counting down to the exact second they meet their soulmate",
    "everyone in town has to smile 24/7, because anyone caught frowning vanishes overnight"
]

if live_story_ideas:
    trend_reference = "Trending 'In This Town' Roblox story titles right now:\n- " + "\n- ".join(live_story_ideas[:5])
    inspiration_rule = random.choice(viral_town_rules)
    source_label = "Live 'In This Town' Trend Research"
else:
    trend_reference = "Classic viral 'In This Town' story format"
    inspiration_rule = random.choice(viral_town_rules)
    source_label = "Viral 'In This Town' Story Pool"

# ==========================================
# 2. WRITE FIRST-PERSON "IN THIS TOWN" TWIST
# ==========================================
prompt = f"""
You are a viral YouTube Shorts storyteller who writes "In This Town..." Roblox animated stories (like GreenBroRants, Xenost, and Blocktown Tales).

Research context:
{trend_reference}

Write a brand-new, gripping 45-second first-person story (105 to 120 words) built around a strange town rule inspired by: "{inspiration_rule}" (or invent an even better, completely original real-life town rule).

CRITICAL STYLE RULES (DO NOT BREAK THESE):
1. REAL-LIFE TONE ONLY: Never use video-game words like "players", "avatars", "Robux", "noobs", "obbies", "admins", or "Roblox" inside the story. Talk about normal people ("everyone", "kids at school", "my neighbor", "the mayor", "my mom", "my desk") using normal human names (like Liam, Maya, Leo, Noah, Chloe).
2. HOOK: The very first words MUST be "In this town," followed immediately by the strange rule that controls everyone's daily life.
3. PERSONAL STAKES ("Except me" or "My secret"): Show how the rule affects normal school/family life, and introduce the narrator's specific problem or secret.
4. JAW-DROPPING PLOT TWIST: End with a sharp, unexpected twist in the final 2 sentences that completely changes the meaning of the rule or reveals a hidden truth about someone close to the narrator.
5. VISUAL & PACED FOR TTS: Short, vivid, punchy sentences that an AI animation tool can easily turn into 3D school, house, and town scenes.

Format your reply into two clear sections separated by '---':
Section 1: ONLY the exact spoken narration text (no titles, no scene labels, no emojis).
Section 2: 3 viral YouTube Shorts titles (e.g., "In This Town, Nobody Remembers Yesterday... 😱 #roblox #plottwist") + 5 tags (#roblox #robloxstory #inthistown #plottwist #shorts).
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
# 3. GENERATE NATURAL STORYTELLING VOICEOVER
# ==========================================
voice_ok = False
for voice in ["en-US-AndrewNeural", "en-US-ChristopherNeural", "en-US-BrianNeural"]:
    res = subprocess.run([
        "edge-tts", "--voice", voice, "--rate=+6%",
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
    f"🎬 **Daily 'In This Town' Roblox Story Draft!**\n"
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
