# دليل التثبيت — Install guide

Wesam برنامج مونتاج يعمل على جهازك أنت. لا حساب، لا سحابة، ولا Docker. هذا الدليل يشرح كل خطوة من
الصفر، على ويندوز أولاً، ثم نفس الخطوات بالإنجليزية في النصف الثاني.

Wesam is a video editor that runs on your own machine. No account, no cloud, no Docker. The first
half is Arabic, the second half repeats the same steps in English.

---

## بالعربي

### الطريقة الأسهل — ويندوز: ملف واحد

لو مش عايز تثبّت حاجة بنفسك: فك ضغط المجلد في **سطح المكتب** أو **المستندات**، ودوس دبل كليك على
**`Wesam.bat`**. البرنامج بينزّل بايثون و FFmpeg بنفسه أول مرة (حوالي ١٣٠ ميجا، مرة واحدة بس)،
وبيثبّت المكونات، وفي الآخر بيفتح المتصفح على `http://127.0.0.1:8000`.

- أول تشغيل محتاج إنترنت. بعده البرنامج بيشتغل أوفلاين.
- لو ظهر تحذير SmartScreen: **More info** ثم **Run anyway**.
- لو مضاد الفيروسات عطّل التنزيل أو عزل `python.exe`: افتح Windows Security ← Protection history
  واسمح بالملفات ثم شغّل `Wesam.bat` تاني.
- محتاج ويندوز ١٠ إصدار ١٨٠٣ أو أحدث (فيه `curl` و `tar`).
- متحطّش المجلد في `Program Files` ومتنقلوش بعد أول تشغيل.

الخطوات اليدوية اللي تحت لسه شغالة زي ما هي لو حد بيحب يعمل كل حاجة بنفسه.

### ١. نزّل المشروع وفك الضغط

1. نزّل ملف `wesam.zip`.
2. اضغط عليه بزر الفأرة الأيمن واختر **Extract All** (استخراج الكل).
3. ضع المجلد في مكان ثابت، مثلاً `C:\Wesam`. لا تشغّله من داخل ملف الـ zip مباشرة.
4. تأكد أن المجلد يحتوي على `start.bat` و`run.py` و`requirements.txt`.

### ٢. ثبّت بايثون (مرة واحدة)

1. افتح صفحة التحميل: <https://www.python.org/downloads/windows/>
2. نزّل آخر إصدار **Python 3.10 أو أحدث** (اضغط على أول رابط «Windows installer (64-bit)»).
3. شغّل الملف، وفي أول شاشة **ضع علامة على `Add python.exe to PATH`** قبل أي شيء آخر.
4. اضغط **Install Now** وانتظر حتى ينتهي، ثم **Close**.
5. للتأكد: افتح **Command Prompt** (اكتب `cmd` في قائمة ابدأ) واكتب:

```
python --version
```

لازم يظهر رقم مثل `Python 3.12.4`. لو ظهر «python is not recognized»، أعد التثبيت مع التأشير على
خيار PATH.

### ٣. ثبّت FFmpeg (مرة واحدة)

FFmpeg هو المحرك الذي يقص ويصدّر الفيديو. أمامك طريقتان، اختر واحدة.

**الطريقة الأولى (الأسهل): winget**

افتح Command Prompt واكتب:

```
winget install Gyan.FFmpeg
```

أغلق نافذة Command Prompt وافتح واحدة جديدة بعد انتهاء التثبيت.

**الطريقة الثانية (يدويًا):**

1. افتح <https://www.gyan.dev/ffmpeg/builds/>
2. نزّل `ffmpeg-release-essentials.zip`.
3. فك الضغط وانقل المجلد إلى `C:\ffmpeg` بحيث يصبح المسار `C:\ffmpeg\bin\ffmpeg.exe`.
4. اضغط زر ويندوز واكتب `environment` واختر **Edit the system environment variables**.
5. اضغط **Environment Variables**، ثم تحت **User variables** اختر `Path` واضغط **Edit**.
6. اضغط **New** واكتب `C:\ffmpeg\bin` ثم **OK** على كل النوافذ.
7. افتح Command Prompt جديدًا واكتب:

