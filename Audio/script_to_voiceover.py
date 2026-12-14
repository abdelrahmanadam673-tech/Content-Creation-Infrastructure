#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكريبت -> فويس أوفر (صوت) باستخدام Piper المجاني.

بياخد ملف سكريبت (زي Scripts/script_template.md) وبيطلّع:
  build/scenes/01.wav, 02.wav ...   صوت لكل مشهد
  build/voiceover.wav              الصوت كله ورا بعض
  build/timing.json                مدة كل مشهد ووقت بدايته
  build/voiceover.mp3              (اختياري، لو ffmpeg متسطّب و --mp3)

الاستخدام:
    python3 Audio/script_to_voiceover.py --script Scripts/script.md --out-dir build

المطلوب مرة واحدة:
    pip install piper-tts
    python3 -m piper_tts.download_voices ar_JO-kareem-medium

أمر تجربة سريع من غير ما يشغّل أي حاجة (بيطبع الأوامر بس):
    python3 Audio/script_to_voiceover.py --script Scripts/script.md --dry-run
"""

import argparse
import json
import os
import re
import subprocess
import sys
import wave

# علامات الماركداون والرموز اللي مش بتتقرا في الصوت
MARKDOWN = re.compile(r"[*_`#>|~]+")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2190-\u21FF]")
SPACES = re.compile(r"\s+")


def clean_text(line):
    """يشيل الماركداون والإيموجي والمسافات الزيادة من سطر واحد."""
    text = MARKDOWN.sub(" ", line)
    text = EMOJI.sub(" ", text)
    text = text.replace("\u200f", "").replace("\u200e", "")
    return SPACES.sub(" ", text).strip(" -–—\t")


def _is_separator(cells):
    return all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells if c.strip() != "")


def _table_rows(lines):
    """يرجّع صفوف الجداول اللي في الملف كقوائم خلايا."""
    rows = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 3:
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            rows.append(cells)
    return rows


def load_scenes(path):
    """
    يقرا السكريبت ويرجّع قائمة مشاهد: [{'index': 1, 'title': '...', 'text': '...'}]

    - لو الملف فيه جدول مشاهد (زي Scripts/script_template.md) بياخد العمود التاني
      (خانة «الكلام») وكل صف يبقى مشهد.
    - لو مفيش جدول، كل سطر فيه كلام يبقى مشهد لوحده.
    """
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    rows = _table_rows(lines)
    utterances = []
    if rows:
        for cells in rows:
            if _is_separator(cells):
                continue
            if len(cells) < 2:
                continue
            if "الكلام" in cells[1] or cells[1].startswith("---"):
                continue  # صف العناوين
            text = clean_text(cells[1])
            if text:
                utterances.append(text)

    if not utterances:
        for line in lines:
            if line.strip().startswith("|"):
                continue
            text = clean_text(line)
            if not text or set(text) <= set("-: "):
                continue
            utterances.append(text)

    scenes = []
    for i, text in enumerate(utterances, 1):
        scenes.append({"index": i, "title": "مشهد %d" % i, "text": text})
    return scenes


def synthesize(scene, voice, wav_path, voice_dir, dry_run):
    """يشغّل Piper على مشهد واحد ويكتب ملف wav."""
    cmd = [sys.executable, "-m", "piper_tts", "-m", voice, "-f", wav_path]
    if voice_dir:
        cmd += ["--data-dir", voice_dir]
    cmd += ["--", scene["text"]]
    print("  $", " ".join(cmd[:6]), "...")
    if dry_run:
        return
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("مش لاقي بايثون نفسه، غريبة. اتأكد إن Python متسطّب.")
    except subprocess.CalledProcessError as exc:
        msg = (exc.stderr or exc.stdout or "").strip()
        sys.exit(
            "Piper مشتغلش على المشهد %d.\n"
            "اتأكد إنك سطّبت المكتبة:  pip install piper-tts\n"
            "وإن الصوت موجود:  python3 -m piper_tts.download_voices %s\n"
            "رسالة الخطأ:\n%s" % (scene["index"], voice, msg)
        )


def wav_params(path):
    with wave.open(path, "rb") as w:
        return w.getnchannels(), w.getsampwidth(), w.getframerate()


def wav_duration(path):
    with wave.open(path, "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
    return frames / float(rate) if rate else 0.0


def concat_wavs(paths, out_path):
    """يلزق ملفات wav ورا بعض بملف واحد (من غير ffmpeg)."""
    if not paths:
        sys.exit("مفيش ملفات صوت أعملها دمج.")
    params = wav_params(paths[0])
    for path in paths[1:]:
        if wav_params(path) != params:
            sys.exit(
                "الملفات مش بنفس الإعدادات (%s مقابل %s)، مش هينفع الدمج المباشر."
                % (path, paths[0])
            )
    with wave.open(out_path, "wb") as out:
        out.setnchannels(params[0])
        out.setsampwidth(params[1])
        out.setframerate(params[2])
        for path in paths:
            with wave.open(path, "rb") as src:
                out.writeframes(src.readframes(src.getnframes()))


def to_mp3(wav_path, mp3_path):
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-b:a", "192k", mp3_path],
            check=True,
        )
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        print("! ffmpeg مش موجود، سبت الصوت wav زي ما هو.")
        return False


def main():
    parser = argparse.ArgumentParser(description="سكريبت -> فويس أوفر بـ Piper")
    parser.add_argument("--script", required=True, help="ملف السكريبت (.md أو .txt)")
    parser.add_argument("--voice", default="ar_JO-kareem-medium", help="اسم الصوت في Piper")
    parser.add_argument("--out-dir", default="build", help="فولدر المخرجات")
    parser.add_argument("--voice-dir", default="", help="فولدر فيه أصوات Piper (لو مش الافتراضي)")
    parser.add_argument("--mp3", action="store_true", help="حوّل الصوت النهائي لـ mp3")
    parser.add_argument("--dry-run", action="store_true", help="اطبع الأوامر من غير تنفيذ")
    args = parser.parse_args()

    if not os.path.isfile(args.script):
        sys.exit("مش لاقي ملف السكريبت: %s" % args.script)

    scenes = load_scenes(args.script)
    if not scenes:
        sys.exit("السكريبت فاضي، مفيش كلام أطلع منه صوت.")

    scenes_dir = os.path.join(args.out_dir, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)

    print("عدد المشاهد: %d" % len(scenes))
    print("الصوت: %s" % args.voice)

    wav_paths = []
    timing = []
    cursor = 0.0
    for scene in scenes:
        wav_path = os.path.join(scenes_dir, "%02d.wav" % scene["index"])
        print("[%d/%d] %s" % (scene["index"], len(scenes), scene["text"][:60]))
        synthesize(scene, args.voice, wav_path, args.voice_dir, args.dry_run)
        wav_paths.append(wav_path)
        if args.dry_run:
            continue
        duration = wav_duration(wav_path)
        timing.append(
            {
                "index": scene["index"],
                "title": scene["title"],
                "text": scene["text"],
                "file": wav_path,
                "start": round(cursor, 3),
                "duration": round(duration, 3),
            }
        )
        cursor += duration

    if args.dry_run:
        print("\n(dry-run) مفيش ملفات اتكتبت. شيل --dry-run عشان ينفّذ فعلاً.")
        return

    full_wav = os.path.join(args.out_dir, "voiceover.wav")
    concat_wavs(wav_paths, full_wav)

    timing_path = os.path.join(args.out_dir, "timing.json")
    with open(timing_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "voice": args.voice,
                "total_seconds": round(cursor, 3),
                "scenes": timing,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("\nتم:")
    print("  الصوت الكامل : %s (%.1f ثانية)" % (full_wav, cursor))
    print("  التوقيتات    : %s" % timing_path)
    print("  مشاهد        : %s" % scenes_dir)

    if args.mp3:
        mp3_path = os.path.join(args.out_dir, "voiceover.mp3")
        if to_mp3(full_wav, mp3_path):
            print("  نسخة mp3     : %s" % mp3_path)


if __name__ == "__main__":
    main()
