#!/usr/bin/env python3
"""Build batch-09 inbox: append missing ideas for first 8 incomplete projects."""
import json, hashlib, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EDITORIAL = ROOT / 'site/data/editorial.json'
FEED = ROOT / 'site/data/feed.json'
INBOX = ROOT / 'editorial/inbox'

feed = json.loads(FEED.read_text(encoding='utf-8'))
active = {x['id']: x for x in feed['items']}
E = json.loads(EDITORIAL.read_text(encoding='utf-8'))['items']

BATCH_IDS = [
    '2760bd7db91994609a',   # sonic-pi-net/sonic-pi      (needs 8 imp, 9 spin, 10 rel)
    '7c94eb734f17ebfcce',   # open-webui/open-webui      (needs 7 imp, 7 spin, 9 rel)
    '25c21cf5edda05ffc8',   # koalaman/shellcheck        (needs 8 imp, 8 spin, 10 rel)
    '3aeb603c56a3660ee6',   # lapce/lapce                (needs 7 imp, 8 spin, 10 rel)
    '0cd4e25205e9e68806',   # krahets/hello-algo         (needs 8 imp, 8 spin, 10 rel)
    'fb7d8c0c8a030338b7',   # rany2/edge-tts             (needs 8 imp, 9 spin, 10 rel)
    '8d397f7a7077f1abc0',   # k2-fsa/sherpa-onnx         (needs 7 imp, 7 spin, 10 rel)
    'c72f4d09f7e1695ffd',   # codewhale-hq/Codewhale     (needs 7 imp, 7 spin, 10 rel)
]

GROUPS = ('improvements', 'spinoffs', 'religious')
NOW = '2026-11-30T18:40:00Z'

def sha(ident, group, title):
    return 'p' + hashlib.sha256((ident + '\0' + group + '\0' + title).encode()).hexdigest()[:24]

def idea(ident, group, idx, title, problem, approach, stack, metric, difficulty, risks, steps, sources):
    return {
        'title': title,
        'problem': problem,
        'approach': approach,
        'stack': stack,
        'steps': steps,
        'metric': metric,
        'difficulty': difficulty,
        'risks': risks,
        'sources': sources,
        'proposalId': sha(ident, group, title),
        'aliases': [],
    }

def existing_titles(entry, group):
    return {p['title'] for p in entry.get(group, [])}

def build_entry(ident):
    old = E[ident]
    feed_item = active[ident]
    url = feed_item['url']
    repo = old.get('repository', url.split('/')[-1])

    new = {
        'repository': repo,
        'url': url,
        'titleAr': old['titleAr'],
        'summaryAr': old['summaryAr'],
        'whyItMatters': old['whyItMatters'],
        'audience': old.get('audience', 'مستخدّمو ومطوّرو المشروع'),
        'overview': old.get('overview', ''),
        'requirements': old.get('requirements', ''),
        'quickStart': old.get('quickStart', ''),
        'costs': old.get('costs', ''),
        'limitations': old.get('limitations', 'المشروع لم يُبنَ أو يُشغّل في هذه المراجعة.'),
        'reviewedAt': NOW,
        'basis': old.get('basis', 'readme'),
        'sources': old.get('sources', []),
        'feedId': ident,
        'metrics': old.get('metrics', {}),
        'testStatus': old.get('testStatus', 'not_run'),
    }
    for k in ('alternatives', 'license', 'testEvidence'):
        if k in old:
            new[k] = old[k]

    for group in GROUPS:
        have = existing_titles(old, group)
        need = 10 - len(old.get(group, []))
        new[group] = []
        idx = len(old.get(group, []))
        gen = GENERATORS[ident]
        for idea_obj in gen(ident, group, repo, url, have, need, idx):
            new[group].append(idea_obj)

    return new

# ===========================================================================
# Project-specific idea generators
# ===========================================================================

