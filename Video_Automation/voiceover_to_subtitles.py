#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
صوت -> ترجمة (SRT) باستخدام faster-whisper المجاني.

بياخد ملف صوت وبيطلّع ملف .srt متوقّت على الكلام، ولو عايز بيحرق الترجمة
جوه الفيديو بخط عربي.

الاستخدام:
    python3 Video_Automation/voiceover_to_subtitles.py \
        --audio build/voiceover.wav --language ar --out build/subtitles.srt

ولو عندك فيديو وعايز الترجمة محروقة جواه:
    python3 Video_Automation/voiceover_to_subtitles.py \
        --audio build/voiceover.wav --video build/draft.mp4 --burn --out build/subtitles.srt

المطلوب مرة واحدة:
    pip install faster-whisper
    ffmpeg  (بس لو هتحرق الترجمة جوه فيديو)

ملاحظة: أول مرة الموديل بيتنزّل لوحده (بياخد وقت). موديل small سريع،
و medium أدق في العربي بس أبطأ.
"""

import argparse
import os
import subprocess
import sys


def fmt_ts(seconds):
    """ثانية -> 00:00:01,234 (الصيغة اللي بيقراها كل برامج الترجمة)."""
    if seconds < 0:
        seconds = 0.0
    total_ms = int(round(seconds * 1000))
    hours, total_ms = divmod(total_ms, 3600000)
    minutes, total_ms = divmod(total_ms, 60000)
    secs, millis = divmod(total_ms, 1000)
    return "%02d:%02d:%02d,%03d" % (hours, minutes, secs, millis)


def write_srt(segments, path):
    """
    يكتب ملف SRT.
    segments: قائمة dicts فيها start و end و text.
    """
    with open(path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            text = " ".join(seg["text"].split())
            if not text:
                continue
            f.write("%d\n" % i)
            f.write("%s --> %s\n" % (fmt_ts(seg["start"]), fmt_ts(seg["end"])))
            f.write(text + "\n\n")
    return path


def burn_subtitles(video, srt, out_path, font, size):
    """يحرق الترجمة جوه الفيديو بخط عربي."""
    style = "FontName=%s,FontSize=%s,Outline=2,Shadow=0,MarginV=60,Alignment=2" % (font, size)
    # ffmpeg محتاج هروب لعلامات : و ' و \ في مسار ملف الترجمة
    esc = srt.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    vf = "subtitles=%s:force_style='%s'" % (esc, style)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", video, "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "copy", out_path,
    ]
    print("  $ ffmpeg -i %s -vf \"%s\" ..." % (video, vf))
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description="صوت -> ترجمة SRT بـ faster-whisper")
    parser.add_argument("--audio", required=True, help="ملف الصوت (wav أو mp3 أو m4a)")
    parser.add_argument("--out", default="build/subtitles.srt", help="مسار ملف الترجمة")
    parser.add_argument("--language", default="ar", help="لغة الكلام: ar أو en أو auto")
    parser.add_argument("--model", default="small", help="حجم الموديل: tiny/base/small/medium/large-v3")
    parser.add_argument("--device", default="auto", help="cpu أو cuda أو auto")
    parser.add_argument("--compute-type", default="int8", help="int8 للسرعة، float16 لكارت الشاشة")
    parser.add_argument("--video", default="", help="فيديو تحرق فيه الترجمة (اختياري)")
    parser.add_argument("--burn", action="store_true", help="احرق الترجمة جوه الفيديو")
    parser.add_argument("--burn-out", default="", help="مسار الفيديو الناتج بعد الحرق")
    parser.add_argument("--font", default="Cairo", help="اسم الخط العربي المتسطّب على الجهاز")
    parser.add_argument("--font-size", default="18", help="حجم خط الترجمة")
    args = parser.parse_args()

    if not os.path.isfile(args.audio):
        sys.exit("مش لاقي ملف الصوت: %s" % args.audio)

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("مكتبة faster-whisper مش متسطّبة. شغّل:  pip install faster-whisper")

    print("بنحمّل الموديل %s ..." % args.model)
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)

    language = None if args.language == "auto" else args.language
    print("بنحوّل الكلام لنص ...")
    raw_segments, info = model.transcribe(
        args.audio,
        language=language,
        vad_filter=True,
        beam_size=5,
    )

    segments = []
    for seg in raw_segments:
        segments.append({"start": seg.start, "end": seg.end, "text": seg.text})

    if not segments:
        sys.exit("مفيش كلام اتعرّف عليه في الملف. اتأكد إن الصوت مسموع.")

    write_srt(segments, args.out)
    total = segments[-1]["end"]
    print("تم: %s  (%d سطر، آخر توقيت %.1f ثانية)" % (args.out, len(segments), total))
    if getattr(info, "language", None):
        print("اللغة اللي اتعرّف عليها: %s" % info.language)

    if args.burn:
        if not args.video:
            sys.exit("عشان تحرق الترجمة لازم تحدد --video")
        burn_out = args.burn_out or os.path.join(
            os.path.dirname(args.video) or ".", "with_subtitles.mp4"
        )
        print("بنحرق الترجمة جوه الفيديو ...")
        burn_subtitles(args.video, args.out, burn_out, args.font, args.font_size)
        print("تم: %s" % burn_out)


if __name__ == "__main__":
    main()

# نهاية الملف: القوالب كلها في الفولدرات التانية، وده آخر سطر في السكريبت ده.