```
ffmpeg -version
```

لازم يظهر سطر يبدأ بـ `ffmpeg version 7...`. لو ظهر «not recognized»، أعد فتح نافذة الأوامر أو
راجع الخطوة ٤.

### ٤. أول تشغيل

1. افتح مجلد Wesam واضغط دبل كليك على **`start.bat`**.
2. في أول مرة سيقوم البرنامج بإنشاء بيئة خاصة به (`venv`) وتنزيل المتطلبات. ستظهر رسائل مثل
   `Creating virtual environment...` ثم `Installing requirements...`. خذ وقتك، هذه الخطوة مرة واحدة.
3. بعدها يطبع:

```
Wesam
  storage : C:\Wesam\storage
  ffmpeg  : ffmpeg version ...
  open    : http://127.0.0.1:8000
```

4. سيفتح المتصفح تلقائيًا على `http://127.0.0.1:8000`. لو لم يفتح، افتح المتصفح واكتب العنوان بنفسك.
5. لإيقاف البرنامج: أغلق نافذة الأوامر السوداء أو اضغط `Ctrl + C` بداخلها.

**الطريقة اليدوية (لو حبيت تتحكم في كل خطوة):**

```
cd C:\Wesam
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

على macOS أو Linux:

```
cd wesam
./start.sh
```

### ٥. أول مشروع، خطوة بخطوة

1. من القائمة اضغط **مشروع جديد**.
2. اكتب اسم المشروع، اختر النوع (عام، إعلان، سوشيال، تعليمي، وثائقي)، المقاس (16:9 أفقي أو 9:16
   عمودي)، اللغة، ثم **إنشاء المشروع**.
3. في المحرر، اسحب فيديو إلى مربع **اسحب فيديو هنا** أو اضغط عليه واختر الملف.
   الصيغ المقبولة: MP4, MOV, AVI, WebM, MKV, M4V, MP3, WAV, M4A, AAC, OGG, FLAC، والصور.
4. بعد انتهاء الرفع اضغط **أضف** بجانب الملف، فيظهر كمقطع في **قائمة التعديل** وفي **الخط الزمني**.
5. عدّل المقطع: غيّر **البداية** و**النهاية** بالثواني، أو اضغط **تقسيم** لتقسيمه، أو غيّر السرعة
   والصوت من الحقول.
6. اضبط التصدير من لوحة **التصدير**: الصيغة (MP4/MOV/WebM)، الدقة (720p حتى 4K)، المقاس، الإطارات،
   والجودة.
7. اضغط **ابدأ التصدير**. ستظهر نسبة تقدم حقيقية، وتقدر توقف التصدير في أي لحظة بزر **إيقاف**.
8. بعد الانتهاء اضغط **تشغيل** لمعاينة الناتج أو **تنزيل** لحفظه. الملف أيضًا موجود في
   `storage\exports` باسم واضح.

الأصل لا يُلمس أبدًا: التصدير يكتب ملفًا جديدًا، وكل تعديل محفوظ كمراجعة تقدر ترجع عنها بـ **تراجع**.

### ٦. إضافة مفتاح AI (اختياري)

المونتاج والتصدير يعملان بدون أي مفتاح. المفتاح مطلوب فقط لمساعد الكتابة بالعربي أو الإنجليزي.

1. من القائمة اضغط **الإعدادات**.
2. في **إعدادات AI** اختر المزوّد:
   - **OpenAI-compatible** لأي خدمة تتكلم بنفس واجهة OpenAI (OpenAI، Groq، Together، OpenRouter،
     Ollama، LM Studio، أو سيرفرك الخاص).
   - **Gemini** أو **Anthropic** لو هتستخدمهم مباشرة.
3. املأ الحقول:
   - **Base URL**: مثلاً `https://api.openai.com/v1`، ولـ Ollama على جهازك `http://127.0.0.1:11434/v1`.
   - **API key**: المفتاح الخاص بك (لـ Ollama اكتب أي نص مثل `ollama`).
   - **Model**: اسم الموديل بحروفه، مثل `gpt-4o-mini` أو `gemini-2.0-flash` أو `llama3.1`.
