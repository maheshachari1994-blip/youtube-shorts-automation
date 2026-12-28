import argparse
import json
import re
from pathlib import Path

import config
from pipeline import (
    generate_script,
    generate_voiceover,
    create_video,
    create_thumbnail,
)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug[:50] or "short"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automated YouTube Shorts / Reels generator (Script + Voiceover + Video + Thumbnail)"
    )
    parser.add_argument("--topic", required=True, help="Topic for the YouTube Short")
    parser.add_argument("--style", default="educational", help="Script style (e.g. educational, story, facts)")
    parser.add_argument("--voice", default=None, help="Edge TTS voice name")
    parser.add_argument("--bg-video", type=Path, default=None, help="Optional background video path (mp4)")
    parser.add_argument("--script", default=None, help="Optional custom narration text (skips script generation)")
    parser.add_argument("--stickman", action="store_true", help="Render stickman motivational background")
    parser.add_argument(
        "--animation",
        choices=["cartoon", "stickman"],
        default="cartoon",
        help="Animation style (default: cartoon)",
    )
    args = parser.parse_args()

    lower_topic = args.topic.lower()
    is_kannada = "kannada" in lower_topic
    animation_mode = "stickman" if args.stickman else args.animation
    use_stickman = animation_mode == "stickman"
    voice = args.voice or ("kn-IN-GaganNeural" if is_kannada else config.DEFAULT_VOICE)
    font_name = "Noto Sans Kannada" if is_kannada else "DejaVu Sans"

    out_dir = config.OUTPUT_DIR / _slugify(args.topic)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Generating script for: {args.topic}")
    script_data = generate_script(
        topic=args.topic,
        style=args.style,
        custom_script=args.script,
    )
    script_json_path = out_dir / "script.json"
    script_json_path.write_text(json.dumps(script_data, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[2/4] Synthesizing voiceover ({voice})...")
    audio_path, srt_path = generate_voiceover(
        text=script_data["narration"],
        output_dir=out_dir,
        voice=voice,
    )

    print(f"[3/4] Rendering 1080x1920 vertical video ({animation_mode} style) with subtitles...")
    video_path = create_video(
        audio_path=audio_path,
        srt_path=srt_path,
        output_dir=out_dir,
        bg_video=args.bg_video,
        stickman=use_stickman,
        font_name=font_name,
        animation_mode=animation_mode,
    )

    print("[4/4] Creating thumbnail...")
    thumb_path = create_thumbnail(
        headline=script_data.get("thumbnail_text", args.topic),
        badge=script_data.get("badge", args.style),
        output_dir=out_dir,
        stickman=use_stickman,
        animation_mode=animation_mode,
    )

    print("\nDone! Generated files:")
    print(f"  Script:    {script_json_path}")
    print(f"  Voiceover: {audio_path}")
    print(f"  Subtitles: {srt_path}")
    print(f"  Video:     {video_path}")
    print(f"  Thumbnail: {thumb_path}")


if __name__ == "__main__":
    main()
