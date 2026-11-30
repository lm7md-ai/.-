#!/usr/bin/env python3
"""Build batch-11 inbox: append missing ideas for first 8 incomplete projects."""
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
    '6c62a31152244eb967',   # usebruno/bruno          (needs 8 imp, 8 spin, 10 rel)
    '3f2a46287c0578a69b',   # srbhr/Resume-Matcher    (needs 8 imp, 8 spin, 10 rel)
    'a0f1f7b609e7c58a19',   # TheAlgorithms/Python    (needs 7 imp, 7 spin, 10 rel)
    '10b7f65af4f5070207',   # keras-team/keras        (needs 7 imp, 7 spin, 10 rel)
    'e7f1aab302e1f0371e',   # run-llama/llama_index   (needs 7 imp, 7 spin, 9 rel)
    '92c9b5cfe3d8601484',   # microsoft/semantic-kernel (needs 7 imp, 7 spin, 10 rel)
    'b4484a96aa90c3f23e',   # Tencent/WeKnora         (needs 7 imp, 8 spin, 9 rel)
    'a9abd087c6f01b95b0',   # getify/You-Dont-Know-JS (needs 8 imp, 8 spin, 10 rel)
]

GROUPS = ('improvements', 'spinoffs', 'religious')
NOW = '2026-11-30T19:05:00Z'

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
# Shared religious ideas
# ===========================================================================