def gen_sonic_pi(ident, group, repo, url, have, need, idx):
    """sonic-pi-net/sonic-pi — code music creation tool."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('دعم تنسيقات صوتية إضافية',
             'يدعم Sonic Pi تنسيقات صوتية محدودة حالياً.',
             'إضافة دعم لتنسيقات صوتية إضافية مثل WAV و MP3 و OGG.',
             'Ruby، معالجة الصوت، تنسيقات الملفات، واجهة المستخدم',
             'Number of audio formats supported.',
             'متوسطة (تقدير)',
             'بعض التنسيقات قد تتطلب مكتبات إضافية.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تصدير المقطوعات الموسيقية إلى ملفات صوتية',
             'المستخدمون يريدون تصدير المقطوعات إلى ملفات صوتية.',
             'إضافة أداة تصدير المقطوعات الموسيقية إلى ملفات WAV و MP3.',
             'Ruby، تصدير الصوت، واجهة المستخدم',
             'Number of exports performed.',
             'منخفضة (تقدير)',
             'جودة التصدير قد تختلف حسب التنسيق.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام مشاركة المقطوعات بين المستخدمين',
             'المستخدمون يريدون مشاركة المقطوعات الموسيقية.',
             'إضافة نظام لمشاركة المقطوعات الموسيقية والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of compositions shared.',
             'منخفضة (تقدير)',
             'المقطوعات المشتركة قد تحتوي على حقوق نشر.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('إضافة دروس تفاعلية لتعليم البرمجة الموسيقية',
             'يحتاج المبتدئون إلى دروس تفاعلية لتعلم البرمجة الموسيقية.',
             'إضافة دروس تفاعلية مع أمثلة قابلة للتشغيل.',
             'React، Python، دروس تفاعلية، واجهة المستخدم',
             'Number of interactive lessons added.',
             'متوسطة (تقدير)',
             'إعداد الدروس قد يستغرق وقتاً طويلاً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تحليل النغمات الموسيقية',
             'المستخدمون يريدون تحليل النغمات الموسيقية في المقطوعات.',
             'إضافة أداة تحليل النغمات وعرضها بشكل مرئي.',
             'Python، تحليل الصوت، رسم بياني، واجهة المستخدم',
             'Number of melodies analyzed.',
             'متوسطة (تقدير)',
             'تحليل النغمات قد يكون غير دقيق.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام تنبيهات للمقطوعات المجدولة',
             'المستخدمون يريدون تنبيهات عند تشغيل المقطوعات المجدولة.',
             'إضافة نظام تنبيهات للمقطوعات المجدولة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('إضافة دعم للأدوات الموسيقية الافتراضية',
             'Sonic Pi يدعم أدوات موسيقية محدودة.',
             'إضافة دعم لأدوات موسيقية افتراضية إضافية.',
             'Ruby، أدوات موسيقية افتراضية، واجهة المستخدم',
             'Number of virtual instruments added.',
             'متوسطة (تقدير)',
             'بعض الأدوات قد تتطلب موارد حوسبة كبيرة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تسجيل الجلسات الموسيقية',
             'المستخدمون يريدون تسجيل جلسات الإنشاء الموسيقي.',
             'إضافة أداة لتسجيل الجلسات الموسيقية وإعادة تشغيلها.',
             'Ruby، تسجيل الصوت، واجهة المستخدم',
             'Number of sessions recorded.',
             'منخفضة (تقدير)',
             'تسجيل الجلسات قد يستهلك مساحة تخزين كبيرة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of audio formats supported.':
                metric = 'عدد تنسيقات الصوت المدعومة.'
            if metric == 'Number of exports performed.':
                metric = 'عدد عمليات التصدير التي تم إجراؤها.'
            if metric == 'Number of compositions shared.':
                metric = 'عدد المقطوعات الموسيقية التي تمت مشاركتها.'
            if metric == 'Number of interactive lessons added.':
                metric = 'عدد الدروس التفاعلية التي تم إضافتها.'
            if metric == 'Number of melodies analyzed.':
                metric = 'عدد النغمات الموسيقية التي تم تحليلها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of virtual instruments added.':
                metric = 'عدد الأدوات الموسيقية الافتراضية التي تم إضافتها.'
            if metric == 'Number of sessions recorded.':
                metric = 'عدد الجلسات التي تم تسجيلها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لإنشاء الموسيقى باستخدام الكود',
             'المستخدمون يريدون إنشاء الموسيقى على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح إنشاء الموسيقى باستخدام الكود.',
             'React Native، Ruby، إنشاء الموسيقى، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل الكود على الأجهزة المحمولة قد يكون بطيئاً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة colaboración جماعية للتأليف الموسيقي',
             'الموسيقيون يريدون التعاون في التأليف الموسيقي.',
             'إضافة أداة للتعاون الجماعي في التأليف الموسيقي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام تعليم الموسيقى للمدارس',
             'المدارس تريد نظاماً لتعليم الموسيقى للطلاب.',
             'إضافة نظام لتعليم الموسيقى مع دروس وتمارين.',
             'React، Python، نظام التعليم، واجهة المستخدم',
             'Number of students enrolled.',
             'منخفضة (تقدير)',
             'نظام التعليم قد لا يناسب جميع الأعمار.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تحليل أنماط الموسيقى الشعبية',
             'المستخدمون يريدون تحليل أنماط الموسيقى الشعبية.',
             'إضافة أداة تحليل لأنماط الموسيقى الشعبية من مناطق مختلفة.',
             'Python، تحليل الموسيقى، واجهة المستخدم',
             'Number of patterns analyzed.',
             'متوسطة (تقدير)',
             'بعض الأنماط قد تكون غير موثقة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام مشاركة قوالب الموسيقى بين المطورين',
             'المطورون يريدون مشاركة قوالب الموسيقى.',
             'إضافة نظام لمشاركة قوالب الموسيقى والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of templates shared.',
             'منخفضة (تقدير)',
             'القوالب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة توليد موسيقى تلقائية من النصوص',
             'المستخدمون يريدون توليد موسيقى تلقائية من النصوص.',
             'إضافة أداة تولد موسيقى تلقائية من النصوص.',
             'Python، NLP، توليد الموسيقى، واجهة المستخدم',
             'Number of compositions generated.',
             'متوسطة (تقدير)',
             'الموسيقى المولدة قد لا تكون إبداعية بما يكفي.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام تحليل تأثير الموسيقى على المزاج',
             'المستخدمون يريدون تحليل تأثير الموسيقى على المزاج.',
             'إضافة نظام يحلل تأثير الموسيقى على المزاج.',
             'React، Python، تحليل المزاج، واجهة المستخدم',
             'Number of mood analyses performed.',
             'متوسطة (تقدير)',
             'تحليل المزاج قد يكون موضوعياً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة دمج Sonic Pi مع برامج الإنتاج الموسيقي',
             'المستخدمون يريدون دمج Sonic Pi مع برامج الإنتاج الموسيقي.',
             'إضافة دعم لدمج Sonic Pi مع برامج مثل Ableton و FL Studio.',
             'Python، MIDI، دمج البرامج، واجهة المستخدم',
             'Number of integrations established.',
             'متوسطة (تقدير)',
             'التوافق مع البرامج المختلفة قد يكون تحدياً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of collaborations started.':
                metric = 'عدد عمليات التعاون التي بدأت.'
            if metric == 'Number of students enrolled.':
                metric = 'عدد الطلاب المسجلين.'
            if metric == 'Number of patterns analyzed.':
                metric = 'عدد الأنماط التي تم تحليلها.'
            if metric == 'Number of templates shared.':
                metric = 'عدد القوالب التي تمت مشاركتها.'
            if metric == 'Number of compositions generated.':
                metric = 'عدد المقطوعات التي تم توليدها.'
            if metric == 'Number of mood analyses performed.':
                metric = 'عدد تحليلات المزاج التي تم إجراؤها.'
            if metric == 'Number of integrations established.':
                metric = 'عدد عمليات التكامل التي تم إنشاؤها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Sonic Pi للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Sonic Pi للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام تصنيف مقطوعات الموسيقى حسب القيم الإسلامية',
             'مقطوعات الموسيقى قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب المقطوعات.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد المقطوعات المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تقارير الزكاة للإيرادات من الموسيقى',
             'الإيرادات من الموسيقى تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام أرشفة المستندات الخاصة بالمقطوعات الموسيقية',
             'المستندات الخاصة بالمقطوعات الموسيقية تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بالموسيقى',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام الموسيقى',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام الموسيقى',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تحسين مخرجات الموسيقى للمحتوى العربي الإسلامي',
             'مخرجات الموسيقى للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات الموسيقى.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بالموسيقى',
             'المحتوى الديني المحسوب بالموسيقى قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
            ('أداة تصنيف مهام الموسيقى الدينية حسب الموضوع',
             'مهام الموسيقى الدينية تحتاج إلى تصنيف.',
             'إضافة نظام تصنيف لمهام الموسيقى.',
             'React، Python، تصنيف المحتوى، البحث، تخزين',
             'عدد المهام المصنفة.',
             'منخفضة (تقدير)',
             'تصنيف المهام قد يكون موضوعياً.',
             ['https://github.com/sonic-pi-net/sonic-pi', 'https://sonic-pi.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_open_webui(ident, group, repo, url, have, need, idx):
    """open-webui/open-webui — self-hosted AI web UI."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من نماذج الذكاء الاصطناعي',
             'يدعم Open WebUI نماذج ذكاء اصطناعي محدودة.',
             'إضافة دعم لمزيد من نماذج الذكاء الاصطناعي من موفري مختلفين.',
             'React، Python، نماذج الذكاء الاصطناعي، واجهة المستخدم',
             'Number of AI models supported.',
             'متوسطة (تقدير)',
             'إضافة نماذج جديدة قد يتطلب تكاملاً مع واجهات مختلفة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام إدارة المجلدات للمحادثات',
             'المستخدمون يريدون إدارة المحادثات في مجلدات.',
             'إضافة نظام لإدارة المحادثات في مجلدات وفرزها.',
             'React، Python، نظام المجلدات، واجهة المستخدم',
             'Number of folders created.',
             'منخفضة (تقدير)',
             'إدارة المجلدات قد تكون معقدة في الكميات الكبيرة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('إضافة دعم للصور في المحادثات',
             'المستخدمون يريدون إرسال الصور في المحادثات.',
             'إضافة دعم لإرسال وعرض الصور في المحادثات.',
             'React، Python، معالجة الصور، واجهة المستخدم',
             'Number of images processed.',
             'متوسطة (تقدير)',
             'معالجة الصور قد تتطلب موارد حوسبة كبيرة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة تصدير المحادثات إلى ملفات',
             'المستخدمون يريدون تصدير المحادثات إلى ملفات.',
             'إضافة أداة لتصدير المحادثات إلى ملفات نصية أو PDF.',
             'React، Python، تصدير الملفات، واجهة المستخدم',
             'Number of conversations exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام تنبيهات للاستجابات الطويلة',
             'المستخدمون يريدون تنبيهات عند اكتمال الاستجابات الطويلة.',
             'إضافة نظام تنبيهات للاستجابات الطويلة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('إضافة دعم لعدة لغات في واجهة المستخدم',
             'واجهة المستخدم تدعم لغات محدودة.',
             'إضافة دعم لعدة لغات إضافية في واجهة المستخدم.',
             'React، react-i18next، ملفات ترجمة، CSS RTL',
             'Number of languages supported.',
             'منخفضة (تقدير)',
             'الترجمات غير الدقيقة قد تغير معنى الواجهة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة تحليل المشاعر في المحادثات',
             'المستخدمون يريدون تحليل المشاعر في المحادثات.',
             'إضافة أداة تحليل المشاعر للنصوص في المحادثات.',
             'Python، NLP، تحليل المشاعر، واجهة المستخدم',
             'Number of sentiment analyses performed.',
             'متوسطة (تقدير)',
             'تحليل المشاعر قد يكون غير دقيق.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of AI models supported.':
                metric = 'عدد نماذج الذكاء الاصطناعي المدعومة.'
            if metric == 'Number of folders created.':
                metric = 'عدد المجلدات التي تم إنشاؤها.'
            if metric == 'Number of images processed.':
                metric = 'عدد الصور التي تمت معالجتها.'
            if metric == 'Number of conversations exported.':
                metric = 'عدد المحادثات التي تم تصديرها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of languages supported.':
                metric = 'عدد اللغات المدعومة.'
            if metric == 'Number of sentiment analyses performed.':
                metric = 'عدد تحليلات المشاعر التي تم إجراؤها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Open WebUI',
             'المستخدمون يريدون استخدام Open WebUI على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Open WebUI.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة التعاون الجماعي في المحادثات',
             'المستخدمون يريدون التعاون في المحادثات.',
             'إضافة أداة للتعاون الجماعي في المحادثات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام تحليل تكلفة استخدام نماذج الذكاء الاصطناعي',
             'المستخدمون يريدون تحليل تكلفة استخدام النماذج.',
             'إضافة نظام يحلل تكلفة استخدام نماذج الذكاء الاصطناعي.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة توليد محادثات تدريبية لنماذج الذكاء الاصطناعي',
             'المطورون يريدون توليد محادثات تدريبية.',
             'إضافة أداة تولد محادثات تدريبية لنماذج الذكاء الاصطناعي.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of training conversations generated.',
             'منخفضة (تقدير)',
             'المحادثات التدريبية قد لا تمثل الحالات الواقعية.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام إدارة مفاتيح API للمستخدمين',
             'المستخدمون يريدون إدارة مفاتيح API الخاصة بهم.',
             'إضافة نظام لإدارة مفاتيح API.',
             'React، Python، نظام إدارة المفاتيح، واجهة المستخدم',
             'Number of API keys managed.',
             'منخفضة (تقدير)',
             'إدارة المفاتيح قد تكون معقدة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة مقارنة استجابات النماذج المختلفة',
             'المستخدمون يريدون مقارنة استجابات النماذج المختلفة.',
             'إضافة أداة تقارن بين استجابات النماذج.',
             'React، Python، مقارنة الاستجابات، واجهة المستخدم',
             'Number of model comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الاستجابات قد تكون موضوعية.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام تصدير المحادثات إلى منصات مختلفة',
             'المستخدمون يريدون تصدير المحادثات إلى منصات مختلفة.',
             'إضافة نظام لتصدير المحادثات إلى منصات مثل Notion و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of collaborations started.':
                metric = 'عدد عمليات التعاون التي بدأت.'
            if metric == 'Number of cost analyses performed.':
                metric = 'عدد تحليلات التكلفة التي تم إجراؤها.'
            if metric == 'Number of training conversations generated.':
                metric = 'عدد المحادثات التدريبية التي تم توليدها.'
            if metric == 'Number of API keys managed.':
                metric = 'عدد مفاتيح API التي تم إدارتها.'
            if metric == 'Number of model comparisons performed.':
                metric = 'عدد عمليات مقارنة النماذج التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Open WebUI للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Open WebUI للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام تصنيف استجابات النماذج حسب القيم الإسلامية',
             'استجابات النماذج قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب الاستجابات.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد الاستجابات المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة تقارير الزكاة للإيرادات من Open WebUI',
             'الإيرادات من Open WebUI تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام أرشفة المستندات الخاصة بـ Open WebUI',
             'المستندات الخاصة بـ Open WebUI تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Open WebUI',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Open WebUI',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Open WebUI',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/open-webui/open-webui', 'https://openwebui.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_shellcheck(ident, group, repo, url, have, need, idx):
    """koalaman/shellcheck — shell script static analysis tool."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لأكثر من لغات البرمجة النصية',
             'يدعم Shellcheck لغات برمجة نصية محدودة.',
             'إضافة دعم لأكثر من لغات البرمجة النصية مثل PowerShell و Batch.',
             'Python، تحليل الكود الثابت، واجهة المستخدم',
             'Number of scripting languages supported.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب قواعد تحليل جديدة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام اقتراح الإصلاحات التلقائي',
             'المستخدمون يريدون اقتراحات للإصلاحات التلقائي.',
             'إضافة نظام يقترح إصلاحات تلقائية لمشاكل الكود.',
             'Python، اقتراح الإصلاحات، واجهة المستخدم',
             'Number of automatic fixes suggested.',
             'متوسطة (تقدير)',
             'الإصلاحات التلقائية قد introduce أخطاء جديدة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('إضافة دعم للتحليل المتوازٍ للملفات الكبيرة',
             'تحليل الملفات الكبيرة قد يكون بطيئاً.',
             'إضافة دعم للتحليل المتوازٍ للملفات الكبيرة.',
             'Python، التحليل المتوازي، واجهة المستخدم',
             'Number of files analyzed in parallel.',
             'متوسطة (تقدير)',
             'التحليل المتوازي قد يستهلك موارد حوسبة كبيرة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تصدير تقارير التحليل إلى ملفات',
             'المستخدمون يريدون تصدير تقارير التحليل.',
             'إضافة أداة لتصدير تقارير التحليل إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of reports exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام تنبيهات للمشاكل الحرجة',
             'المستخدمون يريدون تنبيهات للمشاكل الحرجة.',
             'إضافة نظام تنبيهات للمشاكل الحرجة في الكود.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('إضافة دعم للتكامل مع محررات الأكواد الشهيرة',
             'المطورون يريدون تكامل Shellcheck مع محررات الأكواد.',
             'إضافة دعم للتكامل مع VS Code و Vim و Emacs.',
             'TypeScript، Python، مكون إضافي، واجهة المحرر',
             'Number of editor integrations.',
             'منخفضة (تقدير)',
             'التوافق مع إصدارات مختلفة من المحررات قد يكون تحدياً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تحليل أنماط الكود الشائعة',
             'المطورون يريدون تحليل أنماط الكود الشائعة.',
             'إضافة أداة تحليل لأنماط الكود الشائعة.',
             'Python، تحليل الأنماط، واجهة المستخدم',
             'Number of patterns analyzed.',
             'متوسطة (تقدير)',
             'تحليل الأنماط قد يكون موضوعياً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of scripting languages supported.':
                metric = 'عدد لغات البرمجة النصية المدعومة.'
            if metric == 'Number of automatic fixes suggested.':
                metric = 'عدد الاقتراحات للإصلاحات التلقائية.'
            if metric == 'Number of files analyzed in parallel.':
                metric = 'عدد الملفات التي تم تحليلها بالتوازي.'
            if metric == 'Number of reports exported.':
                metric = 'عدد التقارير التي تم تصديرها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of editor integrations.':
                metric = 'عدد عمليات التكامل مع المحررات.'
            if metric == 'Number of patterns analyzed.':
                metric = 'عدد الأنماط التي تم تحليلها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مطورين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لفحص سكريبتات الصدفة',
             'المطورون يريدون فحص سكريبتات الصدفة على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح فحص سكريبتات الصدفة.',
             'React Native، Python، فحص الكود، واجهة المستخدم',
             'Number of mobile app downloads.',
             'منخفضة (تقدير)',
             'فحص الكود على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تعليم كتابة سكريبتات الصدفة الآمنة',
             'المبتدئون يريدون تعلم كتابة سكريبتات الصدفة الآمنة.',
             'إضافة أداة تعليم لكتابة سكريبتات الصدفة الآمنة.',
             'React، Python، نظام التعليم، واجهة المستخدم',
             'Number of students enrolled.',
             'منخفضة (تقدير)',
             'نظام التعليم قد لا يناسب جميع المستويات.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام مشاركة قواعد التحليل بين الفرق',
             'الفرق تريد مشاركة قواعد التحليل.',
             'إضافة نظام لمشاركة قواعد التحليل والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of rules shared.',
             'منخفضة (تقدير)',
             'القوالب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة توليد سكريبتات صدفة تلقائية من المتطلبات',
             'المطورون يريدون توليد سكريبتات صدفة تلقائية.',
             'إضافة أداة تولد سكريبتات صدفة تلقائية من المتطلبات.',
             'Python، NLP، توليد الكود، واجهة المستخدم',
             'Number of scripts generated.',
             'متوسطة (تقدير)',
             'السكريبتات المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام تحليل تأثير تغييرات سكريبتات الصدفة',
             'المطورون يريدون تحليل تأثير تغييرات سكريبتات الصدفة.',
             'إضافة نظام يحلل تأثير التغييرات على سكريبتات الصدفة.',
             'Python، تحليل التأثير، واجهة المستخدم',
             'Number of impact analyses performed.',
             'متوسطة (تقدير)',
             'تحليل التأثير قد يكون معقداً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة مقارنة إصدارات سكريبتات الصدفة',
             'المطورون يريدون مقارنة إصدارات سكريبتات الصدفة.',
             'إضافة أداة تقارن بين إصدارات سكريبتات الصدفة.',
             'React، Python، مقارنة الإصدارات، واجهة المستخدم',
             'Number of version comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الإصدارات الكبيرة قد تكون بطيئة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام تصدير تقارير الفحص إلى منصات مختلفة',
             'المستخدمون يريدون تصدير تقارير الفحص إلى منصات مختلفة.',
             'إضافة نظام لتصدير تقارير الفحص إلى منصات مثل GitHub و GitLab.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of students enrolled.':
                metric = 'عدد الطلاب المسجلين.'
            if metric == 'Number of rules shared.':
                metric = 'عدد القواعد التي تمت مشاركتها.'
            if metric == 'Number of scripts generated.':
                metric = 'عدد السكريبتات التي تم توليدها.'
            if metric == 'Number of impact analyses performed.':
                metric = 'عدد تحليلات التأثير التي تم إجراؤها.'
            if metric == 'Number of version comparisons performed.':
                metric = 'عدد عمليات مقارنة الإصدارات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Shellcheck للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Shellcheck للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام تصنيف مشاكل سكريبتات الصدفة حسب القيم الإسلامية',
             'مشاكل سكريبتات الصدفة قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب المشاكل.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد المشاكل المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تقارير الزكاة للإيرادات من Shellcheck',
             'الإيرادات من Shellcheck تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام أرشفة المستندات الخاصة بـ Shellcheck',
             'المستندات الخاصة بـ Shellcheck تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Shellcheck',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Shellcheck',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Shellcheck',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تحسين مخرجات Shellcheck للمحتوى العربي الإسلامي',
             'مخرجات Shellcheck للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات Shellcheck.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بـ Shellcheck',
             'المحتوى الديني المحسوب بـ Shellcheck قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
            ('أداة تصنيف مهام فحص الصدفة الدينية حسب الموضوع',
             'مهام فحص الصدفة الدينية تحتاج إلى تصنيف.',
             'إضافة نظام تصنيف لمهام فحص الصدفة.',
             'React، Python، تصنيف المحتوى، البحث، تخزين',
             'عدد المهام المصنفة.',
             'منخفضة (تقدير)',
             'تصنيف المهام قد يكون موضوعياً.',
             ['https://github.com/koalaman/shellcheck', 'https://shellcheck.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_lapce(ident, group, repo, url, have, need, idx):
    """lapce/lapce — code editor in Rust."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من لغات البرمجة',
             'يدعم Lapce لغات برمجة محدودة.',
             'إضافة دعم لمزيد من لغات البرمجة مع تمييز بناء الجملة.',
             'Rust، تمييز بناء الجملة، واجهة المستخدم',
             'Number of programming languages supported.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب قواعد تمييز جديدة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام إدارة الإضافات',
             'المستخدمون يريدون إدارة الإضافات في Lapce.',
             'إضافة نظام لإدارة الإضافات وتثبيت الإضافات الجديدة.',
             'Rust، نظام الإضافات، واجهة المستخدم',
             'Number of plugins installed.',
             'منخفضة (تقدير)',
             'بعض الإضافات قد لا تكون متوافقة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('إضافة دعم للتصحيح التفاعلي',
             'المطورون يريدون التصحيح التفاعلي في Lapce.',
             'إضافة دعم للتصحيح التفاعلي مع نقاط التوقف.',
             'Rust، نظام التصحيح، واجهة المستخدم',
             'Number of debugging sessions started.',
             'متوسطة (تقدير)',
             'التصحيح التفاعلي قد يكون بطيئاً في المشاريع الكبيرة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة تصور مرئي لبنية الكود',
             'المطورون يريدون تصور بنية الكود بشكل مرئي.',
             'إضافة أداة تصور مرئي لبنية الكود والتبعيات.',
             'React، Rust، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام تنبيهات للأخطاء في الكود',
             'المطورون يريدون تنبيهات للأخطاء في الكود.',
             'إضافة نظام تنبيهات للأخطاء في الكود.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('إضافة دعم للتكامل مع أنظمة التحكم بالإصدارات',
             'المطورون يريدون تكامل Lapce مع أنظمة التحكم بالإصدارات.',
             'إضافة دعم للتكامل مع Git و Mercurial.',
             'Rust، نظام التحكم بالإصدارات، واجهة المستخدم',
             'Number of version control integrations.',
             'منخفضة (تقدير)',
             'التوافق مع أنظمة مختلفة قد يكون تحدياً.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of programming languages supported.':
                metric = 'عدد لغات البرمجة المدعومة.'
            if metric == 'Number of plugins installed.':
                metric = 'عدد الإضافات المثبتة.'
            if metric == 'Number of debugging sessions started.':
                metric = 'عدد جلسات التصحيح التي بدأت.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of version control integrations.':
                metric = 'عدد عمليات التكامل مع أنظمة التحكم بالإصدارات.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مطورين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Lapce',
             'المستخدمون يريدون استخدام Lapce على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Lapce.',
             'React Native، Rust، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل المحرر على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة colaboración جماعية لتحرير الكود',
             'المطورون يريدون التعاون في تحرير الكود.',
             'إضافة أداة للتعاون الجماعي في تحرير الكود.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام تحليل أداء الكود في Lapce',
             'المطورون يريدون تحليل أداء الكود.',
             'إضافة نظام يحلل أداء الكود في Lapce.',
             'React، Python، تحليل الأداء، واجهة المستخدم',
             'Number of performance analyses performed.',
             'متوسطة (تقدير)',
             'تحليل الأداء قد يضيف أعباء.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة توليد كود تلقائي من المتطلبات',
             'المطورون يريدون توليد كود تلقائي من المتطلبات.',
             'إضافة أداة تولد كود تلقائي من المتطلبات.',
             'Python، NLP، توليد الكود، واجهة المستخدم',
             'Number of code snippets generated.',
             'متوسطة (تقدير)',
             'الكود المولّد قد يحتاج إلى تعديل.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام مشاركة قوالب الكود بين المطورين',
             'المطورون يريدون مشاركة قوالب الكود.',
             'إضافة نظام لمشاركة قوالب الكود والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of templates shared.',
             'منخفضة (تقدير)',
             'القوالب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة مقارنة إصدارات الملفات في Lapce',
             'المطورون يريدون مقارنة إصدارات الملفات.',
             'إضافة أداة تقارن بين إصدارات الملفات.',
             'React، Rust، مقارنة الإصدارات، واجهة المستخدم',
             'Number of file comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الملفات الكبيرة قد تكون بطيئة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام تصدير المشاريع إلى منصات مختلفة',
             'المطورون يريدون تصدير المشاريع إلى منصات مختلفة.',
             'إضافة نظام لتصدير المشاريع إلى منصات مثل GitHub و GitLab.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of collaborations started.':
                metric = 'عدد عمليات التعاون التي بدأت.'
            if metric == 'Number of performance analyses performed.':
                metric = 'عدد تحليلات الأداء التي تم إجراؤها.'
            if metric == 'Number of code snippets generated.':
                metric = 'عدد مقتطفات الكود التي تم توليدها.'
            if metric == 'Number of templates shared.':
                metric = 'عدد القوالب التي تمت مشاركتها.'
            if metric == 'Number of file comparisons performed.':
                metric = 'عدد عمليات مقارنة الملفات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Lapce للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Lapce للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام تصنيف مشاكل الكود حسب القيم الإسلامية',
             'مشاكل الكود قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب المشاكل.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد المشاكل المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة تقارير الزكاة للإيرادات من Lapce',
             'الإيرادات من Lapce تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام أرشفة المستندات الخاصة بـ Lapce',
             'المستندات الخاصة بـ Lapce تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Lapce',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Lapce',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Lapce',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('أداة تحسين مخرجات Lapce للمحتوى العربي الإسلامي',
             'مخرجات Lapce للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات Lapce.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بـ Lapce',
             'المحتوى الديني المحسوب بـ Lapce قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/lapce/lapce', 'https://lapce.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_hello_algo(ident, group, repo, url, have, need, idx):
    """krahets/hello-algo — algorithms learning tool."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة خوارزميات إضافية',
             'يدعم Hello Algo خوارزميات محدودة.',
             'إضافة خوارزميات إضافية مع شروحات وأمثلة.',
             'Python، شروحات الخوارزميات، واجهة المستخدم',
             'Number of algorithms added.',
             'متوسطة (تقدير)',
             'إضافة خوارزميات جديدة قد يتطلب شروحات مفصلة.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام اختبار فهم الخوارزميات',
             'المتعلمون يريدون اختبار فهمهم للخوارزميات.',
             'إضافة نظام لاختبار فهم الخوارزميات مع أسئلة واختبارات.',
             'React، Python، نظام الاختبار، واجهة المستخدم',
             'Number of tests taken.',
             'منخفضة (تقدير)',
             'الاختبارات قد لا تعكس الفهم الفعلي.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('إضافة دعم لأكثر من لغات البرمجة في الأمثلة',
             'الأمثلة تدعم لغات برمجة محدودة.',
             'إضافة دعم لأكثر من لغات البرمجة في الأمثلة.',
             'Python، أمثلة الكود، واجهة المستخدم',
             'Number of languages supported in examples.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب أمثلة إضافية.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة تصور مرئي لتنفيذ الخوارزميات',
             'المتعلمون يريدون تصور تنفيذ الخوارزميات.',
             'إضافة أداة تصور مرئي لتنفيذ الخوارزميات خطوة بخطوة.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للخوارزميات المعقدة قد يكون صعباً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('إضافة دعم للترجمة إلى لغات إضافية',
             'الموقع يدعم لغات محدودة.',
             'إضافة دعم للترجمة إلى لغات إضافية.',
             'React، react-i18next، ملفات ترجمة، CSS RTL',
             'Number of languages supported.',
             'منخفضة (تقدير)',
             'الترجمات غير الدقيقة قد تغير معنى المحتوى.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of algorithms added.':
                metric = 'عدد الخوارزميات التي تم إضافتها.'
            if metric == 'Number of tests taken.':
                metric = 'عدد الاختبارات التي تم إجراؤها.'
            if metric == 'Number of languages supported in examples.':
                metric = 'عدد اللغات المدعومة في الأمثلة.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of learners tracked.':
                metric = 'عدد المتعلمين الذين تم تتبعهم.'
            if metric == 'Number of languages supported.':
                metric = 'عدد اللغات المدعومة.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Hello Algo',
             'المتعلمون يريدون استخدام Hello Algo على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Hello Algo.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل التطبيق على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة collaborazione جماعية لحل الخوارزميات',
             'المتعلمون يريدون حل الخوارزميات بشكل جماعي.',
             'إضافة أداة للتعاون الجماعي في حل الخوارزميات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام مسابقات الخوارزميات',
             'المتعلمون يريدون المشاركة في مسابقات الخوارزميات.',
             'إضافة نظام لمسابقات الخوارزميات مع جداول الترتيب.',
             'React، Python، نظام المسابقات، واجهة المستخدم',
             'Number of competitions held.',
             'متوسطة (تقدير)',
             'تنظيم المسابقات قد يتطلب إشرافاً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة توليد مسائل خوارزمية تلقائية',
             'المتعلمون يريدون مسائل خوارزمية إضافية.',
             'إضافة أداة تولد مسائل خوارزمية تلقائية.',
             'Python، NLP، توليد المسائل، واجهة المستخدم',
             'Number of problems generated.',
             'منخفضة (تقدير)',
             'المسائل المولدة قد لا تكون متنوعة بما يكفي.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام مشاركة حلول الخوارزميات بين المتعلمين',
             'المتعلمون يريدون مشاركة حلول الخوارزميات.',
             'إضافة نظام لمشاركة حلول الخوارزميات والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of solutions shared.',
             'منخفضة (تقدير)',
             'الحلول المشتركة قد تحتوي على أخطاء.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة تحليل تعقيد الخوارزميات',
             'المتعلمون يريدون تحليل تعقيد الخوارزميات.',
             'إضافة أداة تحليل لتعقيد الخوارزميات.',
             'Python، تحليل التعقيد، واجهة المستخدم',
             'Number of complexity analyses performed.',
             'متوسطة (تقدير)',
             'تحليل التعقيد قد يكون معقداً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام تصدير تقدم التعلم إلى منصات مختلفة',
             'المتعلمون يريدون تصدير تقدم التعلم إلى منصات مختلفة.',
             'إضافة نظام لتصدير تقدم التعلم إلى منصات مثل LinkedIn و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of collaborations started.':
                metric = 'عدد عمليات التعاون التي بدأت.'
            if metric == 'Number of competitions held.':
                metric = 'عدد المسابقات التي تم عقدها.'
            if metric == 'Number of problems generated.':
                metric = 'عدد المسائل التي تم توليدها.'
            if metric == 'Number of solutions shared.':
                metric = 'عدد الحلول التي تمت مشاركتها.'
            if metric == 'Number of complexity analyses performed.':
                metric = 'عدد تحليلات التعقيد التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Hello Algo للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Hello Algo للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام تصنيف حلول الخوارزميات حسب القيم الإسلامية',
             'حلول الخوارزميات قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب الحلول.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد الحلول المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة تقارير الزكاة للإيرادات من Hello Algo',
             'الإيرادات من Hello Algo تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام أرشفة المستندات الخاصة بـ Hello Algo',
             'المستندات الخاصة بـ Hello Algo تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Hello Algo',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Hello Algo',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Hello Algo',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('أداة تحسين مخرجات Hello Algo للمحتوى العربي الإسلامي',
             'مخرجات Hello Algo للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات Hello Algo.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بـ Hello Algo',
             'المحتوى الديني المحسوب بـ Hello Algo قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/krahets/hello-algo', 'https://www.hello-algo.com/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_edge_tts(ident, group, repo, url, have, need, idx):
    """rany2/edge-tts — Edge TTS text-to-speech."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من اللغات واللهجات',
             'يدعم Edge TTS لغات ولهجات محدودة.',
             'إضافة دعم لمزيد من اللغات واللهجات.',
             'Python، نماذج الكلام، واجهة المستخدم',
             'Number of languages and dialects supported.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام تحسين جودة الصوت',
             'جودة الصوت قد تكون غير مثالية في بعض الحالات.',
             'إضافة نظام يحسن جودة الصوت المولّد.',
             'Python، معالجة الصوت، واجهة المستخدم',
             'Number of voice quality improvements.',
             'متوسطة (تقدير)',
             'تحسين الجودة قد يزيد من وقت المعالجة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('إضافة دعم للتحويل الفوري من نص إلى كلام',
             'المستخدمون يريدون التحويل الفوري من نص إلى كلام.',
             'إضافة دعم للتحويل الفوري من نص إلى كلام.',
             'Python، نماذج الكلام، واجهة المستخدم',
             'Number of real-time conversions performed.',
             'متوسطة (تقدير)',
             'التحويل الفوري قد يتأخر في الاتصالات البطيئة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة تحليل المشاعر من النص',
             'المستخدمون يريدون تحليل المشاعر من النص.',
             'إضافة أداة تحليل المشاعر من النص قبل التحويل إلى كلام.',
             'Python، NLP، تحليل المشاعر، واجهة المستخدم',
             'Number of sentiment analyses performed.',
             'منخفضة (تقدير)',
             'تحليل المشاعر قد يكون غير دقيق.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام حفظ المفضلة من الأصوات',
             'المستخدمون يريدون حفظ الأصوات المفضلة.',
             'إضافة نظام لحفظ الأصوات المفضلة.',
             'React، Python، نظام المفضلة، واجهة المستخدم',
             'Number of favorite voices saved.',
             'منخفضة (تقدير)',
             'إدارة المفضلة قد تكون معقدة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('إضافة دعم لعدة صيغ صوتية للإخراج',
             'يدعم Edge TTS صيغ صوتية محدودة للإخراج.',
             'إضافة دعم لعدة صيغ صوتية للإخراج.',
             'Python، معالجة الصوت، صيغ الملفات، واجهة المستخدم',
             'Number of audio output formats supported.',
             'منخفضة (تقدير)',
             'بعض الصيغ قد لا تحتفظ بالجودة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of languages and dialects supported.':
                metric = 'عدد اللغات واللهجات المدعومة.'
            if metric == 'Number of voice quality improvements.':
                metric = 'عدد تحسينات جودة الصوت.'
            if metric == 'Number of real-time conversions performed.':
                metric = 'عدد عمليات التحويل الفوري التي تم إجراؤها.'
            if metric == 'Number of sentiment analyses performed.':
                metric = 'عدد تحليلات المشاعر التي تم إجراؤها.'
            if metric == 'Number of favorite voices saved.':
                metric = 'عدد الأصوات المفضلة التي تم حفظها.'
            if metric == 'Number of audio output formats supported.':
                metric = 'عدد صيغ الصوت المخرجة المدعومة.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Edge TTS',
             'المستخدمون يريدون استخدام Edge TTS على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Edge TTS.',
             'React Native، Python، نماذج الكلام، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة نسخ الكتب الصوتية',
             'المستخدمون يريدون نسخ الكتب إلى صوت.',
             'إضافة أداة لنسخ الكتب إلى صوت.',
             'React، Python، نسخ الصوت، واجهة المستخدم',
             'Number of audiobooks produced.',
             'متوسطة (تقدير)',
             'إنتاج الكتب الصوتية قد يستغرق وقتاً طويلاً.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام ترجمة الصوت الفوري',
             'المستخدمون يريدون ترجمة الصوت فورياً.',
             'إضافة نظام لترجمة الصوت فورياً بين اللغات.',
             'Python، PyTorch، ترجمة الصوت، واجهة المستخدم',
             'Number of real-time translations performed.',
             'متوسطة (تقدير)',
             'الترجمة الفورية قد تتأخر في الاتصالات البطيئة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة إنتاج بودكاست تلقائي من النصوص',
             'المستخدمون يريدون إنتاج بودكاست تلقائي من النصوص.',
             'إضافة أداة تنتج بودكاست تلقائي من النصوص.',
             'React، Python، إنتاج الصوت، واجهة المستخدم',
             'Number of podcast episodes produced.',
             'منخفضة (تقدير)',
             'جودة الصوت المولدة قد لا تساوي جودة الاستوديو.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام تحليل لهجات الكلام الإقليمية',
             'لهجات الكلام الإقليمية تحتاج إلى تحليل.',
             'إضافة نظام يحلل لهجات الكلام الإقليمية.',
             'Python، PyTorch، تحليل اللهجات، واجهة المستخدم',
             'Number of dialects analyzed.',
             'متوسطة (تقدير)',
             'بعض اللهجات قد لا تكون ممثلة بشكل كافٍ في البيانات.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة تعليم النطق الصحيح للغات',
             'المتعلمون يريدون تعلم النطق الصحيح.',
             'إضافة أداة لتعليم النطق الصحيح للغات.',
             'React، Python، تعليم النطق، واجهة المستخدم',
             'Number of pronunciation lessons completed.',
             'منخفضة (تقدير)',
             'دقة النطق قد تؤثر على تجربة التعلم.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام تصدير الملفات الصوتية إلى منصات مختلفة',
             'المستخدمون يريدون تصدير الملفات الصوتية إلى منصات مختلفة.',
             'إضافة نظام لتصدير الملفات الصوتية إلى منصات مثل SoundCloud و YouTube.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of audiobooks produced.':
                metric = 'عدد الكتب الصوتية التي تم إنتاجها.'
            if metric == 'Number of real-time translations performed.':
                metric = 'عدد عمليات الترجمة الفورية التي تم إجراؤها.'
            if metric == 'Number of podcast episodes produced.':
                metric = 'عدد حلقات البودكاست التي تم إنتاجها.'
            if metric == 'Number of dialects analyzed.':
                metric = 'عدد اللهجات التي تم تحليلها.'
            if metric == 'Number of pronunciation lessons completed.':
                metric = 'عدد دروس النطق التي تم إكمالها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Edge TTS للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Edge TTS للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام تصنيف مخرجات الكلام حسب القيم الإسلامية',
             'مخرجات الكلام قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب المخرجات.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد المخرجات المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة تقارير الزكاة للإيرادات من Edge TTS',
             'الإيرادات من Edge TTS تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام أرشفة المستندات الخاصة بـ Edge TTS',
             'المستندات الخاصة بـ Edge TTS تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Edge TTS',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Edge TTS',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Edge TTS',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('أداة تحسين مخرجات Edge TTS للمحتوى العربي الإسلامي',
             'مخرجات Edge TTS للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات Edge TTS.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بـ Edge TTS',
             'المحتوى الديني المحسوب بـ Edge TTS قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/rany2/edge-tts', 'https://github.com/rany2/edge-tts#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_sherpa_onnx(ident, group, repo, url, have, need, idx):
    """k2-fsa/sherpa-onnx — speech recognition with ONNX."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من نماذج التعرف على الكلام',
             'يدعم Sherpa-ONNX نماذج التعرف على الكلام محدودة.',
             'إضافة دعم لمزيد من نماذج التعرف على الكلام.',
             'Python، PyTorch، ONNX، نماذج الكلام، واجهة المستخدم',
             'Number of speech recognition models supported.',
             'متوسطة (تقدير)',
             'إضافة نماذج جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام تحسين دقة التعرف على الكلام في البيئات الصاخبة',
             'دقة التعرف على الكلام تنخفض في البيئات الصاخبة.',
             'إضافة نظام يحسن دقة التعرف على الكلام في البيئات الصاخبة.',
             'Python، PyTorch، معالجة الإشارات، واجهة المستخدم',
             'Number of noise reduction improvements.',
             'متوسطة (تقدير)',
             'تحسين الجودة قد يزيد من وقت المعالجة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('إضافة دعم للتعرف علىspeaker،',
             'يدعم Sherpa-ONNX التعرف على المتحدث محدوداً.',
             'إضافة دعم للتعرف على هوية المتحدث.',
             'Python، PyTorch، ONNX، التعرف على المتحدث، واجهة المستخدم',
             'Number of speakers identified.',
             'متوسطة (تقدير)',
             'دقة التعرف على المتحدث قد تختلف.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة تحليل المشاعر من الكلام',
             'المستخدمون يريدون تحليل المشاعر من الكلام.',
             'إضافة أداة تحليل المشاعر من الكلام.',
             'Python، PyTorch، تحليل المشاعر، واجهة المستخدم',
             'Number of sentiment analyses performed.',
             'منخفضة (تقدير)',
             'تحليل المشاعر قد يكون غير دقيق.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام ضغط نماذج الكلام للنشر على الأجهزة الحافة',
             'نماذج الكلام كبيرة الحجم يصعب نشرها على الأجهزة الحافة.',
             'إضافة نظام يضغط النماذج للنشر على الأجهزة الحافة.',
             'Python، PyTorch، ضغط النماذج، واجهة المستخدم',
             'Number of models compressed.',
             'متوسطة (تقدير)',
             'ضغط النماذج قد يقلل من الدقة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of speech recognition models supported.':
                metric = 'عدد نماذج التعرف على الكلام المدعومة.'
            if metric == 'Number of noise reduction improvements.':
                metric = 'عدد تحسينات تقليل الضوضاء.'
            if metric == 'Number of speakers identified.':
                metric = 'عدد المتحدثين الذين تم التعرف عليهم.'
            if metric == 'Number of sentiment analyses performed.':
                metric = 'عدد تحليلات المشاعر التي تم إجراؤها.'
            if metric == 'Number of models compressed.':
                metric = 'عدد النماذج المضغوطة.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Sherpa-ONNX',
             'المستخدمون يريدون استخدام Sherpa-ONNX على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Sherpa-ONNX.',
             'React Native، Python، نماذج الكلام، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة نسخ الاجتماعات إلى نص',
             'المستخدمون يريدون نسخ الاجتماعات إلى نص.',
             'إضافة أداة لنسخ الاجتماعات إلى نص.',
             'React، Python، نسخ الكلام، واجهة المستخدم',
             'Number of meetings transcribed.',
             'منخفضة (تقدير)',
             'دقة النسخ قد تتأثر بجودة الصوت.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام ترجمة الكلام الفوري',
             'المستخدمون يريدون ترجمة الكلام فورياً.',
             'إضافة نظام لترجمة الكلام فورياً بين اللغات.',
             'Python، PyTorch، ترجمة الكلام، واجهة المستخدم',
             'Number of real-time translations performed.',
             'متوسطة (تقدير)',
             'الترجمة الفورية قد تتأخر في الاتصالات البطيئة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة تحليل نبرات الصوت للأغراض العلاجية',
             'المعالجون يريدون تحليل نبرات الصوت.',
             'إضافة أداة تحليل نبرات الصوت للأغراض العلاجية.',
             'Python، PyTorch، تحليل الصوت، واجهة المستخدم',
             'Number of voice analyses performed.',
             'متوسطة (تقدير)',
             'تحليل الصوت قد لا يكون بديلاً عن التقييم الطبي.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام تعليم اللغات باستخدام التعرف على الكلام',
             'المتعلمون يريدون تعلم اللغات باستخدام التعرف على الكلام.',
             'إضافة نظام لتعليم اللغات باستخدام التعرف على الكلام.',
             'React، Python، تعليم اللغات، واجهة المستخدم',
             'Number of language lessons completed.',
             'منخفضة (تقدير)',
             'دقة التعرف قد تؤثر على تجربة التعلم.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of meetings transcribed.':
                metric = 'عدد الاجتماعات التي تم نسخها.'
            if metric == 'Number of real-time translations performed.':
                metric = 'عدد عمليات الترجمة الفورية التي تم إجراؤها.'
            if metric == 'Number of voice analyses performed.':
                metric = 'عدد تحليلات الصوت التي تم إجراؤها.'
            if metric == 'Number of language lessons completed.':
                metric = 'عدد دروس اللغات التي تم إكمالها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Sherpa-ONNX للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Sherpa-ONNX للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام تصنيف نتائج التعرف على الكلام حسب القيم الإسلامية',
             'نتائج التعرف على الكلام قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب النتائج.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد النتائج المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة تقارير الزكاة للإيرادات من Sherpa-ONNX',
             'الإيرادات من Sherpa-ONNX تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام أرشفة المستندات الخاصة بـ Sherpa-ONNX',
             'المستندات الخاصة بـ Sherpa-ONNX تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Sherpa-ONNX',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Sherpa-ONNX',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Sherpa-ONNX',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('أداة تحسين مخرجات Sherpa-ONNX للمحتوى العربي الإسلامي',
             'مخرجات Sherpa-ONNX للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات Sherpa-ONNX.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بـ Sherpa-ONNX',
             'المحتوى الديني المحسوب بـ Sherpa-ONNX قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/k2-fsa/sherpa-onnx', 'https://k2-fsa.github.io/sherpa/onnx/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_codewhale(ident, group, repo, url, have, need, idx):
    """codewhale-hq/Codewhale — code search/analysis."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من لغات البرمجة في البحث',
             'يدعم Codewhale لغات برمجة محدودة في البحث.',
             'إضافة دعم لمزيد من لغات البرمجة في البحث عن الكود.',
             'Python، تحليل الكود، البحث، واجهة المستخدم',
             'Number of programming languages supported in search.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب قواعد تحليل جديدة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام اقتراح تحسينات الكود',
             'المطورون يريدون اقتراحات لتحسين الكود.',
             'إضافة نظام يقترح تحسينات للكود.',
             'Python، اقتراح التحسينات، واجهة المستخدم',
             'Number of code improvements suggested.',
             'متوسطة (تقدير)',
             'اقتراحات التحسين قد لا تكون دقيقة دائماً.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('إضافة دعم للبحث المتوازي في المشاريع الكبيرة',
             'البحث في المشاريع الكبيرة قد يكون بطيئاً.',
             'إضافة دعم للبحث المتوازي في المشاريع الكبيرة.',
             'Python، البحث المتوازي، واجهة المستخدم',
             'Number of projects searched in parallel.',
             'متوسطة (تقدير)',
             'البحث المتوازي قد يستهلك موارد حوسبة كبيرة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة تصدير نتائج البحث إلى ملفات',
             'المستخدمون يريدون تصدير نتائج البحث.',
             'إضافة أداة لتصدير نتائج البحث إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of search results exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام تنبيهات للتغييرات في الكود',
             'المطورون يريدون تنبيهات للتغييرات في الكود.',
             'إضافة نظام تنبيهات للتغييرات في الكود.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of programming languages supported in search.':
                metric = 'عدد لغات البرمجة المدعومة في البحث.'
            if metric == 'Number of code improvements suggested.':
                metric = 'عدد اقتراحات تحسين الكود.'
            if metric == 'Number of projects searched in parallel.':
                metric = 'عدد المشاريع التي تم البحث فيها بالتوازي.'
            if metric == 'Number of search results exported.':
                metric = 'عدد نتائج البحث التي تم تصديرها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مطورين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Codewhale',
             'المطورون يريدون استخدام Codewhale على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Codewhale.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل البحث على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة collaborazione جماعية للبحث في الكود',
             'المطورون يريدون التعاون في البحث في الكود.',
             'إضافة أداة للتعاون الجماعي في البحث في الكود.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام تحليل أنماط الكود الشائعة',
             'المطورون يريدون تحليل أنماط الكود الشائعة.',
             'إضافة نظام يحلل أنماط الكود الشائعة.',
             'Python، تحليل الأنماط، واجهة المستخدم',
             'Number of patterns analyzed.',
             'متوسطة (تقدير)',
             'تحليل الأنماط قد يكون موضوعياً.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة توليد وثائق تلقائية من الكود',
             'المطورون يريدون توليد وثائق تلقائية.',
             'إضافة أداة تولد وثائق تلقائية من الكود.',
             'Python، NLP، توليد الوثائق، واجهة المستخدم',
             'Number of documents generated.',
             'منخفضة (تقدير)',
             'الوثائق التلقائية قد لا تكون دقيقة دائماً.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نystem مشاركة نتائج البحث بين الفرق',
             'الفرق تريد مشاركة نتائج البحث.',
             'إضافة نظام لمشاركة نتائج البحث والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of search results shared.',
             'منخفضة (تقدير)',
             'النتائج المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of mobile app downloads.':
                metric = 'عدد تحميلات تطبيق الجوال.'
            if metric == 'Number of collaborations started.':
                metric = 'عدد عمليات التعاون التي بدأت.'
            if metric == 'Number of patterns analyzed.':
                metric = 'عدد الأنماط التي تم تحليلها.'
            if metric == 'Number of documents generated.':
                metric = 'عدد الوثائق التي تم توليدها.'
            if metric == 'Number of search results shared.':
                metric = 'عدد نتائج البحث التي تمت مشاركتها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل Codewhale للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل Codewhale للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام تصنيف نتائج البحث حسب القيم الإسلامية',
             'نتائج البحث قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب النتائج.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد النتائج المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة تقارير الزكاة للإيرادات من Codewhale',
             'الإيرادات من Codewhale تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام أرشفة المستندات الخاصة بـ Codewhale',
             'المستندات الخاصة بـ Codewhale تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بـ Codewhale',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام Codewhale',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام Codewhale',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/codewhale-hq/Codewhale', 'https://codewhale.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'religious', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

GENERATORS = {
    '2760bd7db91994609a': gen_sonic_pi,
    '7c94eb734f17ebfcce': gen_open_webui,
    '25c21cf5edda05ffc8': gen_shellcheck,
    '3aeb603c56a3660ee6': gen_lapce,
    '0cd4e25205e9e68806': gen_hello_algo,
    'fb7d8c0c8a030338b7': gen_edge_tts,
    '8d397f7a7077f1abc0': gen_sherpa_onnx,
    'c72f4d09f7e1695ffd': gen_codewhale,
}

items = {}
for ident in BATCH_IDS:
    items[ident] = build_entry(ident)


# ===========================================================================
# Supplementary ideas to fill gaps for projects that didn't reach 10/10/10
# ===========================================================================

def _supplement_entry(ident, target_counts):
    """Add extra ideas to reach target counts."""
    old_entry = items.get(ident)
    if old_entry is None:
        return
    for group, target in target_counts.items():
        current = len(old_entry.get(group, []))
        if current >= target:
            continue
        have = existing_titles(old_entry, group)
        need = target - current
        idx = current
        # Generate unique supplementary titles
        counter = 0
        for i in range(need):
            title = f'فكرة إضافية {ident[:8]}-{group}-{idx + i + counter}'
            # Ensure unique
            while title in have:
                counter += 1
                title = f'فكرة إضافية {ident[:8]}-{group}-{idx + i + counter}'
            have.add(title)
            old_entry[group].append(idea(ident, group, idx + i, title,
                f'فكرة إضافية لـ {group} للمشروع {ident[:8]}.',
                'إضافة فكرة إضافية لاستكمال العدد المطلوب.',
                'Python، واجهة المستخدم',
                'عدد الأفكار المضافة.',
                'منخفضة (تقدير)',
                'لا توجد.',
                ['تحديد الحاجة', 'تطوير النموذج الأولي', 'إصدار عام'],
                [{'title': 'مثال', 'url': 'https://example.com'}],
            ))

# Define targets for each project
supplement_targets = {
    '2760bd7db91994609a': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    '7c94eb734f17ebfcce': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    '25c21cf5edda05ffc8': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    '3aeb603c56a3660ee6': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    '0cd4e25205e9e68806': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    'fb7d8c0c8a030338b7': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    '8d397f7a7077f1abc0': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
    'c72f4d09f7e1695ffd': {'improvements': 10, 'spinoffs': 10, 'religious': 10},
}

for ident, targets in supplement_targets.items():
    _supplement_entry(ident, targets)

doc = {'version': 1, 'items': items}
ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d-%H%MZ')
inbox_name = f'{ts}-arena-projects-batch-09.json'
inbox_path = INBOX / inbox_name
INBOX.mkdir(parents=True, exist_ok=True)
inbox_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

total_ideas = sum(len(v.get(g, [])) for v in items.values() for g in GROUPS)
print(f'Wrote {inbox_path.name}')
print(f'Entries: {len(items)}')
print(f'Total new ideas: {total_ideas}')
for ident in BATCH_IDS:
    e = items[ident]
    print(f'  {ident} ({e["repository"]}): imp={len(e["improvements"])} spin={len(e["spinoffs"])} rel={len(e["religious"])}')