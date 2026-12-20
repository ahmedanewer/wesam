/* Wesam - shared frontend core: i18n, api, shell, toasts */

const DN = (() => {
  const I18N = {
    ar: {
      "app.name": "وسام",
      "app.sub": "استوديو فيديو",
      "nav.group.workspace": "مساحة العمل",
      "nav.group.ai": "الذكاء الاصطناعي",
      "nav.group.system": "النظام",
      "nav.dashboard": "لوحة التحكم",
      "nav.new": "مشروع جديد",
      "nav.projects": "مشاريعي",
      "nav.editor": "محرر الفيديو",
      "nav.reels": "ريلز تلقائي",
      "nav.captions": "الترجمة الذكية",
      "nav.audio": "استوديو الصوت",
      "nav.tools": "أدوات AI",
      "nav.export": "مركز التصدير",
      "nav.settings": "الإعدادات",
      "phase": "المرحلة",
      "phase.soon": "هذا القسم يأتي في المرحلة {n}. مش مبني لسه.",
      "phase1": "المرحلة 2",
      "phase1.title": "محرك المونتاج",
      "phase1.desc": "قص، تقسيم، دمج، تحويل، سرعة، صوت، وتصدير حقيقي",
      "lang.switch": "English",
      "status.ready": "FFmpeg جاهز",
      "status.missing": "FFmpeg غير موجود",
      "status.checking": "جاري الفحص",
      "common.loading": "جاري التحميل…",
      "common.save": "حفظ",
      "common.cancel": "إلغاء",
      "common.delete": "حذف",
      "common.close": "إغلاق",
      "common.rename": "إعادة تسمية",
      "common.duplicate": "نسخ",
      "common.open": "فتح",
      "common.retry": "إعادة المحاولة",
      "common.none": "لا يوجد",
      "common.unknown": "غير معروف",
      "common.yes": "نعم",
      "common.no": "لا",
      "common.saved": "تم الحفظ",
      "common.error": "خطأ",
      "common.confirm": "تأكيد",
      "common.search": "بحث",
      "common.refresh": "تحديث",
      "common.optional": "اختياري",
      "common.copy": "نسخ",
      "dashboard.title": "لوحة التحكم",
      "dashboard.sub": "نظرة سريعة على مشاريعك وحالة النظام",
      "dashboard.projects": "المشاريع",
      "dashboard.videos": "ملفات الفيديو",
      "dashboard.storage": "المساحة المستخدمة",
      "dashboard.providers": "مزودو AI المهيّأون",
      "dashboard.recent": "آخر المشاريع",
      "dashboard.activity": "آخر النشاط",
      "dashboard.ai": "حالة خدمات AI",
      "dashboard.noProjects": "مفيش مشاريع لسه. ابدأ بمشروع جديد.",
      "dashboard.noActivity": "مفيش نشاط لسه.",
      "dashboard.noProviders": "مفيش مفتاح AI محفوظ. المحرر شغال، لكن أوامر AI متوقفة.",
      "dashboard.disk": "مساحة القرص",
      "dashboard.free": "متاح",
      "dashboard.used": "مستخدم",
      "dashboard.processing": "قيد المعالجة",
      "dashboard.none": "لا شيء",
      "dashboard.openSettings": "افتح إعدادات AI",
      "projects.title": "مشاريعي",
      "projects.sub": "كل مشروع بيحتفظ بملفاته وتعليماته بشكل مستقل",
      "projects.new": "مشروع جديد",
      "projects.count": "{n} مشروع",
      "projects.empty": "مفيش مشاريع. اضغط مشروع جديد وارفع أول فيديو.",
      "projects.name": "اسم المشروع",
      "projects.namePlaceholder": "مثال: درس Excel — الحلقة 3",
      "projects.type": "نوع المشروع",
      "projects.aspect": "مقاس الفيديو",
      "projects.language": "لغة الفيديو",
      "projects.create": "إنشاء المشروع",
      "projects.deleteConfirm": "هيتحذف المشروع وكل ملفاته نهائياً. متأكد؟",
      "projects.duplicated": "تم نسخ المشروع",
      "projects.deleted": "تم حذف المشروع",
      "projects.assets": "ملفات: {n}",
      "projects.created": "تم إنشاء المشروع",
      "projects.searchPlaceholder": "ابحث بالاسم…",
      "type.general": "عام",
      "type.advertisement": "إعلان تجاري",
      "type.social": "سوشيال ميديا",
      "type.educational": "فيديو تعليمي",
      "type.documentary": "وثائقي",
      "editor.title": "محرر الفيديو",
      "editor.sub": "ارفع الملفات، قص وعدّل، وصدّر الفيديو النهائي على جهازك.",
      "editor.bin": "مكتبة الوسائط",
      "editor.upload": "اسحب فيديو هنا أو اضغط للاختيار",
      "editor.uploadHint": "MP4, MOV, AVI, WebM, MKV — حتى {n} ميجابايت",
      "editor.uploading": "جاري الرفع",
      "editor.processing": "جاري تحليل الملف على السيرفر…",
      "editor.uploaded": "تم رفع الملف",
      "editor.noAssets": "مفيش ملفات في المشروع. ارفع فيديو للبدء.",
      "editor.preview": "المعاينة",
      "editor.selectAsset": "اختر ملفاً من المكتبة لعرضه",
      "editor.details": "بيانات الملف",
      "editor.project": "بيانات المشروع",
      "editor.timeline": "الخط الزمني",
      "editor.timelineNote": "الخط الزمني التفاعلي (قص، تقسيم، ترتيب، ترجمة، صوت) هو المرحلة 6. اللي تحت بيوضح الملفات الحقيقية بأطوالها الفعلية.",
      "editor.track.video": "فيديو",
      "editor.track.text": "نص",
      "editor.track.audio": "صوت",
      "editor.emptyTrack": "فاضي",
      "editor.deleteAsset": "حذف الملف",
      "editor.deleteAssetConfirm": "هيتحذف الملف من المشروع ومن القرص. متأكد؟",
      "editor.assetDeleted": "تم حذف الملف",
      "editor.noProject": "مفيش مشروع محدد",
      "editor.pickProject": "افتح مشروعاً من صفحة مشاريعي، أو أنشئ مشروعاً جديداً.",
      "editor.phase2": "قص، دمج، تحويل، معالجة صوت — المرحلة 2",
      "editor.saved": "تم حفظ بيانات المشروع",
      "editor.playbackError": "المتصفح ده مش قادر يشغّل الملف ده مباشرة. الملف محفوظ سليم على القرص.",
      "editor.addClip": "أضف المقطع للتعديل",
      "editor.addSelected": "أضف المحدد",
      "editor.editList": "قائمة التعديل",
      "editor.editEmpty": "قائمة التعديل فاضية",
      "editor.editEmptyHint": "اختار فيديو من المكتبة واضغط + أو «أضف المحدد»، وبعدها تقدر تقص وتسرّع وتظبط الصوت وتصدّر.",
      "editor.clipAdded": "تمت إضافة المقطع",
      "editor.in": "من",
      "editor.out": "إلى",
      "editor.speed": "السرعة",
      "editor.volume": "الصوت",
      "editor.splitAt": "قسّم عند نقطة التشغيل",
      "editor.splitDone": "تم التقسيم عند",
      "editor.moveUp": "لأعلى",
      "editor.moveDown": "لأسفل",
      "editor.missingFile": "الملف مفقود",
      "editor.export": "التصدير",
      "editor.format": "الصيغة",
      "editor.resolution": "الدقة",
      "editor.aspect": "المقاس",
      "editor.fps": "الإطارات/ث",
      "editor.quality": "الجودة",
      "editor.quality.standard": "عادية",
      "editor.quality.high": "عالية",
      "editor.quality.maximum": "أقصى",
      "editor.sourceSize": "حسب المصدر",
      "editor.outputSize": "حجم الإخراج",
      "editor.estimatedSize": "الحجم المتوقع",
      "editor.startExport": "ابدأ التصدير",
      "editor.needClips": "أضف مقطعاً واحداً على الأقل لقائمة التعديل قبل التصدير.",
      "editor.exporting": "جاري التصدير",
      "editor.cancelExport": "إيقاف التصدير",
      "editor.cancelled": "اتوقف التصدير.",
      "editor.download": "تحميل الفيديو",
      "editor.playExport": "شغّل الناتج",
      "editor.exportDone": "خلص التصدير",
      "editor.exportFailed": "التصدير فشل",
      "editor.undo": "تراجع",
      "editor.redo": "إعادة",
      "editor.undone": "تم التراجع",
      "editor.redone": "تمت الإعادة",
      "editor.planResult": "النتيجة",
      "export.title": "مركز التصدير",
      "export.sub": "جهّز الإعدادات، ابدأ التصدير، وتابع الطابور والسجل.",
      "export.phase": "المرحلة 7",
      "export.start": "ابدأ تصدير جديد",
      "export.project": "المشروع",
      "export.settings": "الإعدادات",
      "export.go": "ابدأ التصدير",
      "export.hint": "التصدير بيشتغل في الخلفية بنسبة تقدم حقيقية، وتقدر توقفه في أي لحظة. الأصل مش بيتغير أبدًا.",
      "export.noMedia": "المشروع ده مفيهوش ملفات. ارفع فيديو الأول.",
      "export.noProjects": "مفيش مشاريع لسه.",
      "export.queue": "طابور التصدير",
      "export.running": "{n} شغال",
      "export.queueEmpty": "مفيش تصدير شغال دلوقتي.",
      "export.history": "سجل التصدير",
      "export.historyEmpty": "مفيش تصدير سابق.",
      "export.stop": "إيقاف",
      "export.done": "تم",
      "export.failed": "فشل",
      "export.cancelled": "ملغي",
      "export.download": "تنزيل",
      "export.started": "بدأ التصدير",
      "export.failedStart": "التصدير ما بدأش",
      "export.source": "المصدر",
      "export.preset.youtube": "يوتيوب 1080p",
      "export.preset.reels": "ريلز / تيك توك",
      "export.preset.square": "إنستجرام مربع",
      "export.preset.web": "ويب 720p",
      "export.preset.archive": "أرشيف MOV",
      "timeline.zoom": "تكبير الخط الزمني",
      "timeline.zoomIn": "تكبير",
      "timeline.zoomOut": "تصغير",
      "timeline.fit": "ملء العرض",
      "timeline.hint": "اسحب طرف المقطع لتقصّه، واسحب المقطع نفسه لترتيبه، واضغط على المسطرة للتنقل. التقصير والترتيب بيتحفظوا فورًا وتقدر تتراجع.",
      "timeline.trimmed": "تم قص المقطع",
      "timeline.reordered": "تم ترتيب المقاطع",
      "timeline.noCaptions": "مفيش ترجمة بعد. ابدأ التفريغ من لوحة الترجمة.",
      "audio.title": "استوديو الصوت",
      "audio.phase": "المرحلة 5",
      "audio.hint": "نظّف صوت المقاطع (تقليل ضوضاء وتوحيد مستوى)، وضيف موسيقى خلفية بتخفت لوحدها وقت الكلام.",
      "audio.cleanup": "تنظيف الصوت",
      "audio.cleanupOn": "التنظيف شغال",
      "audio.denoise": "تقليل الضوضاء (همس المروحة، الهش)",
      "audio.strength": "قوة التنظيف",
      "audio.normalize": "توحيد مستوى الصوت",
      "audio.normalizeHint": "يضبط المستوى على معيار البودكاست (‎-16 LUFS‎) عشان الحلقات تبقى متساوية.",
      "audio.music": "موسيقى الخلفية",
      "audio.track": "الملف",
      "audio.none": "بدون موسيقى",
      "audio.musicOn": "موسيقى مضافة",
      "audio.volume": "مستوى الموسيقى",
      "audio.ducking": "تخفت لوحدها وقت الكلام (ducking)",
      "audio.fadeIn": "ظهور تدريجي (ث)",
      "audio.fadeOut": "اختفاء تدريجي (ث)",
      "audio.remove": "شيل الموسيقى",
      "audio.pickHint": "اختار ملف صوت من القائمة، أو ارفع ملف MP3/WAV الأول.",
      "audio.noAudioFiles": "مفيش ملفات صوت في المشروع. ارفع MP3 أو WAV أو فيديو فيه صوت.",
      "captions.title": "الترجمة الذكية",
      "captions.phase": "المرحلة 5",
      "captions.hint": "التفريغ بيتم على جهازك بموديل Whisper، ومفيش حاجة بتترفع على الإنترنت. بعد التفريغ تقدر تعدّل كل سطر، وتنزّل SRT، أو تحرق الترجمة في الفيديو وقت التصدير.",
      "captions.start": "ابدأ التفريغ",
      "captions.again": "أعد التفريغ",
      "captions.model": "الموديل",
      "captions.language": "اللغة",
      "captions.auto": "تلقائي",
      "captions.none": "لا توجد ترجمة",
      "captions.lines": "{n} سطر",
      "captions.downloadSrt": "نزّل SRT",
      "captions.clear": "احذف الترجمة",
      "captions.clearConfirm": "هيتشال كل النص المحفوظ. متأكد؟",
      "captions.stop": "إيقاف",
      "captions.working": "جاري التفريغ…",
      "captions.failed": "التفريغ ما اشتغلش",
      "captions.done": "تم التفريغ",
      "captions.play": "اسمع السطر",
      "captions.style": "شكل الترجمة",
      "captions.size": "حجم الخط",
      "captions.position": "المكان",
      "captions.pos.bottom": "أسفل",
      "captions.pos.middle": "وسط",
      "captions.pos.top": "أعلى",
      "captions.colour": "اللون",
      "captions.outline": "سُمك الحدود",
      "captions.background": "خلفية خلف النص",
      "captions.burnHint": "حرق الترجمة في الفيديو من لوحة التصدير.",
      "editor.burnCaptions": "احرق الترجمة في الفيديو",
      "editor.total": "المدة الكلية",
      "editor.clips": "مقاطع",
      "smart.title": "القص الذكي",
      "smart.phase": "المرحلة 4",
      "smart.hint": "وسام بيقيس الميديا الحقيقية بـ FFmpeg (السكات، المشاهد، الأجزاء السوداء)، وبيعرضلك اللي هيتشال قبل التنفيذ. كل قص بيتسجل وتقدر تتراجعه بـ Undo.",
      "smart.analyse": "تحليل الميديا",
      "smart.reanalyse": "إعادة التحليل",
      "smart.analysing": "جاري التحليل… أول مرة ممكن ياخد ثواني.",
      "smart.notAnalysed": "الميديا لسه متحللتش. اضغط «تحليل الميديا» عشان وسام يقيس الصوت والمشاهد.",
      "smart.silenceChip": "{n} سكات · {s} ث",
      "smart.sceneChip": "{n} مشهد",
      "smart.blackChip": "{n} أسود · {s} ث",
      "smart.silences": "شيل السكات",
      "smart.black": "شيل الأجزاء السوداء",
      "smart.repeats": "شيل اللقطات المكررة",
      "smart.scenes": "قسّم عند تغيّر المشهد",
      "smart.highlights": "أقوى اللقطات",
      "smart.highlightsSeconds": "مدة أقوى اللقطات بالثواني",
      "smart.review": "مراجعة قبل التنفيذ",
      "smart.keep": "المدة: {before} → {after}",
      "smart.segments": "المقاطع: {before} → {after}",
      "smart.cutChip": "{s} ث",
      "smart.more": "+{n} جزء كمان",
      "smart.keepsAll": "مفيش جزء هيتشال، بس المقاطع هتتقسم عند تغيّر المشهد.",
      "smart.apply": "طبّق القص",
      "smart.cancel": "إلغاء",
      "smart.applied": "تم القص",
      "smart.failed": "القص الذكي ما اشتغلش",
      "smart.failedShort": "التحليل فشل",
      "smart.needSeconds": "اكتب مدة بالأرقام (ثانية) أكبر من 2",
      "assistant.title": "المساعد الذكي",
      "assistant.phase": "المرحلة 3",
      "assistant.hint": "اكتب طلبك بالعربي أو الإنجليزي. المساعد يجهّز خطة، وانت تشوفها قبل التنفيذ، وتقدر تتراجع بعدها.",
      "assistant.empty": "مثال: «خلي الفيديو عمودي وخلي أول مقطع 30 ثانية».",
      "assistant.placeholder": "اكتب المونتاج اللي عايزه…",
      "assistant.plan": "اطلب خطة",
      "assistant.apply": "طبّق الخطة",
      "assistant.discard": "تجاهل",
      "assistant.applied": "تم تطبيق الخطة",
      "assistant.failed": "المساعد ما قدرش يجهّز خطة",
      "assistant.needText": "اكتب الطلب الأول",
      "job.queued": "في الانتظار",
      "job.running": "شغال",
      "job.done": "خلص",
      "job.failed": "فشل",
      "job.cancelled": "اتوقف",
      "meta.duration": "المدة",
      "meta.resolution": "الدقة",
      "meta.fps": "الإطارات/ث",
      "meta.size": "الحجم",
      "meta.codec": "الترميز",
      "meta.audio": "الصوت",
      "meta.name": "الاسم",
      "meta.type": "النوع",
      "meta.aspect": "المقاس",
      "meta.language": "اللغة",
      "meta.created": "تاريخ الإنشاء",
      "settings.title": "الإعدادات",
      "settings.sub": "مفاتيح مزودي AI وبيانات التطبيق",
      "settings.ai": "إعدادات الذكاء الاصطناعي",
      "settings.aiHint": "المفاتيح تتخزن مشفرة على جهازك، ومش بتظهر كاملة بعد الحفظ.",
      "settings.provider": "المزود",
      "settings.providerHelp": "أي مزود متوافق مع OpenAI يشتغل: OpenRouter، Groq، DeepSeek، Together، Fireworks، Ollama، LM Studio، أو سيرفر عندك. Gemini وClaude لهم محولات أصلية.",
      "settings.baseHelp": "عنوان الـ API كامل، مثل https://openrouter.ai/api/v1 أو http://127.0.0.1:11434/v1 للسيرفر المحلي.",
      "settings.headers": "هيدرز إضافية",
      "settings.headersHelp": "سطر لكل هيدر بالشكل Name: value. تتخزن مشفرة ومش بترجع للواجهة.",
      "settings.headersSaved": "هيدرز محفوظة",
      "assistant.noKey": "مفيش مفتاح AI متظبط. المونتاج والتصدير شغالين عادي — المساعد بس هو اللي محتاج مفتاح.",
      "assistant.openSettings": "افتح الإعدادات",
      "assistant.provider": "المزود",
      "settings.purpose": "الاستخدام",
      "purpose.planning": "أوامر المونتاج",
      "purpose.vision": "تحليل الفيديو",
      "settings.apikey": "مفتاح API",
      "settings.apikeyPlaceholder": "الصق المفتاح هنا",
      "settings.apikeyKeep": "اتركه فاضي عشان تستخدم المفتاح المحفوظ في الاختبار",
      "settings.model": "الموديل",
      "settings.modelPlaceholder": "اسم الموديل",
      "settings.baseurl": "عنوان الـ API",
      "settings.test": "اختبار الاتصال",
      "settings.save": "حفظ",
      "settings.remove": "حذف المفتاح",
      "settings.loadModels": "تحميل الموديلات",
      "settings.saved": "تم حفظ المفتاح",
      "settings.removed": "تم حذف المفتاح",
      "settings.removeConfirm": "هيتحذف المفتاح المحفوظ. متأكد؟",
      "settings.testOk": "الاتصال ناجح",
      "settings.testFail": "الاتصال فشل",
      "settings.testing": "جاري الاختبار…",
      "settings.savedProviders": "المزودون المحفوظون",
      "settings.noProviders": "مفيش مزود محفوظ. البرنامج شغال بالكامل بدون AI، وأوامر AI هتتقفل لحد ما تضيف مفتاح.",
      "settings.lastTest": "آخر اختبار",
      "settings.never": "لم يُختبر",
      "settings.app": "بيانات التطبيق",
      "settings.storage": "مجلد التخزين",
      "settings.db": "قاعدة البيانات",
      "settings.maxUpload": "أقصى حجم للرفع",
      "settings.maxDuration": "أقصى مدة فيديو",
      "settings.allowed": "الصيغ المسموحة",
      "settings.whisper": "موديل التفريغ الصوتي",
      "settings.docs": "احصل على مفتاح",
      "settings.keyStored": "محفوظ",
      "settings.keyMissing": "غير محفوظ",
      "settings.modelsLoaded": "تم تحميل {n} موديل",
      "settings.appLanguage": "لغة الواجهة",
      "error.network": "تعذّر الوصول للسيرفر. اتأكد إن البرنامج شغال.",
      "error.generic": "حدث خطأ",
    },
    en: {
      "app.name": "Wesam",
      "app.sub": "AI Video Studio",
      "nav.group.workspace": "Workspace",
      "nav.group.ai": "AI",
      "nav.group.system": "System",
      "nav.dashboard": "Dashboard",
      "nav.new": "New Project",
      "nav.projects": "My Projects",
      "nav.editor": "AI Video Editor",
      "nav.reels": "Auto Reels",
      "nav.captions": "AI Captions",
      "nav.audio": "Audio Studio",
      "nav.tools": "AI Tools",
      "nav.export": "Export Center",
      "nav.settings": "Settings",
      "phase": "Phase",
      "phase.soon": "This area arrives in Phase {n}. It is not built yet.",
      "phase1": "Phase 2",
      "phase1.title": "Editing engine",
      "phase1.desc": "Cut, split, merge, convert, speed, volume, real export",
      "lang.switch": "العربية",
      "status.ready": "FFmpeg ready",
      "status.missing": "FFmpeg missing",
      "status.checking": "Checking",
      "common.loading": "Loading…",
      "common.save": "Save",
      "common.cancel": "Cancel",
      "common.delete": "Delete",
      "common.close": "Close",
      "common.rename": "Rename",
      "common.duplicate": "Duplicate",
      "common.open": "Open",
      "common.retry": "Retry",
      "common.none": "None",
      "common.unknown": "Unknown",
      "common.yes": "Yes",
      "common.no": "No",
      "common.saved": "Saved",
      "common.error": "Error",
      "common.confirm": "Confirm",
      "common.search": "Search",
      "common.refresh": "Refresh",
      "common.optional": "optional",
      "common.copy": "Copy",
      "dashboard.title": "Dashboard",
      "dashboard.sub": "A quick look at your projects and the system",
      "dashboard.projects": "Projects",
      "dashboard.videos": "Video files",
      "dashboard.storage": "Storage used",
      "dashboard.providers": "AI providers configured",
      "dashboard.recent": "Recent projects",
      "dashboard.activity": "Recent activity",
      "dashboard.ai": "AI services",
      "dashboard.noProjects": "No projects yet. Start with a new project.",
      "dashboard.noActivity": "No activity yet.",
      "dashboard.noProviders": "No AI key saved. The editor works; AI actions stay off.",
      "dashboard.disk": "Disk space",
      "dashboard.free": "free",
      "dashboard.used": "used",
      "dashboard.processing": "Processing",
      "dashboard.none": "None",
      "dashboard.openSettings": "Open AI settings",
      "projects.title": "My Projects",
      "projects.sub": "Every project keeps its own files and instructions",
      "projects.new": "New Project",
      "projects.count": "{n} projects",
      "projects.empty": "No projects yet. Create one and upload your first video.",
      "projects.name": "Project name",
      "projects.namePlaceholder": "e.g. Excel lesson — episode 3",
      "projects.type": "Project type",
      "projects.aspect": "Video size",
      "projects.language": "Video language",
      "projects.create": "Create project",
      "projects.deleteConfirm": "This deletes the project and all its files permanently. Continue?",
      "projects.duplicated": "Project duplicated",
      "projects.deleted": "Project deleted",
      "projects.assets": "Files: {n}",
      "projects.created": "Project created",
      "projects.searchPlaceholder": "Search by name…",
      "type.general": "General",
      "type.advertisement": "Advertisement",
      "type.social": "Social media",
      "type.educational": "Educational",
      "type.documentary": "Documentary",
      "editor.title": "AI Video Editor",
      "editor.sub": "Upload, trim, adjust and export the final video on your machine.",
      "editor.bin": "Media bin",
      "editor.upload": "Drag a video here or click to choose",
      "editor.uploadHint": "MP4, MOV, AVI, WebM, MKV — up to {n} MB",
      "editor.uploading": "Uploading",
      "editor.processing": "Analysing the file on the server…",
      "editor.uploaded": "File uploaded",
      "editor.noAssets": "No files in this project yet. Upload a video to start.",
      "editor.preview": "Preview",
      "editor.selectAsset": "Select a file from the bin to preview it",
      "editor.details": "File details",
      "editor.project": "Project details",
      "editor.timeline": "Timeline",
      "editor.timelineNote": "The interactive timeline (trim, split, reorder, captions, audio) is Phase 6. Below are your real files at their real durations.",
      "editor.track.video": "Video",
      "editor.track.text": "Text",
      "editor.track.audio": "Audio",
      "editor.emptyTrack": "empty",
      "editor.deleteAsset": "Delete file",
      "editor.deleteAssetConfirm": "This removes the file from the project and from disk. Continue?",
      "editor.assetDeleted": "File deleted",
      "editor.noProject": "No project selected",
      "editor.pickProject": "Open a project from My Projects, or create a new one.",
      "editor.phase2": "Cut, merge, convert, audio processing — Phase 2",
      "editor.saved": "Project details saved",
      "editor.playbackError": "This browser cannot play this file directly. The file itself is stored and intact.",
      "editor.addClip": "Add clip to the edit",
      "editor.addSelected": "Add selected",
      "editor.editList": "Edit list",
      "editor.editEmpty": "The edit list is empty",
      "editor.editEmptyHint": "Pick a video in the bin and press + or \"Add selected\", then trim, change speed, set volume and export.",
      "editor.clipAdded": "Clip added",
      "editor.in": "In",
      "editor.out": "Out",
      "editor.speed": "Speed",
      "editor.volume": "Volume",
      "editor.splitAt": "Split at the playhead",
      "editor.splitDone": "Split at",
      "editor.moveUp": "Move up",
      "editor.moveDown": "Move down",
      "editor.missingFile": "missing file",
      "editor.export": "Export",
      "editor.format": "Format",
      "editor.resolution": "Resolution",
      "editor.aspect": "Aspect",
      "editor.fps": "FPS",
      "editor.quality": "Quality",
      "editor.quality.standard": "Standard",
      "editor.quality.high": "High",
      "editor.quality.maximum": "Maximum",
      "editor.sourceSize": "Source",
      "editor.outputSize": "Output size",
      "editor.estimatedSize": "Estimated size",
      "editor.startExport": "Start export",
      "editor.needClips": "Add at least one clip to the edit list before exporting.",
      "editor.exporting": "Exporting",
      "editor.cancelExport": "Stop export",
      "editor.cancelled": "The export was stopped.",
      "editor.download": "Download video",
      "editor.playExport": "Play the result",
      "editor.exportDone": "Export finished",
      "editor.exportFailed": "Export failed",
      "editor.undo": "Undo",
      "editor.redo": "Redo",
      "editor.undone": "Undone",
      "editor.redone": "Redone",
      "editor.planResult": "Result",
      "export.title": "Export centre",
      "export.sub": "Set the format, start an export, and follow the queue and the history.",
      "export.phase": "Phase 7",
      "export.start": "Start a new export",
      "export.project": "Project",
      "export.settings": "Settings",
      "export.go": "Start export",
      "export.hint": "Exports run in the background with real progress and can be stopped at any moment. Your original file is never changed.",
      "export.noMedia": "This project has no media yet. Upload a video first.",
      "export.noProjects": "No projects yet.",
      "export.queue": "Export queue",
      "export.running": "{n} running",
      "export.queueEmpty": "Nothing is exporting right now.",
      "export.history": "Export history",
      "export.historyEmpty": "No previous exports.",
      "export.stop": "Stop",
      "export.done": "done",
      "export.failed": "failed",
      "export.cancelled": "cancelled",
      "export.download": "Download",
      "export.started": "Export started",
      "export.failedStart": "The export did not start",
      "export.source": "source",
      "export.preset.youtube": "YouTube 1080p",
      "export.preset.reels": "Reels / TikTok",
      "export.preset.square": "Instagram square",
      "export.preset.web": "Web 720p",
      "export.preset.archive": "Archive MOV",
      "timeline.zoom": "Timeline zoom",
      "timeline.zoomIn": "Zoom in",
      "timeline.zoomOut": "Zoom out",
      "timeline.fit": "Fit",
      "timeline.hint": "Drag a clip edge to trim it, drag the clip itself to reorder, click the ruler to move the playhead. Trims and reorders save immediately and can be undone.",
      "timeline.trimmed": "Clip trimmed",
      "timeline.reordered": "Clips reordered",
      "timeline.noCaptions": "No captions yet. Start transcription in the captions panel.",
      "audio.title": "Audio studio",
      "audio.phase": "Phase 5",
      "audio.hint": "Clean the clips (noise reduction and level matching) and add a music bed that steps back while someone is talking.",
      "audio.cleanup": "Audio cleanup",
      "audio.cleanupOn": "cleanup on",
      "audio.denoise": "Reduce noise (fans, hiss)",
      "audio.strength": "Strength",
      "audio.normalize": "Match the loudness",
      "audio.normalizeHint": "Targets the podcast standard (-16 LUFS) so every episode sounds level.",
      "audio.music": "Music bed",
      "audio.track": "File",
      "audio.none": "No music",
      "audio.musicOn": "music added",
      "audio.volume": "Music level",
      "audio.ducking": "Duck under speech",
      "audio.fadeIn": "Fade in (s)",
      "audio.fadeOut": "Fade out (s)",
      "audio.remove": "Remove music",
      "audio.pickHint": "Pick an audio file from the list, or upload an MP3/WAV first.",
      "audio.noAudioFiles": "This project has no audio files yet. Upload an MP3, WAV, or a video with sound.",
      "captions.title": "Captions",
      "captions.phase": "Phase 5",
      "captions.hint": "Transcription runs on your machine with a Whisper model; nothing is uploaded. Afterwards you can edit every line, download the SRT, or burn the captions into the exported video.",
      "captions.start": "Start transcribing",
      "captions.again": "Transcribe again",
      "captions.model": "Model",
      "captions.language": "Language",
      "captions.auto": "Auto",
      "captions.none": "No captions yet",
      "captions.lines": "{n} lines",
      "captions.downloadSrt": "Download SRT",
      "captions.clear": "Delete captions",
      "captions.clearConfirm": "This removes every saved line. Are you sure?",
      "captions.stop": "Stop",
      "captions.working": "Transcribing…",
      "captions.failed": "Transcription did not run",
      "captions.done": "Transcription finished",
      "captions.play": "Hear this line",
      "captions.style": "Caption style",
      "captions.size": "Font size",
      "captions.position": "Position",
      "captions.pos.bottom": "Bottom",
      "captions.pos.middle": "Middle",
      "captions.pos.top": "Top",
      "captions.colour": "Colour",
      "captions.outline": "Outline",
      "captions.background": "Background box",
      "captions.burnHint": "Burning captions into the video happens in the export panel.",
      "editor.burnCaptions": "Burn captions into the video",
      "editor.total": "Total",
      "editor.clips": "clips",
      "smart.title": "Smart cuts",
      "smart.phase": "Phase 4",
      "smart.hint": "Wesam measures the real media with FFmpeg (silences, scenes, black stretches) and shows you exactly what would be cut before anything changes. Every cut is a revision, so undo works.",
      "smart.analyse": "Analyse media",
      "smart.reanalyse": "Re-analyse",
      "smart.analysing": "Analysing… the first pass on a long video takes a few seconds.",
      "smart.notAnalysed": "Nothing measured yet. Press Analyse media and Wesam measures the audio and the shots.",
      "smart.silenceChip": "{n} silences · {s}s",
      "smart.sceneChip": "{n} scenes",
      "smart.blackChip": "{n} black · {s}s",
      "smart.silences": "Remove silences",
      "smart.black": "Remove black frames",
      "smart.repeats": "Remove repeated shots",
      "smart.scenes": "Split at scene changes",
      "smart.highlights": "Keep highlights",
      "smart.highlightsSeconds": "Highlight length in seconds",
      "smart.review": "Review before applying",
      "smart.keep": "Length: {before} → {after}",
      "smart.segments": "Clips: {before} → {after}",
      "smart.cutChip": "{s}s",
      "smart.more": "+{n} more",
      "smart.keepsAll": "Nothing is removed; the clip is only split at its scene changes.",
      "smart.apply": "Apply cut",
      "smart.cancel": "Cancel",
      "smart.applied": "Cut applied",
      "smart.failed": "The smart cut did not run",
      "smart.failedShort": "Analysis failed",
      "smart.needSeconds": "Type a length in seconds (more than 2)",
      "assistant.title": "AI assistant",
      "assistant.phase": "Phase 3",
      "assistant.hint": "Describe the edit in Arabic or English. The assistant proposes a plan, you review it before anything changes, and you can undo it afterwards.",
      "assistant.empty": "Try: \"make it vertical and trim the first clip to 30 seconds\".",
      "assistant.placeholder": "Describe the edit you want…",
      "assistant.plan": "Plan it",
      "assistant.apply": "Apply the plan",
      "assistant.discard": "Discard",
      "assistant.applied": "Plan applied",
      "assistant.failed": "The assistant could not build a plan",
      "assistant.needText": "Type the instruction first",
      "job.queued": "queued",
      "job.running": "running",
      "job.done": "done",
      "job.failed": "failed",
      "job.cancelled": "stopped",
      "meta.duration": "Duration",
      "meta.resolution": "Resolution",
      "meta.fps": "FPS",
      "meta.size": "Size",
      "meta.codec": "Codec",
      "meta.audio": "Audio",
      "meta.name": "Name",
      "meta.type": "Type",
      "meta.aspect": "Size",
      "meta.language": "Language",
      "meta.created": "Created",
      "settings.title": "Settings",
      "settings.sub": "AI provider keys and application details",
      "settings.ai": "AI configuration",
      "settings.aiHint": "Keys are encrypted on your machine and never shown in full after saving.",
      "settings.provider": "Provider",
      "settings.providerHelp": "Any OpenAI-compatible provider works: OpenRouter, Groq, DeepSeek, Together, Fireworks, Ollama, LM Studio, or your own server. Gemini and Claude have native adapters.",
      "settings.baseHelp": "Full API base URL, for example https://openrouter.ai/api/v1 or http://127.0.0.1:11434/v1 for a local server.",
      "settings.headers": "Extra headers",
      "settings.headersHelp": "One header per line as Name: value. Stored encrypted and never returned to the browser.",
      "settings.headersSaved": "saved headers",
      "assistant.noKey": "No AI key is configured. Editing and export work normally; only the assistant needs a key.",
      "assistant.openSettings": "Open settings",
      "assistant.provider": "Provider",
      "settings.purpose": "Used for",
      "purpose.planning": "Editing instructions",
      "purpose.vision": "Video analysis",
      "settings.apikey": "API key",
      "settings.apikeyPlaceholder": "Paste the key here",
      "settings.apikeyKeep": "Leave empty to test with the saved key",
      "settings.model": "Model",
      "settings.modelPlaceholder": "Model name",
      "settings.baseurl": "API base URL",
      "settings.test": "Test connection",
      "settings.save": "Save",
      "settings.remove": "Remove key",
      "settings.loadModels": "Load models",
      "settings.saved": "Key saved",
      "settings.removed": "Key removed",
      "settings.removeConfirm": "The saved key will be deleted. Continue?",
      "settings.testOk": "Connection OK",
      "settings.testFail": "Connection failed",
      "settings.testing": "Testing…",
      "settings.savedProviders": "Saved providers",
      "settings.noProviders": "No provider saved. The app works fully without AI; AI actions stay off until you add a key.",
      "settings.lastTest": "Last test",
      "settings.never": "never tested",
      "settings.app": "Application",
      "settings.storage": "Storage folder",
      "settings.db": "Database",
      "settings.maxUpload": "Max upload size",
      "settings.maxDuration": "Max video length",
      "settings.allowed": "Allowed formats",
      "settings.whisper": "Transcription model",
      "settings.docs": "Get a key",
      "settings.keyStored": "saved",
      "settings.keyMissing": "not saved",
      "settings.modelsLoaded": "{n} models loaded",
      "settings.appLanguage": "Interface language",
      "error.network": "Could not reach the server. Make sure the app is running.",
      "error.generic": "Something went wrong",
    },
  };

  const ICONS = {
    dashboard: '<path d="M3 13h8V3H3v10Zm0 8h8v-6H3v6Zm10 0h8V11h-8v10Zm0-18v6h8V3h-8Z"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
    editor: '<path d="M4 5h16v14H4z"/><path d="M8 5v14M4 10h4"/>',
    reels: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 9h18M9 4l2 5M15 4l2 5"/>',
    captions: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M7 14h4M13 14h4M7 10h10"/>',
    audio: '<path d="M4 12v-1M8 12V7M12 12V4M16 12V8M20 12v-2"/>',
    tools: '<path d="M14 4l6 6-9 9H5v-6l9-9Z"/><path d="M13 5l6 6"/>',
    export: '<path d="M12 3v12"/><path d="M8 11l4 4 4-4"/><path d="M4 17v3h16v-3"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
    upload: '<path d="M12 16V4"/><path d="M8 8l4-4 4 4"/><path d="M4 17v3h16v-3"/>',
    film: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 5H6a2 2 0 0 0-2 2v9"/>',
    play: '<path d="M8 5l11 7-11 7V5Z"/>',
    pause: '<path d="M8 5v14M16 5v14"/>',
    check: '<path d="M4 12l5 5L20 6"/>',
    alert: '<path d="M12 3l9 17H3L12 3Z"/><path d="M12 9v5M12 17h.01"/>',
    spark: '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2 2-6Z"/>',
    disk: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M7 15h.01M11 15h6"/>',
    key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l8-8 3 3-2 2-2-2-2 2 2 2-3 3"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  };

  const NAV = [
    { group: "nav.group.workspace" },
    { id: "dashboard", href: "dashboard.html", icon: "dashboard", phase: 1 },
    { id: "new", href: "projects.html#new", icon: "plus", phase: 1 },
    { id: "projects", href: "projects.html", icon: "folder", phase: 1 },
    { id: "editor", href: "editor.html", icon: "editor", phase: 1 },
    { group: "nav.group.ai" },
    { id: "reels", href: "#", icon: "reels", phase: 4 },
    { id: "captions", href: "editor.html", icon: "captions", phase: 5 },
    { id: "audio", href: "editor.html", icon: "audio", phase: 5 },
    { id: "tools", href: "#", icon: "tools", phase: 3 },
    { id: "export", href: "export.html", icon: "export", phase: 7 },
    { group: "nav.group.system" },
    { id: "settings", href: "settings.html", icon: "settings", phase: 1 },
  ];

  const urlLang = new URLSearchParams(location.search).get("lang");
  let lang = urlLang === "en" || urlLang === "ar" ? urlLang : (localStorage.getItem("wesam.lang") || "ar");

  function t(key, vars) {
    const table = I18N[lang] || I18N.ar;
    let value = table[key] ?? I18N.en[key] ?? key;
    if (vars) {
      for (const [name, replacement] of Object.entries(vars)) {
        value = value.replace(new RegExp(`\\{${name}\\}`, "g"), replacement);
      }
    }
    return value;
  }

  function icon(name, size = 16) {
    const path = ICONS[name] || ICONS.spark;
    return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
  }

  async function api(path, options = {}) {
    const response = await fetch(path, {
      headers: options.body && !(options.body instanceof FormData) ? { "Content-Type": "application/json" } : {},
      ...options,
    });
    let payload = null;
    const text = await response.text();
    if (text) {
      try { payload = JSON.parse(text); } catch { payload = { error: text }; }
    }
    if (!response.ok) {
      const message = (payload && (payload.error || payload.detail)) || `HTTP ${response.status}`;
      const error = new Error(typeof message === "string" ? message : JSON.stringify(message));
      error.status = response.status;
      error.payload = payload;
      throw error;
    }
    return payload;
  }

  function toast(type, title, body = "", timeout = 6000) {
    let host = document.getElementById("toasts");
    if (!host) {
      host = document.createElement("div");
      host.id = "toasts";
      document.body.appendChild(host);
    }
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.innerHTML = `<div>${icon(type === "ok" ? "check" : type === "err" ? "alert" : "spark", 16)}</div>
      <div><strong>${escapeHtml(title)}</strong>${body ? `<div class="body">${escapeHtml(body)}</div>` : ""}</div>`;
    host.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; setTimeout(() => el.remove(), 250); }, timeout);
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  }

  const BYTE_UNITS = {
    ar: { B: "بايت", KB: "ك.ب", MB: "م.ب", GB: "ج.ب", TB: "ت.ب" },
    en: { B: "B", KB: "KB", MB: "MB", GB: "GB", TB: "TB" },
  };

  function fmtBytes(bytes) {
    const n = Number(bytes) || 0;
    const units = BYTE_UNITS[lang] || BYTE_UNITS.en;
    if (n < 1024) return `${n} ${units.B}`;
    const order = ["KB", "MB", "GB", "TB"];
    let value = n / 1024;
    let index = 0;
    while (value >= 1024 && index < order.length - 1) { value /= 1024; index += 1; }
    return `${value.toFixed(value >= 10 ? 0 : 1)} ${units[order[index]]}`;
  }

  function fmtDuration(seconds) {
    const total = Math.max(0, Math.round(Number(seconds) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    const pad = (v) => String(v).padStart(2, "0");
    return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString(lang === "ar" ? "ar-EG" : "en-GB", {
      year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit",
    });
  }

  function applyTranslations(root = document) {
    root.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    root.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
    });
    root.querySelectorAll("[data-i18n-title]").forEach((el) => {
      el.setAttribute("title", t(el.getAttribute("data-i18n-title")));
    });
  }

  function setLang(next) {
    lang = next === "en" ? "en" : "ar";
    localStorage.setItem("wesam.lang", lang);
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    if (document.body) document.body.dir = lang === "ar" ? "rtl" : "ltr";
    buildShell();
    applyTranslations();
    document.dispatchEvent(new CustomEvent("dn:lang", { detail: { lang } }));
  }

  function currentPage() {
    const file = (location.pathname.split("/").pop() || "dashboard.html").split("#")[0];
    return file.replace(".html", "") || "dashboard";
  }

  function buildShell() {
    const nav = document.getElementById("sidebar-nav");
    if (nav) {
      const active = currentPage();
      nav.innerHTML = NAV.map((item) => {
        if (item.group) return `<div class="nav-group-label">${t(item.group)}</div>`;
        const disabled = !item.href || item.href === "#";
        const isActive = item.id === active;
        return `<button class="nav-item ${isActive ? "active" : ""}" data-nav="${item.id}" data-phase="${item.phase}" ${disabled ? "disabled" : ""}
            ${disabled ? "" : `onclick="location.href='${item.href}'"`}>
            ${icon(item.icon)}
            <span class="label">${t(`nav.${item.id}`)}</span>
            ${disabled ? `<span class="nav-badge">${t("phase")} ${item.phase}</span>` : ""}
          </button>`;
      }).join("");
      nav.querySelectorAll(".nav-item[disabled]").forEach((button) => {
        button.addEventListener("click", (event) => {
          event.preventDefault();
          toast("warn", t("phase.soon", { n: button.dataset.phase }));
        });
      });
    }
    const brand = document.getElementById("brand-text");
    if (brand) {
      brand.innerHTML = `<span class="brand-name">${t("app.name")}</span><span class="brand-sub">${t("app.sub")}</span>`;
    }
    const foot = document.getElementById("sidebar-foot");
    if (foot) {
      foot.innerHTML = `<div class="build-chip">
        <strong>${t("phase1")} — ${t("phase1.title")}</strong>
        <span>${t("phase1.desc")}</span>
      </div>`;
    }
    const switcher = document.getElementById("lang-switch");
    if (switcher) {
      switcher.innerHTML = `<button data-lang="ar" class="${lang === "ar" ? "active" : ""}">العربية</button>
        <button data-lang="en" class="${lang === "en" ? "active" : ""}">EN</button>`;
      switcher.querySelectorAll("button").forEach((button) => {
        button.addEventListener("click", () => setLang(button.dataset.lang));
      });
    }
  }

  async function checkHealth() {
    const chip = document.getElementById("health-chip");
    if (!chip) return;
    chip.innerHTML = `<span class="badge"><span class="spinner"></span>${t("status.checking")}</span>`;
    try {
      const health = await api("/api/health");
      chip.innerHTML = health.ffmpeg && health.ffprobe
        ? `<span class="badge ok"><span class="dot"></span>${t("status.ready")} · v${health.version}</span>`
        : `<span class="badge err"><span class="dot"></span>${t("status.missing")}</span>`;
      window.DN_HEALTH = health;
    } catch (error) {
      chip.innerHTML = `<span class="badge err"><span class="dot"></span>${t("status.missing")}</span>`;
    }
  }

  function init() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    if (document.body) document.body.dir = lang === "ar" ? "rtl" : "ltr";
    buildShell();
    applyTranslations();
    checkHealth();
  }

  document.addEventListener("DOMContentLoaded", init);

  return { t, icon, api, toast, escapeHtml, fmtBytes, fmtDuration, fmtDate, setLang, applyTranslations, currentPage, get lang() { return lang; } };
})();
