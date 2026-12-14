# Video_Automation — المونتاج والترجمة والتصدير

المرحلة الأخيرة: تحوّل الصور والصوت لفيديو واحد، وتحط الترجمة، وتصدّر الملف النهائي.

## أدوات مجانية ومفتوحة المصدر

### 1. FFmpeg
- **بتعمل إيه:** العمود الفقري لأي شغل فيديو: قص، دمج، تحويل صيغ، ضغط، حرق ترجمة، استخراج صوت. كل القوالب بتاعتنا بتستخدمه.
- **لينك:** https://github.com/FFmpeg/FFmpeg
- **الرخصة:** LGPL-2.1+ (وبعض الأجزاء الاختيارية GPL-2.0+)
- **آخر تحديث:** 2026-12-14
- **مهم:** لازم يكون متسطّب على الجهاز. تتأكد بأمر `ffmpeg -version`.

### 2. MoviePy
- **بتعمل إيه:** مونتاج بكود بايثون: تقص كليب، تحط نص متحرك، تركّب مشاهد ورا بعض.
- **لينك:** https://github.com/Zulko/moviepy
- **الرخصة:** MIT
- **آخر تحديث:** 2026-08-26

### 3. Shotcut
- **بتعمل إيه:** برنامج مونتاج كامل بواجهة، مجاني بالكامل وبدون علامة مائية. كويس للمبتدئين.
- **لينك:** https://github.com/mltframework/shotcut
- **الرخصة:** GPL-3.0
- **آخر تحديث:** 2026-12-14

### 4. Kdenlive
- **بتعمل إيه:** برنامج مونتاج احترافي مفتوح المصدر، أقوى من Shotcut في المشاريع الكبيرة.
- **لينك:** https://github.com/KDE/kdenlive
- **الرخصة:** GPL-3.0
- **آخر تحديث:** 2026-12-14

### 5. Subtitle Edit
- **بتعمل إيه:** تحرير ملفات الترجمة وتظبيط التوقيتات يدويًا. (ويندوز)
- **لينك:** https://github.com/SubtitleEdit/subtitleedit
- **الرخصة:** MIT
- **آخر تحديث:** 2026-12-14

### 6. pyVideoTrans
- **بتعمل إيه:** ياخد فيديو يترجمه للعربي (أو العكس)، ويطلّع ترجمة مدموجة، وممكن يعمل دبلجة بالصوت.
- **لينك:** https://github.com/jianchang512/pyvideotrans
- **الرخصة:** GPL-3.0
- **آخر تحديث:** 2026-12-14

## القوالب الجاهزة

### voiceover_to_subtitles.py — صوت ← ترجمة
```
python3 Video_Automation/voiceover_to_subtitles.py --audio build/voiceover.wav --language ar --out build/subtitles.srt
```
بيطلّع ملف `.srt` متوقّت على الصوت. ولو زوّدت `--video build/draft.mp4 --burn` بيطلّع فيديو الترجمة محروقة جواه.

### images_to_video.sh — صور + صوت ← فيديو
```
bash Video_Automation/images_to_video.sh --images build/images --audio build/voiceover.wav --out build/final.mp4
```
بيطلّع فيديو رأسي 1080×1920، الصور بتمشي بمدة ثابتة، والصوت متزامن مع أول الصور، والترجمة اختيارية بـ `--srt build/subtitles.srt`.

## لو الترجمة طلعت مربعات فاضية (□□□)

معناها إن الخط اللي محدد مش موجود على الجهاز. اعرف الخطوط العربية المتسطّبة عندك:

```
fc-list :lang=ar family
```

وبعدين مرّر اسم الخط بالظبط:

```
bash Video_Automation/images_to_video.sh --images build/images --audio build/voiceover.wav \
  --srt build/subtitles.srt --font "Cairo" --out build/final.mp4
```

لو مش لاقي أي خط عربي، نزّل Cairo أو Amiri من Google Fonts (مجاني) وسطّبه.