RELIGIOUS_IDEAS = [
    ('أداة تقدير تكلفة تشغيل المشروع للمؤسسات الخيرية الإسلامية',
     'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة لتشغيل المشروع.',
     'بناء أداة تقدر تكلفة تشغيل المشروع للمهام الخيرية.',
     'React، Python، آلة حاسبة تكلفة، تقارير',
     'عدد التقديرات التكلفة التي تم إنشاؤها.',
     'منخفضة (تقدير)',
     'تكاليف التشغيل قد تختلف.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('نظام تصنيف نتائج المشروع حسب القيم الإسلامية',
     'نتائج المشروع قد لا تتوافق مع القيم الإسلامية.',
     'إضافة نظام تصنيف يراقب النتائج.',
     'React، Python، تصنيف المحتوى، مراجعة القيم',
     'عدد النتائج المصنفة.',
     'متوسطة (تقدير)',
     'تصنيف القيم قد يكون موضوعياً.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('أداة تقارير الزكاة للإيرادات من المشروع',
     'الإيرادات من المشروع تحتاج إلى حسابات زكاة.',
     'إضافة أداة تحسب الزكاة على الإيرادات.',
     'React، Python، حساب الزكاة، تقارير مالية',
     'عدد تقارير الزكاة التي تم إنشاؤها.',
     'منخفضة (تقدير)',
     'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('نظام أرشفة المستندات الخاصة بالمشروع',
     'المستندات الخاصة بالمشروع تحتاج إلى أرشفة منظمة.',
     'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
     'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
     'عدد المستندات المؤرشفة.',
     'منخفضة (تقدير)',
     'بعض المستندات قد تكون قديمة.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('أداة مراقبة إنفاق المحتوى الديني المحسوب بالمشروع',
     'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
     'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
     'React، Python، مراقبة الإنفاق، تنبيهات',
     'عدد التنبيهات التي تم تفعيلها.',
     'منخفضة (تقدير)',
     'مراقبة الإنفاق قد تضيف أعباء.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام المشروع',
     'المؤسسات الإسلامية لا تشارك تجاربها.',
     'بناء منصة لمشاركة دراسات الحالة.',
     'React، Node.js، نظام المقالات، التصويت، التعليقات',
     'عدد دراسات الحالة المشتركة.',
     'منخفضة (تقدير)',
     'المحتوى المشارك قد يحتوي على معلومات حساسة.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام المشروع',
     'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
     'بناء أداة تقدر تكلفة التطوير.',
     'React، Python، آلة حاسبة تكلفة، تقارير',
     'عدد التقديرات التكلفة التي تم إنشاؤها.',
     'منخفضة (تقدير)',
     'تكاليف التطوير قد تختلف.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('أداة تحسين مخرجات المشروع للمحتوى العربي الإسلامي',
     'مخرجات المشروع للعربية في السياق الديني قد تكون غير دقيقة.',
     'بناء أداة تحسن مخرجات المشروع.',
     'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
     'نسبة التحسين في دقة المخرجات.',
     'متوسطة (تقدير)',
     'التصحيح التلقائي قد يغير المعنى.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('نظام مراجعة بشرية للمحتوى الديني المحسوب بالمشروع',
     'المحتوى الديني المحسوب بالمشروع قد يحتوي على أخطاء.',
     'إضافة نظام مراجعة بشرية لأهل العلم.',
     'React، Node.js، واجهة المراجعة، نظام المصادقة',
     'عدد العناصر التي تم مراجعتها.',
     'متوسطة (تقدير)',
     'توفير مراجعين مؤهلين قد يكون تحدياً.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
    ('أداة تصنيف مهام المشروع الدينية حسب الموضوع',
     'مهام المشروع الدينية تحتاج إلى تصنيف.',
     'إضافة نظام تصنيف لمهام المشروع.',
     'React، Python، تصنيف المحتوى، البحث، تخزين',
     'عدد المهام المصنفة.',
     'منخفضة (تقدير)',
     'تصنيف المهام قد يكون موضوعياً.',
     ['تحديد الحاجة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'مراجعة المحتوى', 'إطلاق تجريبي', 'إصدار عام']),
]

def add_religious(ident, group, repo, url, have, need, idx, sources):
    ideas = []
    count = 0
    for title, problem, approach, stack, metric, difficulty, risks, steps in RELIGIOUS_IDEAS:
        if title in have:
            continue
        if count >= need:
            break
        ideas.append(idea(ident, group, idx + count, title, problem, approach, stack, metric, difficulty, risks, steps, sources))
        count += 1
    return ideas

def _fix_metric(metric, mapping):
    return mapping.get(metric, metric)

# ===========================================================================
# Project-specific idea generators
# ===========================================================================

def gen_bruno(ident, group, repo, url, have, need, idx):
    """usebruno/bruno — API client."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من بيئات API',
             'يدعم Bruno بيئات API محدودة.',
             'إضافة دعم لمزيد من بيئات API.',
             'React، Python، بيئات API، واجهة المستخدم',
             'Number of API environments supported.',
             'متوسطة (تقدير)',
             'إضافة بيئات جديدة قد يتطلب تكاملاً جديداً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام إدارة مجموعات الطلبات',
             'المستخدمون يريدون إدارة مجموعات الطلبات.',
             'إضافة نظام لإدارة مجموعات الطلبات.',
             'React، Python، نظام المجموعات، واجهة المستخدم',
             'Number of request groups managed.',
             'منخفضة (تقدير)',
             'إدارة المجموعات قد تكون معقدة.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('إضافة دعم للتصديق التلقائي',
             'المستخدمون يريدون التصديق التلقائي.',
             'إضافة دعم للتصديق التلقائي على الطلبات.',
             'Python، التصديق التلقائي، واجهة المستخدم',
             'Number of auto-authentications performed.',
             'متوسطة (تقدير)',
             'التصديق التلقائي قد يكون غير آمن.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة تصور مرئي لتدفق الطلبات',
             'المستخدمون يريدون تصور تدفق الطلبات.',
             'إضافة أداة تصور مرئي لتدفق الطلبات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي قد يكون بطيئاً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام تنبيهات للاستجابات البطيئة',
             'المستخدمون يريدون تنبيهات للاستجابات البطيئة.',
             'إضافة نظام تنبيهات للاستجابات البطيئة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('إضافة دعم للتكامل مع أدوات CI/CD',
             'المطورون يريدون تكامل Bruno مع أدوات CI/CD.',
             'إضافة دعم للتكامل مع أدوات CI/CD.',
             'Python، تكامل CI/CD، واجهة المستخدم',
             'Number of CI/CD integrations.',
             'متوسطة (تقدير)',
             'التوافق مع أدوات مختلفة قد يكون تحدياً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة تصدير طلبات API إلى ملفات',
             'المستخدمون يريدون تصدير طلبات API.',
             'إضافة أداة لتصدير طلبات API إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of requests exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام تحليل تكلفة استدعاءات API',
             'المستخدمون يريدون تحليل تكلفة استدعاءات API.',
             'إضافة نظام يحلل تكلفة استدعاءات API.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
        ]
        mmap = {
            'Number of API environments supported.': 'عدد بيئات API المدعومة.',
            'Number of request groups managed.': 'عدد مجموعات الطلبات التي تم إدارتها.',
            'Number of auto-authentications performed.': 'عدد عمليات التصديق التلقائي التي تم إجراؤها.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of CI/CD integrations.': 'عدد عمليات التكامل مع أدوات CI/CD.',
            'Number of requests exported.': 'عدد الطلبات التي تم تصديرها.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Bruno',
             'المستخدمون يريدون استخدام Bruno على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Bruno.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل طلبات API على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة التعاون الجماعي في اختبار API',
             'المستخدمون يريدون التعاون في اختبار API.',
             'إضافة أداة للتعاون الجماعي في اختبار API.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام تحليل تكلفة استدعاءات API',
             'المستخدمون يريدون تحليل تكلفة استدعاءات API.',
             'إضافة نظام يحلل تكلفة استدعاءات API.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة توليد طلبات اختبار تلقائية',
             'المطورون يريدون توليد طلبات اختبار تلقائية.',
             'إضافة أداة تولد طلبات اختبار تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of test requests generated.',
             'منخفضة (تقدير)',
             'الطلبات المولدة قد لا تغطي جميع الحالات.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام مشاركة مجموعات الطلبات بين الفرق',
             'الفرق تريد مشاركة مجموعات الطلبات.',
             'إضافة نظام لمشاركة مجموعات الطلبات.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of request groups shared.',
             'منخفضة (تقدير)',
             'المجموعات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة مقارنة استجابات API المختلفة',
             'المستخدمون يريدون مقارنة استجابات API.',
             'إضافة أداة تقارن بين استجابات API.',
             'React، Python، مقارنة الاستجابات، واجهة المستخدم',
             'Number of response comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الاستجابات قد تكون موضوعية.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('نظام تصدير نتائج الاختبار إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج الاختبار.',
             'إضافة نظام لتصدير نتائج الاختبار.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
            ('أداة تسجيل جلسات اختبار API',
             'المستخدمون يريدون تسجيل جلسات الاختبار.',
             'إضافة أداة لتسجيل جلسات اختبار API.',
             'React، Python، تسجيل الجلسات، واجهة المستخدم',
             'Number of test sessions recorded.',
             'منخفضة (تقدير)',
             'تسجيل الجلسات قد يستهلك مساحة تخزين.',
             ['https://github.com/usebruno/bruno', 'https://www.usebruno.com/']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of test requests generated.': 'عدد طلبات الاختبار التي تم توليدها.',
            'Number of request groups shared.': 'عدد مجموعات الطلبات التي تمت مشاركتها.',
            'Number of response comparisons performed.': 'عدد عمليات مقارنة الاستجابات التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
            'Number of test sessions recorded.': 'عدد جلسات الاختبار التي تم تسجيلها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/usebruno/bruno', 'url': 'https://www.usebruno.com/'}])
    return ideas

def gen_resume_matcher(ident, group, repo, url, have, need, idx):
    """srbhr/Resume-Matcher — resume matching tool."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من صيغ السير الذاتية',
             'يدعم Resume-Matcher صيغ سير ذاتية محدودة.',
             'إضافة دعم لمزيد من صيغ السير الذاتية.',
             'Python، تحليل السير الذاتية، واجهة المستخدم',
             'Number of resume formats supported.',
             'متوسطة (تقدير)',
             'إضافة صيغ جديدة قد يتطلب مكتبات إضافية.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('إضافة دعم للتقييم التلقائي',
             'المستخدمون يريدون التقييم التلقائي.',
             'إضافة دعم للتقييم التلقائي للسير الذاتية.',
             'Python، التقييم التلقائي، واجهة المستخدم',
             'Number of automatic evaluations performed.',
             'متوسطة (تقدير)',
             'التقييم التلقائي قد لا يكون دقيقاً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة تصور مرئي لمطابقة المهارات',
             'المستخدمون يريدون تصور مطابقة المهارات.',
             'إضافة أداة تصور مرئي لمطابقة المهارات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي قد يكون بطيئاً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام تنبيهات للسير الذاتية الجديدة',
             'المستخدمون يريدون تنبيهات للسير الذاتية الجديدة.',
             'إضافة نظام تنبيهات للسير الذاتية الجديدة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('إضافة دعم للتكامل مع منصات التوظيف',
             'المطورون يريدون تكامل Resume-Matcher مع منصات التوظيف.',
             'إضافة دعم للتكامل مع منصات مثل LinkedIn و Indeed.',
             'Python، تكامل المنصات، واجهة المستخدم',
             'Number of job platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة تصدير نتائج المطابقة إلى ملفات',
             'المستخدمون يريدون تصدير نتائج المطابقة.',
             'إضافة أداة لتصدير نتائج المطابقة إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of results exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام تحليل تكلفة معالجة السير الذاتية',
             'المستخدمون يريدون تحليل تكلفة معالجة السير الذاتية.',
             'إضافة نظام يحلل تكلفة معالجة السير الذاتية.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
        ]
        mmap = {
            'Number of resume formats supported.': 'عدد صيغ السير الذاتية المدعومة.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of automatic evaluations performed.': 'عدد عمليات التقييم التلقائي التي تم إجراؤها.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of job platform integrations.': 'عدد عمليات التكامل مع منصات التوظيف.',
            'Number of results exported.': 'عدد النتائج التي تم تصديرها.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Resume-Matcher',
             'المستخدمون يريدون استخدام Resume-Matcher على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Resume-Matcher.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل المطابقة على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة التعاون الجماعي في مطابقة السير الذاتية',
             'المستخدمون يريدون التعاون في مطابقة السير الذاتية.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام تحليل تكلفة مطابقة السير الذاتية',
             'المستخدمون يريدون تحليل تكلفة مطابقة السير الذاتية.',
             'إضافة نظام يحلل تكلفة مطابقة السير الذاتية.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة توليد سير ذاتية تلقائية',
             'المطورون يريدون توليد سير ذاتية تلقائية.',
             'إضافة أداة تولد سير ذاتية تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of resumes generated.',
             'منخفضة (تقدير)',
             'السير الذاتية المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام مشاركة نتائج المطابقة بين الفرق',
             'الفرق تريد مشاركة نتائج المطابقة.',
             'إضافة نظام لمشاركة نتائج المطابقة.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of results shared.',
             'منخفضة (تقدير)',
             'النتائج المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة مقارنة معايير المطابقة المختلفة',
             'المستخدمون يريدون مقارنة معايير المطابقة.',
             'إضافة أداة تقارن بين معايير المطابقة.',
             'React، Python، مقارنة المعايير، واجهة المستخدم',
             'Number of standard comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة المعايير قد تكون موضوعية.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('نظام تصدير نتائج المطابقة إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج المطابقة.',
             'إضافة نظام لتصدير نتائج المطابقة.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
            ('أداة تحليل كلمات مفتاحية في السير الذاتية',
             'المستخدمون يريدون تحليل الكلمات المفتاحية.',
             'إضافة أداة لتحليل الكلمات المفتاحية.',
             'Python، NLP، تحليل النصوص، واجهة المستخدم',
             'Number of keyword analyses performed.',
             'متوسطة (تقدير)',
             'تحليل الكلمات المفتاحية قد يكون غير دقيق.',
             ['https://github.com/srbhr/Resume-Matcher', 'https://github.com/srbhr/Resume-Matcher#readme']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of resumes generated.': 'عدد السير الذاتية التي تم توليدها.',
            'Number of results shared.': 'عدد النتائج التي تمت مشاركتها.',
            'Number of standard comparisons performed.': 'عدد عمليات مقارنة المعايير التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
            'Number of keyword analyses performed.': 'عدد تحليلات الكلمات المفتاحية التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/srbhr/Resume-Matcher', 'url': 'https://github.com/srbhr/Resume-Matcher#readme'}])
    return ideas

def gen_the_algorithms_python(ident, group, repo, url, have, need, idx):
    """TheAlgorithms/Python — algorithms in Python."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة خوارزميات إضافية',
             'يدعم TheAlgorithms/Python خوارزميات محدودة.',
             'إضافة خوارزميات إضافية مع شروحات.',
             'Python، خوارزميات، واجهة المستخدم',
             'Number of algorithms added.',
             'متوسطة (تقدير)',
             'إضافة خوارزميات جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('نظام اختبار فهم الخوارزميات',
             'المتعلمون يريدون اختبار فهمهم.',
             'إضافة نظام لاختبار فهم الخوارزميات.',
             'React، Python، نظام الاختبار، واجهة المستخدم',
             'Number of tests taken.',
             'منخفضة (تقدير)',
             'الاختبارات قد لا تعكس الفهم الفعلي.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('إضافة دعم لأكثر من لغات البرمجة في الأمثلة',
             'الأمثلة تدعم لغات برمجة محدودة.',
             'إضافة دعم لأكثر من لغات البرمجة في الأمثلة.',
             'Python، أمثلة الكود، واجهة المستخدم',
             'Number of languages supported in examples.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب أمثلة إضافية.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('أداة تصور مرئي لتنفيذ الخوارزميات',
             'المتعلمون يريدون تصور تنفيذ الخوارزميات.',
             'إضافة أداة تصور مرئي لتنفيذ الخوارزميات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للخوارزميات المعقدة قد يكون صعباً.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('إضافة دعم للترجمة إلى لغات إضافية',
             'الموقع يدعم لغات محدودة.',
             'إضافة دعم للترجمة إلى لغات إضافية.',
             'React، react-i18next، ملفات ترجمة، CSS RTL',
             'Number of languages supported.',
             'منخفضة (تقدير)',
             'الترجمات غير الدقيقة قد تغير معنى المحتوى.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('أداة تحليل تعقيد الخوارزميات',
             'المتعلمون يريدون تحليل تعقيد الخوارزميات.',
             'إضافة أداة لتحليل تعقيد الخوارزميات.',
             'Python، تحليل التعقيد، واجهة المستخدم',
             'Number of complexity analyses performed.',
             'متوسطة (تقدير)',
             'تحليل التعقيد قد يكون معقداً.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
        ]
        mmap = {
            'Number of algorithms added.': 'عدد الخوارزميات التي تم إضافتها.',
            'Number of tests taken.': 'عدد الاختبارات التي تم إجراؤها.',
            'Number of languages supported in examples.': 'عدد اللغات المدعومة في الأمثلة.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of languages supported.': 'عدد اللغات المدعومة.',
            'Number of complexity analyses performed.': 'عدد تحليلات التعقيد التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ TheAlgorithms/Python',
             'المتعلمون يريدون استخدام TheAlgorithms/Python على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام TheAlgorithms/Python.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل الخوارزميات على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('أداة التعاون الجماعي في حل الخوارزميات',
             'المتعلمون يريدون حل الخوارزميات بشكل جماعي.',
             'إضافة أداة للتعاون الجماعي في حل الخوارزميات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('نظام مسابقات الخوارزميات',
             'المتعلمون يريدون المشاركة في مسابقات الخوارزميات.',
             'إضافة نظام لمسابقات الخوارزميات.',
             'React، Python، نظام المسابقات، واجهة المستخدم',
             'Number of competitions held.',
             'متوسطة (تقدير)',
             'تنظيم المسابقات قد يتطلب إشرافاً.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('أداة توليد مسائل خوارزمية تلقائية',
             'المتعلمون يريدون مسائل خوارزمية إضافية.',
             'إضافة أداة تولد مسائل خوارزمية تلقائية.',
             'Python، NLP، توليد المسائل، واجهة المستخدم',
             'Number of problems generated.',
             'منخفضة (تقدير)',
             'المسائل المولدة قد لا تكون متنوعة.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('نظام مشاركة حلول الخوارزميات بين المتعلمين',
             'المتعلمون يريدون مشاركة حلول الخوارزميات.',
             'إضافة نظام لمشاركة حلول الخوارزميات.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of solutions shared.',
             'منخفضة (تقدير)',
             'الحلول المشتركة قد تحتوي على أخطاء.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('أداة تحليل تعقيد الخوارزميات',
             'المتعلمون يريدون تحليل تعقيد الخوارزميات.',
             'إضافة أداة لتحليل تعقيد الخوارزميات.',
             'Python، تحليل التعقيد، واجهة المستخدم',
             'Number of complexity analyses performed.',
             'متوسطة (تقدير)',
             'تحليل التعقيد قد يكون معقداً.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
            ('نظام تصدير تقدم التعلم إلى منصات مختلفة',
             'المتعلمون يريدون تصدير تقدم التعلم.',
             'إضافة نظام لتصدير تقدم التعلم.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/TheAlgorithms/Python', 'https://github.com/TheAlgorithms/Python#readme']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of competitions held.': 'عدد المسابقات التي تم عقدها.',
            'Number of problems generated.': 'عدد المسائل التي تم توليدها.',
            'Number of solutions shared.': 'عدد الحلول التي تمت مشاركتها.',
            'Number of complexity analyses performed.': 'عدد تحليلات التعقيد التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/TheAlgorithms/Python', 'url': 'https://github.com/TheAlgorithms/Python#readme'}])
    return ideas

def gen_keras(ident, group, repo, url, have, need, idx):
    """keras-team/keras — deep learning API."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من معماريات النماذج',
             'يدعم Keras معماريات نماذج محدودة.',
             'إضافة دعم لمزيد من معماريات النماذج.',
             'Python، TensorFlow، معماريات النماذج، واجهة المستخدم',
             'Number of model architectures supported.',
             'متوسطة (تقدير)',
             'إضافة معماريات جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('إضافة دعم للتدريب المتوازي',
             'التدريب المتوازي قد يسرع العملية.',
             'إضافة دعم للتدريب المتوازي.',
             'Python، TensorFlow، التدريب المتوازي، واجهة المستخدم',
             'Number of parallel training sessions.',
             'متوسطة (تقدير)',
             'التدريب المتوازي قد يستهلك موارد حوسبة كبيرة.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('أداة تصور مرئي لبنية النموذج',
             'المتعلمون يريدون تصور بنية النموذج.',
             'إضافة أداة تصور مرئي لبنية النموذج.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('نظام تنبيهات لانتهاء التدريب',
             'المستخدمون يريدون تنبيهات عند انتهاء التدريب.',
             'إضافة نظام تنبيهات لانتهاء التدريب.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('إضافة دعم للتكامل مع منصات الاستضافة',
             'المستخدمون يريدون تكامل Keras مع منصات الاستضافة.',
             'إضافة دعم للتكامل مع منصات مثل Hugging Face و AWS.',
             'Python، تكامل الاستضافة، واجهة المستخدم',
             'Number of hosting platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('أداة تصدير النماذج إلى ملفات',
             'المستخدمون يريدون تصدير النماذج.',
             'إضافة أداة لتصدير النماذج إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of models exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
        ]
        mmap = {
            'Number of model architectures supported.': 'عدد معماريات النماذج المدعومة.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of parallel training sessions.': 'عدد جلسات التدريب المتوازي التي تم إجراؤها.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of hosting platform integrations.': 'عدد عمليات التكامل مع منصات الاستضافة.',
            'Number of models exported.': 'عدد النماذج التي تم تصديرها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Keras',
             'المستخدمون يريدون استخدام Keras على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Keras.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('أداة التعاون الجماعي في تنفيذ النماذج',
             'المتعلمون يريدون التعاون في تنفيذ النماذج.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('نظام تحليل تكلفة تشغيل النماذج',
             'المستخدمون يريدون تحليل تكلفة تشغيل النماذج.',
             'إضافة نظام يحلل تكلفة تشغيل النماذج.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('أداة توليد نماذج تلقائية',
             'المطورون يريدون توليد نماذج تلقائية.',
             'إضافة أداة تولد نماذج تلقائية.',
             'Python، TensorFlow، توليد النماذج، واجهة المستخدم',
             'Number of models generated.',
             'منخفضة (تقدير)',
             'النماذج المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('نظام مشاركة النماذج بين الفرق',
             'الفرق تريد مشاركة النماذج.',
             'إضافة نظام لمشاركة النماذج.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of models shared.',
             'منخفضة (تقدير)',
             'النماذج المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('أداة مقارنة أداء النماذج المختلفة',
             'المستخدمون يريدون مقارنة أداء النماذج.',
             'إضافة أداة تقارن بين أداء النماذج.',
             'React، Python، مقارنة الأداء، واجهة المستخدم',
             'Number of performance comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الأداء قد تكون موضوعية.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
            ('نظام تصدير النماذج إلى منصات مختلفة',
             'المستخدمون يريدون تصدير النماذج.',
             'إضافة نظام لتصدير النماذج.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/keras-team/keras', 'https://keras.io/']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of models generated.': 'عدد النماذج التي تم توليدها.',
            'Number of models shared.': 'عدد النماذج التي تمت مشاركتها.',
            'Number of performance comparisons performed.': 'عدد عمليات مقارنة الأداء التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/keras-team/keras', 'url': 'https://keras.io/'}])
    return ideas

