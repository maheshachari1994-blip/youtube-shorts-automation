import argparse
import json
import re
from dataclasses import asdict
from pathlib import Path

import config
from pipeline import (
    generate_script,
    generate_voiceover,
    generate_segmented_voiceover,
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
    parser.add_argument("--topic", default=None, help="Topic for the YouTube Short")
    parser.add_argument("--style", default="educational", help="Script style (e.g. educational, story, facts)")
    parser.add_argument("--voice", default=None, help="Edge TTS voice name")
    parser.add_argument("--bg-video", type=Path, default=None, help="Optional background video path (mp4)")
    parser.add_argument("--script", default=None, help="Optional custom narration text (skips script generation)")
    parser.add_argument("--script-file", type=Path, default=None, help="Optional structured JSON script file")
    parser.add_argument("--stickman", action="store_true", help="Render stickman motivational background")
    parser.add_argument(
        "--animation",
        choices=["cosmic", "cinematic", "cartoon", "stickman"],
        default=None,
        help="Animation style",
    )
    parser.add_argument(
        "--ratio",
        choices=["9:16", "16:9"],
        default=None,
        help="Video aspect ratio (9:16 vertical or 16:9 landscape)",
    )
    args = parser.parse_args()

    if not args.topic and not args.script_file:
        parser.error("Either --topic or --script-file is required.")

    beats_dicts = None
    ratio = args.ratio or "9:16"
    if args.script_file and args.script_file.exists():
        raw = json.loads(args.script_file.read_text(encoding="utf-8"))
        topic_label = args.topic or args.script_file.stem.replace("_", " ")
        out_dir = config.OUTPUT_DIR / _slugify(topic_label)
        out_dir.mkdir(parents=True, exist_ok=True)

        ratio = args.ratio or raw.get("ratio", "16:9")
        animation_mode = args.animation or raw.get("animation", "cosmic")
        use_stickman = animation_mode == "stickman"
        voice = args.voice or raw.get("voice", "kn-IN-GaganNeural")
        font_name = "Noto Sans Kannada" if ("kannada" in topic_label.lower() or "kn-" in voice.lower()) else "DejaVu Sans"

        print(f"[1/4] Loaded structured script: {args.script_file}")
        narration = " ".join(seg["text"] for seg in raw["segments"])
        script_data = {
            "title": raw.get("title", topic_label),
            "thumbnail_text": raw.get("thumbnail_text", topic_label.upper()),
            "badge": raw.get("badge", "COSMIC TRUTH"),
            "narration": narration,
            "description": raw.get("description", ""),
            "tags": raw.get("tags", []),
        }
        script_json_path = out_dir / "script.json"
        script_json_path.write_text(json.dumps(script_data, indent=2, ensure_ascii=False), encoding="utf-8")

        print(f"[2/4] Synthesizing segmented voiceover ({voice}) with dramatic pauses...")
        segments = [(s["tag"], s["text"], s.get("rate", "+0%"), float(s.get("pause", 0.5))) for s in raw["segments"]]
        audio_path, srt_path, beats = generate_segmented_voiceover(segments, out_dir, voice=voice)
        beats_dicts = [asdict(b) for b in beats]
    else:
        topic_label = args.topic
        lower_topic = topic_label.lower()
        is_kannada = "kannada" in lower_topic
        animation_mode = "stickman" if args.stickman else (args.animation or "cinematic")
        use_stickman = animation_mode == "stickman"
        voice = args.voice or ("kn-IN-GaganNeural" if is_kannada else config.DEFAULT_VOICE)
        font_name = "Noto Sans Kannada" if is_kannada else "DejaVu Sans"

        out_dir = config.OUTPUT_DIR / _slugify(topic_label)
        out_dir.mkdir(parents=True, exist_ok=True)

        print(f"[1/4] Generating script for: {topic_label}")
        script_data = generate_script(
            topic=topic_label,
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

    width, height = (1920, 1080) if ratio == "16:9" else (config.VIDEO_WIDTH, config.VIDEO_HEIGHT)
    print(f"[3/4] Rendering {width}x{height} ({ratio}, {animation_mode} style) video with subtitles...")
    video_path = create_video(
        audio_path=audio_path,
        srt_path=srt_path,
        output_dir=out_dir,
        bg_video=args.bg_video,
        stickman=use_stickman,
        font_name=font_name,
        animation_mode=animation_mode,
        beats=beats_dicts,
        width=width,
        height=height,
    )

    print("[4/4] Creating thumbnail...")
    thumb_path = create_thumbnail(
        headline=script_data.get("thumbnail_text", topic_label),
        badge=script_data.get("badge", args.style),
        output_dir=out_dir,
        width=width,
        height=height,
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