4. اضغط **اختبار الاتصال**. لازم تظهر رسالة نجاح وعدد الموديلات المتاحة.
5. اضغط **حفظ**. المفتاح يُشفَّر على الخادم ولا يُعرض كاملًا ولا يُكتب في السجلات.
6. ارجع للمحرر، اكتب طلبك في **المساعد الذكي** (مثال: «شيل السكات من الفيديو») واضغط **اطلب خطة**.
   المساعد يعرض خطة قبل التنفيذ، وتوافق عليها بنفسك.

### ٧. حل المشاكل

| المشكلة | السبب | الحل |
| --- | --- | --- |
| `python is not recognized` | بايثون غير مثبت أو PATH غير مضبوط | أعد تثبيت بايثون مع تأشير **Add python.exe to PATH**، ثم افتح Command Prompt جديدًا |
| `FFmpeg was not found` أو `ffmpeg is not recognized` | FFmpeg غير مثبت أو ليس على PATH | ثبّته بـ `winget install Gyan.FFmpeg` أو أضف `C:\ffmpeg\bin` إلى PATH، ثم أعد تشغيل `start.bat` |
| `Address already in use` أو البورت 8000 مشغول | برنامج آخر يستخدم نفس البورت | افتح `.env` واكتب `WESAM_PORT=8010` ثم شغّل من جديد وافتح `http://127.0.0.1:8010` |
| الرفع مرفوض: حجم أو صيغة | الحد الافتراضي 4 جيجابايت و240 دقيقة | حوّل الملف إلى MP4، أو ارفع الحد من `.env`: `WESAM_MAX_UPLOAD_MB=8192` |
| التصدير يفشل | FFmpeg غير سليم، أو مساحة القرص قليلة، أو مقطع فارغ | اقرأ نص الخطأ الظاهر في اللوحة، جرّب مقطعًا قصيرًا، وتأكد من المساحة الحرة |
| «لا يوجد مزوّد AI» | لا يوجد مفتاح محفوظ | الإعدادات ← أضف مزودًا ← اختبار الاتصال ← حفظ. المونتاج يعمل بدونه |
| Ollama: `Connection refused` | Ollama غير مشغّل أو العنوان خطأ | شغّل Ollama، وتأكد أن Base URL هو `http://127.0.0.1:11434/v1` وأن الموديل منزّل (`ollama pull llama3.1`) |
| الترجمة الذكية بطيئة في أول مرة | ينزّل موديل Whisper مرة واحدة | اتركه يكمل، أو اختر موديلًا أصغر (`tiny` أو `base`) |

### ٨. أين تُحفظ بياناتك، وكيف تنسخها احتياطيًا

كل شيء داخل مجلد `storage` في مجلد البرنامج:

```
storage\
  uploads\        الملفات التي رفعتها
  previews\       المعاينات
  exports\        الفيديوهات المصدّرة
  temp\           ملفات مؤقتة (تقدر تحذفها)
  secrets\master.key   مفتاح تشفير مفاتيح AI
  wesam.sqlite3   قاعدة البيانات: المشاريع، التعديلات، الإعدادات
```