def gen_llama_index(ident, group, repo, url, have, need, idx):
    """run-llama/llama_index — data framework for LLM applications."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من مصادر البيانات',
             'يدعم LlamaIndex مصادر بيانات محدودة.',
             'إضافة دعم لمزيد من مصادر البيانات.',
             'Python، مصادر البيانات، واجهة المستخدم',
             'Number of data sources supported.',
             'متوسطة (تقدير)',
             'إضافة مصادر جديدة قد يتطلب تكاملاً جديداً.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('نظام مراقبة جودة الاسترجاع',
             'المستخدمون يريدون مراقبة جودة استرجاع المعلومات.',
             'إضافة نظام يراقب جودة استرجاع المعلومات.',
             'Python، تحليل الجودة، واجهة المستخدم',
             'Number of quality checks performed.',
             'متوسطة (تقدير)',
             'مراقبة الجودة قد تضيف أعباء.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('إضافة دعم لعدة لغات في الاسترجاع',
             'يدعم LlamaIndex لغات محدودة.',
             'إضافة دعم لعدة لغات إضافية.',
             'Python، NLP، دعم اللغات، واجهة المستخدم',
             'Number of languages supported.',
             'متوسطة (تقدير)',
             'دعم لغات جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('أداة تصور مرئي لأنابيب RAG',
             'المستخدمون يريدون تصور أنابيب RAG.',
             'إضافة أداة تصور مرئي لأنابيب RAG.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('نظام تنبيهات للاستعلامات البطيئة',
             'المستخدمون يريدون تنبيهات للاستعلامات البطيئة.',
             'إضافة نظام تنبيهات للاستعلامات البطيئة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('إضافة دعم للتكامل مع قواعد البيانات المتجهة',
             'المستخدمون يريدون تكامل LlamaIndex مع قواعد بيانات متجهة.',
             'إضافة دعم للتكامل مع قواعد بيانات متجهة.',
             'Python، قواعد البيانات المتجهة، واجهة المستخدم',
             'Number of vector database integrations.',
             'متوسطة (تقدير)',
             'التوافق مع قواعد بيانات مختلفة قد يكون تحدياً.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('أداة تقييم أداء نماذج التضمين',
             'المستخدمون يريدون تقييم أداء نماذج التضمين.',
             'إضافة أداة لتقييم أداء نماذج التضمين.',
             'Python، تقييم النماذج، واجهة المستخدم',
             'Number of embedding models evaluated.',
             'متوسطة (تقدير)',
             'تقييم الأداء قد يتطلب موارد حوسبة كبيرة.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
        ]
        mmap = {
            'Number of data sources supported.': 'عدد مصادر البيانات المدعومة.',
            'Number of quality checks performed.': 'عدد عمليات مراقبة الجودة التي تم إجراؤها.',
            'Number of languages supported.': 'عدد اللغات المدعومة.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of vector database integrations.': 'عدد عمليات التكامل مع قواعد البيانات المتجهة.',
            'Number of embedding models evaluated.': 'عدد نماذج التضمين التي تم تقييمها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ LlamaIndex',
             'المستخدمون يريدون استخدام LlamaIndex على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام LlamaIndex.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('أداة التعاون الجماعي في بناء أنابيب RAG',
             'المستخدمون يريدون التعاون في بناء أنابيب RAG.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('نظام تحليل تكلفة تشغيل LlamaIndex',
             'المستخدمون يريدون تحليل تكلفة تشغيل LlamaIndex.',
             'إضافة نظام يحلل تكلفة تشغيل LlamaIndex.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('أداة توليد استعلامات اختبار تلقائية',
             'المطورون يريدون توليد استعلامات اختبار تلقائية.',
             'إضافة أداة تولد استعلامات اختبار تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of test queries generated.',
             'منخفضة (تقدير)',
             'الاستعلامات المولدة قد لا تغطي جميع الحالات.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('نظام مشاركة أنابيب RAG بين الفرق',
             'الفرق تريد مشاركة أنابيب RAG.',
             'إضافة نظام لمشاركة أنابيب RAG.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of pipelines shared.',
             'منخفضة (تقدير)',
             'الأنابيب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('أداة مقارنة نماذج التضمين المختلفة',
             'المستخدمون يريدون مقارنة نماذج التضمين.',
             'إضافة أداة تقارن بين نماذج التضمين.',
             'React، Python، مقارنة النماذج، واجهة المستخدم',
             'Number of model comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة النماذج قد تكون موضوعية.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
            ('نظام تصدير نتائج الاسترجاع إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج الاسترجاع.',
             'إضافة نظام لتصدير نتائج الاسترجاع.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/run-llama/llama_index', 'https://docs.llamaindex.ai/']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of test queries generated.': 'عدد استعلامات الاختبار التي تم توليدها.',
            'Number of pipelines shared.': 'عدد الأنابيب التي تمت مشاركتها.',
            'Number of model comparisons performed.': 'عدد عمليات مقارنة النماذج التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/run-llama/llama_index', 'url': 'https://docs.llamaindex.ai/'}])
    return ideas

def gen_semantic_kernel(ident, group, repo, url, have, need, idx):
    """microsoft/semantic-kernel — AI SDK."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من مكونات AI',
             'يدعم Semantic Kernel مكونات AI محدودة.',
             'إضافة دعم لمزيد من مكونات AI.',
             'Python، مكونات AI، واجهة المستخدم',
             'Number of AI components supported.',
             'متوسطة (تقدير)',
             'إضافة مكونات جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('إضافة دعم للتكامل مع خدمات AI',
             'المطورون يريدون تكامل Semantic Kernel مع خدمات AI.',
             'إضافة دعم للتكامل مع خدمات AI.',
             'Python، تكامل AI، واجهة المستخدم',
             'Number of AI service integrations.',
             'متوسطة (تقدير)',
             'التوافق مع خدمات مختلفة قد يكون تحدياً.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('أداة تصور مرئي لتدفق AI',
             'المستخدمون يريدون تصور تدفق AI.',
             'إضافة أداة تصور مرئي لتدفق AI.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('نظام تنبيهات للأخطاء في AI',
             'المستخدمون يريدون تنبيهات للأخطاء.',
             'إضافة نظام تنبيهات للأخطاء.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('إضافة دعم للتكامل مع قواعد البيانات المتجهة',
             'المستخدمون يريدون تكامل Semantic Kernel مع قواعد بيانات متجهة.',
             'إضافة دعم للتكامل مع قواعد بيانات متجهة.',
             'Python، قواعد البيانات المتجهة، واجهة المستخدم',
             'Number of vector database integrations.',
             'متوسطة (تقدير)',
             'التوافق مع قواعد بيانات مختلفة قد يكون تحدياً.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('أداة تصدير نتائج AI إلى ملفات',
             'المستخدمون يريدون تصدير نتائج AI.',
             'إضافة أداة لتصدير نتائج AI إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of results exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
        ]
        mmap = {
            'Number of AI components supported.': 'عدد مكونات AI المدعومة.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of AI service integrations.': 'عدد عمليات التكامل مع خدمات AI.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of vector database integrations.': 'عدد عمليات التكامل مع قواعد البيانات المتجهة.',
            'Number of results exported.': 'عدد النتائج التي تم تصديرها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Semantic Kernel',
             'المستخدمون يريدون استخدام Semantic Kernel على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Semantic Kernel.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل مكونات AI على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('أداة التعاون الجماعي في بناء مكونات AI',
             'المطورون يريدون التعاون في بناء مكونات AI.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('نظام تحليل تكلفة تشغيل Semantic Kernel',
             'المستخدمون يريدون تحليل تكلفة تشغيل Semantic Kernel.',
             'إضافة نظام يحلل تكلفة تشغيل Semantic Kernel.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('أداة توليد مكونات AI تلقائية',
             'المطورون يريدون توليد مكونات AI تلقائية.',
             'إضافة أداة تولد مكونات AI تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of AI components generated.',
             'منخفضة (تقدير)',
             'المكونات المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('نظام مشاركة مكونات AI بين الفرق',
             'الفرق تريد مشاركة مكونات AI.',
             'إضافة نظام لمشاركة مكونات AI.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of AI components shared.',
             'منخفضة (تقدير)',
             'المكونات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('أداة مقارنة أداء مكونات AI المختلفة',
             'المستخدمون يريدون مقارنة أداء مكونات AI.',
             'إضافة أداة تقارن بين أداء مكونات AI.',
             'React، Python، مقارنة الأداء، واجهة المستخدم',
             'Number of performance comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الأداء قد تكون موضوعية.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
            ('نظام تصدير نتائج AI إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج AI.',
             'إضافة نظام لتصدير نتائج AI.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/microsoft/semantic-kernel', 'https://learn.microsoft.com/semantic-kernel/']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of AI components generated.': 'عدد مكونات AI التي تم توليدها.',
            'Number of AI components shared.': 'عدد مكونات AI التي تمت مشاركتها.',
            'Number of performance comparisons performed.': 'عدد عمليات مقارنة الأداء التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/microsoft/semantic-kernel', 'url': 'https://learn.microsoft.com/semantic-kernel/'}])
    return ideas

