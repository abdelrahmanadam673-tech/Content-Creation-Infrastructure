#!/usr/bin/env bash
# -*- coding: utf-8 -*-
#
# صور + صوت -> فيديو رأسي جاهز للنشر (1080x1920) بـ FFmpeg المجاني.
#
# الاستخدام:
#   bash Video_Automation/images_to_video.sh --images build/images --audio build/voiceover.wav --out build/final.mp4
#
# خيارات:
#   --images DIR     فولدر فيه الصور (png/jpg/jpeg/webp) بأسماء مرقّمة بالترتيب
#   --audio FILE     ملف الصوت (فويس أوفر أو موسيقى)
#   --out FILE       مسار الفيديو الناتج (افتراضي final.mp4)
#   --duration SEC   مدة كل صورة بالثواني (افتراضي 4)
#   --timings FILE   ملف timing.json من قالب الصوت: ياخد مدة كل مشهد من الصوت بدل مدة ثابتة
#   --srt FILE       ملف ترجمة يتحرق جوه الفيديو (اختياري)
#   --font NAME      اسم الخط العربي المتسطّب (افتراضي Cairo)
#   --font-size N    حجم خط الترجمة (افتراضي 18)
#   --fps N          عدد الفريمات (افتراضي 30)
#   --width / --height  مقاس الفيديو (افتراضي 1080x1920)
#
# المطلوب: FFmpeg متسطّب (اتأكد بأمر: ffmpeg -version)

set -euo pipefail

IMAGES=""
AUDIO=""
OUT="final.mp4"
DURATION="4"
TIMINGS=""
SRT=""
FONT="Cairo"
FONT_SIZE="18"
FPS="30"
W="1080"
H="1920"

usage() {
  sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --images)    IMAGES="${2:-}"; shift 2 ;;
    --audio)     AUDIO="${2:-}"; shift 2 ;;
    --out)       OUT="${2:-}"; shift 2 ;;
    --duration)  DURATION="${2:-}"; shift 2 ;;
    --timings)   TIMINGS="${2:-}"; shift 2 ;;
    --srt)       SRT="${2:-}"; shift 2 ;;
    --font)      FONT="${2:-}"; shift 2 ;;
    --font-size) FONT_SIZE="${2:-}"; shift 2 ;;
    --fps)       FPS="${2:-}"; shift 2 ;;
    --width)     W="${2:-}"; shift 2 ;;
    --height)    H="${2:-}"; shift 2 ;;
    -h|--help)   usage; exit 0 ;;
    *) echo "خيار مش معروف: $1"; echo; usage; exit 1 ;;
  esac
done

if [[ -z "$IMAGES" || -z "$AUDIO" ]]; then
  echo "ناقص حاجة: لازم --images و --audio"; echo; usage; exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg مش متسطّب. سطّبه الأول (اتأكد بأمر: ffmpeg -version)."; exit 1
fi
[[ -d "$IMAGES" ]] || { echo "مش لاقي فولدر الصور: $IMAGES"; exit 1; }
[[ -f "$AUDIO" ]]  || { echo "مش لاقي ملف الصوت: $AUDIO"; exit 1; }
[[ -z "$SRT" || -f "$SRT" ]] || { echo "مش لاقي ملف الترجمة: $SRT"; exit 1; }

# ترتيب الصور أبجديًا، فخلّي أسماءها مرقّمة: 01.png 02.png ...
mapfile -t FILES < <(find "$IMAGES" -maxdepth 1 -type f \
  \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) -print | LC_ALL=C sort)

if [[ ${#FILES[@]} -eq 0 ]]; then
  echo "مفيش صور في الفولدر ده: $IMAGES"; exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
LIST="$TMP/list.txt"
: > "$LIST"

# لو فيه timing.json من قالب الصوت، خد مدة كل مشهد منه
DUR_LIST=()
if [[ -n "$TIMINGS" && -f "$TIMINGS" ]] && command -v python3 >/dev/null 2>&1; then
  mapfile -t DUR_LIST < <(python3 - "$TIMINGS" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for scene in data.get("scenes", []):
    print(round(float(scene.get("duration", 0)) + 0.25, 3))
PY
)
  if [[ ${#DUR_LIST[@]} -ne ${#FILES[@]} ]]; then
    echo "! عدد المشاهد في $TIMINGS (${#DUR_LIST[@]}) مش قد عدد الصور (${#FILES[@]}). هرجع للمدة الثابتة $DURATION ثانية."
    DUR_LIST=()
  else
    echo "بستخدم مدة كل مشهد من $TIMINGS"
  fi
fi

for i in "${!FILES[@]}"; do
  d="$DURATION"
  if [[ ${#DUR_LIST[@]} -gt 0 ]]; then d="${DUR_LIST[$i]}"; fi
  printf "file '%s'\nduration %s\n" "${FILES[$i]}" "$d" >> "$LIST"
done
# آخر صورة لازم تتكرر عشان مدتها تتحسب صح
printf "file '%s'\n" "${FILES[${#FILES[@]}-1]}" >> "$LIST"

VF="scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:color=black,fps=${FPS},format=yuv420p"

if [[ -n "$SRT" ]]; then
  cp "$SRT" "$TMP/subs.srt"
  VF="${VF},subtitles=${TMP}/subs.srt:force_style='FontName=${FONT},FontSize=${FONT_SIZE},Outline=2,Shadow=0,MarginV=60'"
  echo "الترجمة هتتحرق بخط $FONT"
fi

echo "عدد الصور: ${#FILES[@]}"
echo "بنجهّز الفيديو ..."

ffmpeg -y -loglevel warning -stats \
  -f concat -safe 0 -i "$LIST" \
  -i "$AUDIO" \
  -vf "$VF" \
  -c:v libx264 -preset medium -crf 20 \
  -c:a aac -b:a 192k \
  -shortest -movflags +faststart \
  "$OUT"

echo
echo "تم: $OUT"
ffmpeg -hide_banner -i "$OUT" 2>&1 | grep -E "Duration|Stream" || true