- **النسخ الاحتياطي**: أغلق البرنامج، ثم انسخ مجلد `storage` كاملًا إلى مكان آخر. هذا يكفي.
- **النقل لجهاز آخر**: انسخ مجلد البرنامج كاملًا ما عدا `.venv`، ثم شغّل `start.bat` من جديد.
- **مهم**: لو ضاع `storage\secrets\master.key`، مفاتيح AI المحفوظة لن تُقرأ، وستحتاج إدخالها مرة أخرى.
- **لا تشارك** مجلد `storage` مع أحد: فيه ملفاتك ومفاتيحك المشفّرة.
- ملف `.env` (اختياري) للضبط فقط، ولا يحتوي أي مفتاح سري إن تركته كما هو.

---

## In English

### Easiest way - Windows: one file

Unzip the folder to your Desktop or Documents and double-click **`Wesam.bat`**. It downloads its own
Python and FFmpeg on the first run (about 130 MB, once), installs the packages, and opens
`http://127.0.0.1:8000` in your browser. The first run needs internet; after that Wesam works offline.
If SmartScreen warns, choose **More info** then **Run anyway**. Keep the folder out of
`Program Files` and do not move it after the first run. The manual steps below still work exactly as
before.

## In English

### 1. Download and unzip

1. Download `wesam.zip`.
2. Right-click it and choose **Extract All**.
3. Put the folder somewhere permanent, for example `C:\Wesam`. Do not run it from inside the zip.
4. Check that the folder contains `start.bat`, `run.py` and `requirements.txt`.

### 2. Install Python (once)

1. Open <https://www.python.org/downloads/windows/>
2. Download the latest **Python 3.10 or newer** (the first "Windows installer (64-bit)" link).
3. Run the installer and, on the first screen, **tick `Add python.exe to PATH`** before anything else.
4. Click **Install Now**, wait, then **Close**.
5. Check it: open **Command Prompt** (`cmd` from the Start menu) and type:

```
python --version
```

You should see something like `Python 3.12.4`. If it says "not recognized", reinstall and tick PATH.

### 3. Install FFmpeg (once)

FFmpeg is the engine that cuts and exports video. Pick one route.

**Easiest: winget**

```
winget install Gyan.FFmpeg
```

Close and reopen Command Prompt afterwards.

**Manual:**

1. Open <https://www.gyan.dev/ffmpeg/builds/>
2. Download `ffmpeg-release-essentials.zip`.
3. Unzip it and move the folder to `C:\ffmpeg` so the file is `C:\ffmpeg\bin\ffmpeg.exe`.
4. Press the Windows key, type `environment`, choose **Edit the system environment variables**.
5. Click **Environment Variables**, select `Path` under **User variables**, click **Edit**.
6. Click **New**, type `C:\ffmpeg\bin`, then **OK** on every window.
7. Open a new Command Prompt and type:

```
ffmpeg -version
```

You should see a line starting with `ffmpeg version 7...`. If it says "not recognized", reopen the
terminal or repeat step 4.

### 4. First run

1. Open the Wesam folder and double-click **`start.bat`**.
2. The first run creates a private environment (`venv`) and installs the requirements. You will see
   `Creating virtual environment...` and `Installing requirements...`. This happens once.
3. Then it prints:

```
Wesam
  storage : C:\Wesam\storage
  ffmpeg  : ffmpeg version ...
  open    : http://127.0.0.1:8000
```

4. Your browser opens at `http://127.0.0.1:8000`. If it does not, type the address yourself.
5. To stop the app: close the black Command Prompt window or press `Ctrl + C` inside it.

**Manual route:**

