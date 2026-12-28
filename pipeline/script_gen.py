import json
import re
from typing import Dict, Any, Optional
import requests

import config


def _clean_json_response(text: str) -> Dict[str, Any]:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    return json.loads(text)


def _generate_with_openai(topic: str, style: str) -> Dict[str, Any]:
    prompt = (
        f"Create a high-retention 30-40 second YouTube Shorts script about: '{topic}' "
        f"(style: {style}). Return ONLY valid JSON with keys: "
        '"title" (max 60 chars), "thumbnail_text" (3-5 punchy uppercase words), '
        '"badge" (1-2 word category tag like "DID YOU KNOW"), '
        '"narration" (natural spoken script, 70-100 words, strong 3-second hook, no stage directions), '
        '"description" (2-sentence YouTube description with hashtags), '
        '"tags" (list of 5-8 relevant tags).'
    )
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {config.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
        },
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return _clean_json_response(content)


def _generate_with_gemini(topic: str, style: str) -> Dict[str, Any]:
    prompt = (
        f"Create a high-retention 30-40 second YouTube Shorts script about: '{topic}' "
        f"(style: {style}). Return ONLY valid JSON with keys: "
        '"title" (max 60 chars), "thumbnail_text" (3-5 punchy uppercase words), '
        '"badge" (1-2 word category tag like "DID YOU KNOW"), '
        '"narration" (natural spoken script, 70-100 words, strong 3-second hook, no stage directions), '
        '"description" (2-sentence YouTube description with hashtags), '
        '"tags" (list of 5-8 relevant tags).'
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={config.GEMINI_API_KEY}"
    )
    resp = requests.post(
        url,
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return _clean_json_response(content)


def _generate_local_template(topic: str, style: str) -> Dict[str, Any]:
    clean_topic = topic.strip()
    lower_topic = clean_topic.lower()

    if "kannada" in lower_topic:
        narration = (
            "ಒಂದು ನಿಮಿಷ ನಿಲ್ಲಿ! ಜೀವನದಲ್ಲಿ ಸೋಲು ಬಂದಾಗ ಬಿಟ್ಟುಬಿಡಬೇಡಿ. "
            "ಪ್ರತಿ ಯಶಸ್ವಿ ವ್ಯಕ್ತಿಯೂ ಒಮ್ಮೆ ಶೂನ್ಯದಿಂದಲೇ ಶುರು ಮಾಡಿದವನು. "
            "ದಾರಿ ಕಷ್ಟವಾಗಿದ್ದರೆ, ನೀವು ಸರಿಯಾದ ದಿಕ್ಕಿನಲ್ಲಿ ನಡೆಯುತ್ತಿದ್ದೀರಿ ಅಂತ ಅರ್ಥ. "
            "ಜನರ ಮಾತಿಗೆ ಕಿವಿ ಕೊಡಬೇಡಿ, ನಿಮ್ಮ ಗುರಿಯ ಕಡೆಗೆ ದಿನವೂ ಒಂದೊಂದೇ ಹೆಜ್ಜೆ ಇಡಿ. "
            "ಇಂದು ನೀವು ಪಡುವ ಕಷ್ಟವೇ, ನಾಳೆ ನಿಮ್ಮ ಗೆಲುವಿನ ಕಥೆಯಾಗುತ್ತದೆ! "
            "ಈ ಮಾತು ಇಷ್ಟವಾದರೆ ಲೈಕ್ ಮಾಡಿ, ಸಬ್‌ಸ್ಕ್ರೈಬ್ ಮಾಡಿ!"
        )
        return {
            "title": "ಸೋಲಿನಿಂದ ಗೆಲುವಿನ ಕಡೆಗೆ | Stickman Kannada Motivation #Shorts",
            "thumbnail_text": "NEVER GIVE UP",
            "badge": "KANNADA MOTIVATION",
            "narration": narration,
            "description": "Stickman Motivational Kannada Short! ಪ್ರತಿದಿನ ಪ್ರೇರಣೆಗಾಗಿ ಸಬ್‌ಸ್ಕ್ರೈಬ್ ಮಾಡಿ. #Shorts #KannadaMotivation #Stickman",
            "tags": ["kannada motivation", "stickman", "shorts", "kannada shorts", "inspirational"],
        }

    short_words = clean_topic.split()[:4]
    thumb_text = " ".join(short_words).upper()

    narration = (
        f"Stop scrolling! Here is something surprising about {clean_topic} that most people miss. "
        f"First, understanding the core idea behind {clean_topic} changes how you look at it every day. "
        f"Second, small consistent steps make a massive difference over time, especially when you focus on what actually works. "
        f"Finally, the biggest secret is starting simple and staying consistent. "
        f"Save this short for later, and subscribe for more quick breakdowns!"
    )

    return {
        "title": f"{clean_topic[:50]} #Shorts",
        "thumbnail_text": thumb_text if thumb_text else "MUST WATCH",
        "badge": style.upper()[:14] or "QUICK GUIDE",
        "narration": narration,
        "description": f"Quick breakdown on {clean_topic}. Subscribe for daily Shorts! #Shorts #YouTubeShorts",
        "tags": [clean_topic.lower(), "shorts", "youtubeshorts", style.lower(), "automation"],
    }


def generate_script(
    topic: str,
    style: str = "educational",
    custom_script: Optional[str] = None,
) -> Dict[str, Any]:
    if custom_script:
        short_words = topic.strip().split()[:4]
        return {
            "title": f"{topic[:50]} #Shorts",
            "thumbnail_text": " ".join(short_words).upper() or "WATCH THIS",
            "badge": style.upper()[:14],
            "narration": custom_script.strip(),
            "description": f"{topic} #Shorts #YouTubeShorts",
            "tags": [topic.lower(), "shorts", "youtubeshorts"],
        }

    if config.GEMINI_API_KEY:
        try:
            return _generate_with_gemini(topic, style)
        except Exception as exc:
            print(f"[script_gen] Gemini API fallback ({exc}), using local template.")

    if config.OPENAI_API_KEY:
        try:
            return _generate_with_openai(topic, style)
        except Exception as exc:
            print(f"[script_gen] OpenAI API fallback ({exc}), using local template.")

    return _generate_local_template(topic, style)