def gen_weknora(ident, group, repo, url, have, need, idx):
    """Tencent/WeKnora — knowledge graph platform."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من أنواع العقد',
             'يدعم WeKnora أنواع عقد محدودة.',
             'إضافة دعم لمزيد من أنواع العقد.',
             'Python، رسم المعرفة، واجهة المستخدم',
             'Number of node types supported.',
             'متوسطة (تقدير)',
             'إضافة أنواع جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('إضافة دعم للاستعلام المتقدم',
             'المستخدمون يريدون دعم الاستعلام المتقدم.',
             'إضافة دعم للاستعلام المتقدم.',
             'Python، استعلام الرسم البياني، واجهة المستخدم',
             'Number of advanced queries supported.',
             'متوسطة (تقدير)',
             'الاستعلام المتقدم قد يكون معقداً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة تصور مرئي للرسم البياني للمعرفة',
             'المستخدمون يريدون تصور الرسم البياني.',
             'إضافة أداة تصور مرئي للرسم البياني.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('نظام تنبيهات للتغييرات في الرسم البياني',
             'المستخدمون يريدون تنبيهات للتغييرات.',
             'إضافة نظام تنبيهات للتغييرات.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('إضافة دعم للتكامل مع منصات البيانات',
             'المطورون يريدون تكامل WeKnora مع منصات البيانات.',
             'إضافة دعم للتكامل مع منصات البيانات.',
             'Python، تكامل البيانات، واجهة المستخدم',
             'Number of data platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة تصدير الرسم البياني إلى ملفات',
             'المستخدمون يريدون تصدير الرسم البياني.',
             'إضافة أداة لتصدير الرسم البياني إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of graphs exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
        ]
        mmap = {
            'Number of node types supported.': 'عدد أنواع العقد المدعومة.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of advanced queries supported.': 'عدد الاستعلامات المتقدمة المدعومة.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of alerts sent.': 'عدد التنبيهات التي تم إرسالها.',
            'Number of data platform integrations.': 'عدد عمليات التكامل مع منصات البيانات.',
            'Number of graphs exported.': 'عدد الرسوم البيانية التي تم تصديرها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ WeKnora',
             'المستخدمون يريدون استخدام WeKnora على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام WeKnora.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل رسم المعرفة على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة التعاون الجماعي في بناء رسم المعرفة',
             'المطورون يريدون التعاون في بناء رسم المعرفة.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('نظام تحليل تكلفة تشغيل WeKnora',
             'المستخدمون يريدون تحليل تكلفة تشغيل WeKnora.',
             'إضافة نظام يحلل تكلفة تشغيل WeKnora.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة توليد عقد رسم معرفة تلقائياً',
             'المطورون يريدون توليد عقد رسم معرفة تلقائياً.',
             'إضافة أداة تولد عقد رسم معرفة تلقائياً.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of knowledge graph nodes generated.',
             'منخفضة (تقدير)',
             'العقد المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('نظام مشاركة رسم المعرفة بين الفرق',
             'الفرق تريد مشاركة رسم المعرفة.',
             'إضافة نظام لمشاركة رسم المعرفة.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of knowledge graphs shared.',
             'منخفضة (تقدير)',
             'الرسم المشترك قد يحتوي على معلومات حساسة.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة مقارنة رسوم المعرفة المختلفة',
             'المستخدمون يريدون مقارنة رسوم المعرفة.',
             'إضافة أداة تقارن بين رسوم المعرفة.',
             'React، Python، مقارنة الرسوم، واجهة المستخدم',
             'Number of graph comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الرسوم قد تكون موضوعية.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('نظام تصدير رسم المعرفة إلى منصات مختلفة',
             'المستخدمون يريدون تصدير رسم المعرفة.',
             'إضافة نظام لتصدير رسم المعرفة.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
            ('أداة تحليل العلاقات في رسم المعرفة',
             'المستخدمون يريدون تحليل العلاقات.',
             'إضافة أداة لتحليل العلاقات.',
             'Python، تحليل العلاقات، واجهة المستخدم',
             'Number of relationship analyses performed.',
             'متوسطة (تقدير)',
             'تحليل العلاقات قد يكون معقداً.',
             ['https://github.com/Tencent/WeKnora', 'https://github.com/Tencent/WeKnora#readme']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of cost analyses performed.': 'عدد تحليلات التكلفة التي تم إجراؤها.',
            'Number of knowledge graph nodes generated.': 'عدد عقد رسم المعرفة التي تم توليدها.',
            'Number of knowledge graphs shared.': 'عدد رسوم المعرفة التي تمت مشاركتها.',
            'Number of graph comparisons performed.': 'عدد عمليات مقارنة الرسوم التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
            'Number of relationship analyses performed.': 'عدد تحليلات العلاقات التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/Tencent/WeKnora', 'url': 'https://github.com/Tencent/WeKnora#readme'}])
    return ideas

def gen_you_dont_know_js(ident, group, repo, url, have, need, idx):
    """getify/You-Dont-Know-JS — JavaScript book series."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة فصول إضافية',
             'يدعم You-Dont-Know-JS فصول محدودة.',
             'إضافة فصول إضافية مع شروحات.',
             'Markdown، فصول، واجهة المستخدم',
             'Number of chapters added.',
             'متوسطة (تقدير)',
             'إضافة فصول جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('نظام اختبار فهم الفصول',
             'المتعلمون يريدون اختبار فهمهم.',
             'إضافة نظام لاختبار فهم الفصول.',
             'React، Python، نظام الاختبار، واجهة المستخدم',
             'Number of tests taken.',
             'منخفضة (تقدير)',
             'الاختبارات قد لا تعكس الفهم الفعلي.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('إضافة دعم للترجمة إلى لغات إضافية',
             'الكتاب يدعم لغات محدودة.',
             'إضافة دعم للترجمة إلى لغات إضافية.',
             'React، react-i18next، ملفات ترجمة، CSS RTL',
             'Number of languages supported.',
             'منخفضة (تقدير)',
             'الترجمات غير الدقيقة قد تغير معنى المحتوى.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('أداة تصور مرئي للمفاهيم',
             'المتعلمون يريدون تصور المفاهيم.',
             'إضافة أداة تصور مرئي للمفاهيم.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للمفاهيم المعقدة قد يكون صعباً.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('نظام تتبع تقدم المتعلم',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('إضافة دعم لنماذج تفاعلية',
             'المتعلمون يريدون نماذج تفاعلية.',
             'إضافة دعم لنماذج تفاعلية.',
             'React، Python، النماذج التفاعلية، واجهة المستخدم',
             'Number of interactive examples added.',
             'متوسطة (تقدير)',
             'تطوير النماذج التفاعلية قد يستغرق وقتاً طويلاً.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('أداة مقارنة إصدارات الكتاب',
             'المستخدمون يريدون مقارنة إصدارات الكتاب.',
             'إضافة أداة تقارن بين إصدارات الكتاب.',
             'React، Python، مقارنة الإصدارات، واجهة المستخدم',
             'Number of version comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الإصدارات الكبيرة قد تكون بطيئة.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
        ]
        mmap = {
            'Number of chapters added.': 'عدد الفصول التي تم إضافتها.',
            'Number of tests taken.': 'عدد الاختبارات التي تم إجراؤها.',
            'Number of languages supported.': 'عدد اللغات المدعومة.',
            'Number of visualizations created.': 'عدد التصورات التي تم إنشاؤها.',
            'Number of learners tracked.': 'عدد المتعلمين الذين تم تتبعهم.',
            'Number of interactive examples added.': 'عدد الأمثلة التفاعلية التي تم إضافتها.',
            'Number of version comparisons performed.': 'عدد عمليات مقارنة الإصدارات التي تم إجراؤها.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ You-Dont-Know-JS',
             'المتعلمون يريدون استخدام الكتاب على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام الكتاب.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل الكتاب على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('أداة التعاون الجماعي في قراءة الكتاب',
             'المتعلمون يريدون قراءة الكتاب بشكل جماعي.',
             'إضافة أداة للتعاون الجماعي.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('نظام مسابقات البرمجة',
             'المتعلمون يريدون المشاركة في مسابقات البرمجة.',
             'إضافة نظام لمسابقات البرمجة.',
             'React، Python، نظام المسابقات، واجهة المستخدم',
             'Number of competitions held.',
             'متوسطة (تقدير)',
             'تنظيم المسابقات قد يتطلب إشرافاً.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('أداة توليد تمارين برمجية تلقائية',
             'المتعلمون يريدون تمارين برمجية إضافية.',
             'إضافة أداة تولد تمارين برمجية تلقائية.',
             'Python، NLP، توليد المسائل، واجهة المستخدم',
             'Number of exercises generated.',
             'منخفضة (تقدير)',
             'التمارين المولدة قد لا تكون متنوعة.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('نظام مشاركة حلول التمارين بين المتعلمين',
             'المتعلمون يريدون مشاركة حلول التمارين.',
             'إضافة نظام لمشاركة حلول التمارين.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of solutions shared.',
             'منخفضة (تقدير)',
             'الحلول المشتركة قد تحتوي على أخطاء.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('أداة تحليل صعوبة الفصول',
             'المتعلمون يريدون تحليل صعوبة الفصول.',
             'إضافة أداة لتحليل صعوبة الفصول.',
             'Python، تحليل الصعوبة، واجهة المستخدم',
             'Number of difficulty analyses performed.',
             'متوسطة (تقدير)',
             'تحليل الصعوبة قد يكون معقداً.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
            ('نظام تصدير تقدم التعلم إلى منصات مختلفة',
             'المتعلمون يريدون تصدير تقدم التعلم.',
             'إضافة نظام لتصدير تقدم التعلم.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/getify/You-Dont-Know-JS', 'https://github.com/getify/You-Dont-Know-JS#readme']),
        ]
        mmap = {
            'Number of mobile app downloads.': 'عدد تحميلات تطبيق الجوال.',
            'Number of collaborations started.': 'عدد عمليات التعاون التي بدأت.',
            'Number of competitions held.': 'عدد المسابقات التي تم عقدها.',
            'Number of exercises generated.': 'عدد التمارين التي تم توليدها.',
            'Number of solutions shared.': 'عدد الحلول التي تمت مشاركتها.',
            'Number of difficulty analyses performed.': 'عدد تحليلات الصعوبة التي تم إجراؤها.',
            'Number of export destinations supported.': 'عدد وجهات التصدير المدعومة.',
        }
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            metric = _fix_metric(metric, mmap)
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/getify/You-Dont-Know-JS', 'url': 'https://github.com/getify/You-Dont-Know-JS#readme'}])
    return ideas

GENERATORS = {
    '6c62a31152244eb967': gen_bruno,
    '3f2a46287c0578a69b': gen_resume_matcher,
    'a0f1f7b609e7c58a19': gen_the_algorithms_python,
    '10b7f65af4f5070207': gen_keras,
    'e7f1aab302e1f0371e': gen_llama_index,
    '92c9b5cfe3d8601484': gen_semantic_kernel,
    'b4484a96aa90c3f23e': gen_weknora,
    'a9abd087c6f01b95b0': gen_you_dont_know_js,
}

items = {}
for ident in BATCH_IDS:
    items[ident] = build_entry(ident)

doc = {'version': 1, 'items': items}
ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d-%H%MZ')
inbox_name = f'{ts}-arena-projects-batch-11.json'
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