```
cd C:\Wesam
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

On macOS or Linux:

```
cd wesam
./start.sh
```

### 5. Your first project, step by step

1. Click **New project** in the sidebar (Arabic UI: **مشروع جديد**).
2. Give it a name, choose a type (general, advertisement, social, educational, documentary), an
   aspect ratio (16:9 landscape or 9:16 vertical) and a language, then **Create project**.
3. In the editor, drag a video onto **Drag a video here** (or click it and pick a file).
   Accepted: MP4, MOV, AVI, WebM, MKV, M4V, MP3, WAV, M4A, AAC, OGG, FLAC, and images.
4. When the upload finishes, click **Add** next to the file. It appears in the edit list and on the
   timeline.
5. Edit the clip: change **start** and **end** in seconds, press **Split** to cut it in two, change
   speed and volume in the fields.
6. Set the export in the **Export** panel: format (MP4/MOV/WebM), resolution (720p to 4K), aspect,
   frame rate and quality.
7. Click **Start export**. The progress is real, and **Stop** cancels it immediately.
8. When it finishes, press **Play** to preview or **Download** to save. The file is also in
   `storage\exports`.

Your original file is never modified: every export writes a new file, and every edit is stored as a
revision you can undo.

### 6. Adding an AI key (optional)

Editing and export work with no key at all. The key is only for the assistant.

1. Open **Settings**.
2. Under **AI configuration**, pick a provider:
   - **OpenAI-compatible** for any service that speaks the OpenAI API (OpenAI, Groq, Together,
     OpenRouter, Ollama, LM Studio, your own server).
   - **Gemini** or **Anthropic** for those APIs directly.
3. Fill in:
   - **Base URL**: for example `https://api.openai.com/v1`; for Ollama on your machine
     `http://127.0.0.1:11434/v1`.
   - **API key**: your key (for Ollama any text works, for example `ollama`).
   - **Model**: the exact model name, such as `gpt-4o-mini`, `gemini-2.0-flash` or `llama3.1`.
4. Click **Test connection**. You should see a success message and a model count.
5. Click **Save**. The key is encrypted on the backend, never shown in full, never logged.
6. Back in the editor, describe the edit in the assistant (for example "remove the silences") and
   press **Plan it**. You review the plan and approve it before anything changes.

### 7. Troubleshooting

| Problem | Cause | Fix |
| --- | --- | --- |
| `python is not recognized` | Python missing or not on PATH | Reinstall Python with **Add python.exe to PATH** ticked, then open a new terminal |
| `FFmpeg was not found` / `ffmpeg is not recognized` | FFmpeg missing or not on PATH | `winget install Gyan.FFmpeg`, or add `C:\ffmpeg\bin` to PATH, then restart `start.bat` |
| `Address already in use` (port 8000 busy) | Another program uses the port | Set `WESAM_PORT=8010` in `.env`, restart, open `http://127.0.0.1:8010` |
| Upload rejected (size or format) | Default limit is 4 GB and 240 minutes | Convert to MP4, or raise it in `.env`: `WESAM_MAX_UPLOAD_MB=8192` |
| Export fails | FFmpeg problem, disk space, or an empty clip | Read the error shown in the panel, try a short clip, check free space |
| "No AI provider" | No key saved | Settings, add a provider, test, save. Editing works without it |
| Ollama: `Connection refused` | Ollama is not running or the URL is wrong | Start Ollama, use `http://127.0.0.1:11434/v1`, and pull the model (`ollama pull llama3.1`) |
| Captions are slow the first time | Whisper downloads a model once | Let it finish, or pick a smaller model (`tiny`, `base`) |

### 8. Where your data lives and how to back it up

Everything is inside the `storage` folder next to the app:

```
storage\
  uploads\        your uploaded files
  previews\       previews
  exports\        exported videos
  temp\           temporary files (safe to delete)
  secrets\master.key   the key that encrypts your AI keys
  wesam.sqlite3   the database: projects, edits, settings
```

- **Backup**: stop the app, then copy the whole `storage` folder somewhere else. That is enough.
- **Moving to another machine**: copy the whole app folder except `.venv`, then run `start.bat`.
- **Important**: if `storage\secrets\master.key` is lost, saved AI keys cannot be decrypted and must
  be entered again.
- **Do not share** the `storage` folder: it holds your media and your encrypted keys.
- The optional `.env` file only holds settings, and no secrets if you leave it as shipped.
