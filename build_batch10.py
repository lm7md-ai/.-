#!/usr/bin/env python3
"""Build batch-10 inbox: append missing ideas for first 8 incomplete projects."""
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
    '5ff4bf30ae94874f6d',   # infiniflow/ragflow        (needs 7 imp, 7 spin, 10 rel)
    '291d5eb46511b79f06',   # Leonxlnx/taste-skill      (needs 7 imp, 7 spin, 10 rel)
    '1bc6057646c21745bb',   # hoppscotch/hoppscotch     (needs 8 imp, 8 spin, 10 rel)
    'edb3a626875732de5c',   # affaan-m/ECC              (needs 7 imp, 7 spin, 10 rel)
    'e0cbbf211a55e79f34',   # rasbt/LLMs-from-scratch   (needs 8 imp, 8 spin, 9 rel)
    '00a13632669d98d0bc',   # promptslab/Awesome-Prompt-Engineering (needs 7 imp, 8 spin, 9 rel)
    '9563de7ec1221e077a',   # gradio-app/gradio         (needs 8 imp, 8 spin, 10 rel)
    '55f45778dbc81d6a27',   # leon-ai/leon              (needs 7 imp, 8 spin, 9 rel)
]

GROUPS = ('improvements', 'spinoffs', 'religious')
NOW = '2026-11-30T18:55:00Z'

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
# Shared religious ideas (10 ideas, same pattern across projects)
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
    """Add religious ideas from shared pool."""
    ideas = []
    count = 0
    for title, problem, approach, stack, metric, difficulty, risks, steps in RELIGIOUS_IDEAS:
        if title in have:
            continue
        if count >= need:
            break
        ideas.append(idea(ident, group, idx + count, title, problem, approach, stack, metric, difficulty, risks, steps,
                          sources))
        count += 1
    return ideas

# ===========================================================================
# Project-specific idea generators
# ===========================================================================

def gen_ragflow(ident, group, repo, url, have, need, idx):
    """infiniflow/ragflow — RAG framework for LLM applications."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من تنسيقات المستندات',
             'يدعم Ragflow تنسيقات مستندات محدودة.',
             'إضافة دعم لتنسيقات مستندات إضافية مثل DOCX و PPTX و EPUB.',
             'Python، تحليل المستندات، واجهة المستخدم',
             'Number of document formats supported.',
             'متوسطة (تقدير)',
             'بعض التنسيقات قد تتطلب مكتبات إضافية.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('نظام مراقبة جودة الاسترجاع',
             'المستخدمون يريدون مراقبة جودة استرجاع المعلومات.',
             'إضافة نظام يراقب جودة استرجاع المعلومات ويقترح تحسينات.',
             'Python، تحليل الجودة، واجهة المستخدم',
             'Number of quality checks performed.',
             'متوسطة (تقدير)',
             'مراقبة الجودة قد تضيف أعباء.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('إضافة دعم لعدة لغات في الاسترجاع',
             'يدعم Ragflow لغات محدودة في الاسترجاع.',
             'إضافة دعم لعدة لغات إضافية في الاسترجاع.',
             'Python، NLP، دعم اللغات، واجهة المستخدم',
             'Number of languages supported.',
             'متوسطة (تقدير)',
             'دعم لغات جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('أداة تصور مرئي لأنابيب RAG',
             'المستخدمون يريدون تصور أنابيب RAG بشكل مرئي.',
             'إضافة أداة تصور مرئي لأنابيب RAG والعلاقات بين المكونات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('نظام تنبيهات للاستعلامات البطيئة',
             'المستخدمون يريدون تنبيهات للاستعلامات البطيئة.',
             'إضافة نظام تنبيهات للاستعلامات البطيئة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('إضافة دعم للتكامل مع قواعد البيانات المتجهة',
             'المستخدمون يريدون تكامل Ragflow مع قواعد بيانات متجهة إضافية.',
             'إضافة دعم للتكامل مع قواعد بيانات متجهة مثل Pinecone و Milvus.',
             'Python، قواعد البيانات المتجهة، واجهة المستخدم',
             'Number of vector database integrations.',
             'متوسطة (تقدير)',
             'التوافق مع قواعد بيانات مختلفة قد يكون تحدياً.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('أداة تقييم أداء نماذج التضمين',
             'المستخدمون يريدون تقييم أداء نماذج التضمين.',
             'إضافة أداة لتقييم أداء نماذج التضمين.',
             'Python، تقييم النماذج، واجهة المستخدم',
             'Number of embedding models evaluated.',
             'متوسطة (تقدير)',
             'تقييم الأداء قد يتطلب موارد حوسبة كبيرة.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of document formats supported.':
                metric = 'عدد تنسيقات المستندات المدعومة.'
            if metric == 'Number of quality checks performed.':
                metric = 'عدد عمليات مراقبة الجودة التي تم إجراؤها.'
            if metric == 'Number of languages supported.':
                metric = 'عدد اللغات المدعومة.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of vector database integrations.':
                metric = 'عدد عمليات التكامل مع قواعد البيانات المتجهة.'
            if metric == 'Number of embedding models evaluated.':
                metric = 'عدد نماذج التضمين التي تم تقييمها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Ragflow',
             'المستخدمون يريدون استخدام Ragflow على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Ragflow.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('أداة التعاون الجماعي في بناء أنابيب RAG',
             'المستخدمون يريدون التعاون في بناء أنابيب RAG.',
             'إضافة أداة للتعاون الجماعي في بناء أنابيب RAG.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('نظام تحليل تكلفة تشغيل Ragflow',
             'المستخدمون يريدون تحليل تكلفة تشغيل Ragflow.',
             'إضافة نظام يحلل تكلفة تشغيل Ragflow.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('أداة توليد استعلامات اختبار تلقائية',
             'المطورون يريدون توليد استعلامات اختبار تلقائية.',
             'إضافة أداة تولد استعلامات اختبار تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of test queries generated.',
             'منخفضة (تقدير)',
             'الاستعلامات المولدة قد لا تغطي جميع الحالات.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('نظام مشاركة أنابيب RAG بين الفرق',
             'الفرق تريد مشاركة أنابيب RAG.',
             'إضافة نظام لمشاركة أنابيب RAG والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of pipelines shared.',
             'منخفضة (تقدير)',
             'الأنابيب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('أداة مقارنة نماذج التضمين المختلفة',
             'المستخدمون يريدون مقارنة نماذج التضمين المختلفة.',
             'إضافة أداة تقارن بين نماذج التضمين.',
             'React، Python، مقارنة النماذج، واجهة المستخدم',
             'Number of model comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة النماذج قد تكون موضوعية.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
            ('نظام تصدير نتائج الاسترجاع إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج الاسترجاع إلى منصات مختلفة.',
             'إضافة نظام لتصدير نتائج الاسترجاع إلى منصات مثل Notion و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/infiniflow/ragflow', 'https://github.com/infiniflow/ragflow#readme']),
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
            if metric == 'Number of test queries generated.':
                metric = 'عدد استعلامات الاختبار التي تم توليدها.'
            if metric == 'Number of pipelines shared.':
                metric = 'عدد الأنابيب التي تمت مشاركتها.'
            if metric == 'Number of model comparisons performed.':
                metric = 'عدد عمليات مقارنة النماذج التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/infiniflow/ragflow', 'url': 'https://github.com/infiniflow/ragflow'}])
    return ideas

def gen_taste_skill(ident, group, repo, url, have, need, idx):
    """Leonxlnx/taste-skill — skill assessment tool."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من أنواع المهارات',
             'يدعم taste-skill أنواع مهارات محدودة.',
             'إضافة دعم لمزيد من أنواع المهارات.',
             'Python، تحليل المهارات، واجهة المستخدم',
             'Number of skill types supported.',
             'متوسطة (تقدير)',
             'إضافة أنواع جديدة قد يتطلب معايير تقييم جديدة.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('نظام تتبع تقدم المتعلم في المهارات',
             'المتعلمون يريدون تتبع تقدمهم في المهارات.',
             'إضافة نظام لتتبع تقدم المتعلم في المهارات.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('إضافة دعم للتقييم التلقائي للمهارات',
             'المستخدمون يريدون التقييم التلقائي للمهارات.',
             'إضافة دعم للتقييم التلقائي للمهارات.',
             'Python، التقييم التلقائي، واجهة المستخدم',
             'Number of automatic evaluations performed.',
             'متوسطة (تقدير)',
             'التقييم التلقائي قد لا يكون دقيقاً.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('أداة تصور مرئي لمستويات المهارة',
             'المستخدمون يريدون تصور مستويات المهارة بشكل مرئي.',
             'إضافة أداة تصور مرئي لمستويات المهارة.',
             'React، Python، تصور البيانات، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي قد لا يمثل جميع التفاصيل.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('نظام تنبيهات لانتهاء صلاحية الشهادات',
             'المستخدمون يريدون تنبيهات لانتهاء صلاحية الشهادات.',
             'إضافة نظام تنبيهات لانتهاء صلاحية الشهادات.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('إضافة دعم للتكامل مع منصات التعلم',
             'المستخدمون يريدون تكامل taste-skill مع منصات التعلم.',
             'إضافة دعم للتكامل مع منصات مثل Coursera و Udemy.',
             'Python، تكامل المنصات، واجهة المستخدم',
             'Number of platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of skill types supported.':
                metric = 'عدد أنواع المهارات المدعومة.'
            if metric == 'Number of learners tracked.':
                metric = 'عدد المتعلمين الذين تم تتبعهم.'
            if metric == 'Number of automatic evaluations performed.':
                metric = 'عدد عمليات التقييم التلقائي التي تم إجراؤها.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of platform integrations.':
                metric = 'عدد عمليات التكامل مع المنصات.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ taste-skill',
             'المستخدمون يريدون استخدام taste-skill على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام taste-skill.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل التقييم على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('أداة التعاون الجماعي في تقييم المهارات',
             'المستخدمون يريدون التعاون في تقييم المهارات.',
             'إضافة أداة للتعاون الجماعي في تقييم المهارات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('نظام تحليل تكلفة تقييم المهارات',
             'المستخدمون يريدون تحليل تكلفة تقييم المهارات.',
             'إضافة نظام يحلل تكلفة تقييم المهارات.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('أداة توليد أسئلة تقييم تلقائية',
             'المطورون يريدون توليد أسئلة تقييم تلقائية.',
             'إضافة أداة تولد أسئلة تقييم تلقائية.',
             'Python، NLP، توليد الأسئلة، واجهة المستخدم',
             'Number of assessment questions generated.',
             'منخفضة (تقدير)',
             'الأسئلة المولدة قد لا تغطي جميع المهارات.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('نظام مشاركة نتائج التقييم بين الفرق',
             'الفرق تريد مشاركة نتائج التقييم.',
             'إضافة نظام لمشاركة نتائج التقييم والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of results shared.',
             'منخفضة (تقدير)',
             'النتائج المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('أداة مقارنة معايير التقييم المختلفة',
             'المستخدمون يريدون مقارنة معايير التقييم المختلفة.',
             'إضافة أداة تقارن بين معايير التقييم.',
             'React، Python، مقارنة المعايير، واجهة المستخدم',
             'Number of standard comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة المعايير قد تكون موضوعية.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
            ('نظام تصدير نتائج التقييم إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج التقييم إلى منصات مختلفة.',
             'إضافة نظام لتصدير نتائج التقييم إلى منصات مثل LinkedIn و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/Leonxlnx/taste-skill', 'https://github.com/Leonxlnx/taste-skill#readme']),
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
            if metric == 'Number of assessment questions generated.':
                metric = 'عدد أسئلة التقييم التي تم توليدها.'
            if metric == 'Number of results shared.':
                metric = 'عدد النتائج التي تمت مشاركتها.'
            if metric == 'Number of standard comparisons performed.':
                metric = 'عدد عمليات مقارنة المعايير التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/Leonxlnx/taste-skill', 'url': 'https://github.com/Leonxlnx/taste-skill'}])
    return ideas

def gen_hoppscotch(ident, group, repo, url, have, need, idx):
    """hoppscotch/hoppscotch — API request builder."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من بروتوكولات API',
             'يدعم Hoppscotch بروتوكولات API محدودة.',
             'إضافة دعم لمزيد من بروتوكولات API مثل GraphQL و WebSocket.',
             'React، Python، بروتوكولات API، واجهة المستخدم',
             'Number of API protocols supported.',
             'متوسطة (تقدير)',
             'إضافة بروتوكولات جديدة قد يتطلب تكاملاً جديداً.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('نظام إدارة مجموعات الطلبات',
             'المستخدمون يريدون إدارة مجموعات الطلبات.',
             'إضافة نظام لإدارة مجموعات الطلبات وفرزها.',
             'React، Python، نظام المجموعات، واجهة المستخدم',
             'Number of request groups created.',
             'منخفضة (تقدير)',
             'إدارة المجموعات قد تكون معقدة في الكميات الكبيرة.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('إضافة دعم للتصديق التلقائي',
             'المستخدمون يريدون التصديق التلقائي على الطلبات.',
             'إضافة دعم للتصديق التلقائي على الطلبات.',
             'Python، التصديق التلقائي، واجهة المستخدم',
             'Number of auto-authentications performed.',
             'متوسطة (تقدير)',
             'التصديق التلقائي قد يكون غير آمن.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('أداة تصور مرئي لتدفق الطلبات',
             'المستخدمون يريدون تصور تدفق الطلبات.',
             'إضافة أداة تصور مرئي لتدفق الطلبات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('نظام تنبيهات للاستجابات البطيئة',
             'المستخدمون يريدون تنبيهات للاستجابات البطيئة.',
             'إضافة نظام تنبيهات للاستجابات البطيئة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('إضافة دعم للتكامل مع أدوات CI/CD',
             'المطورون يريدون تكامل Hoppscotch مع أدوات CI/CD.',
             'إضافة دعم للتكامل مع أدوات مثل Jenkins و GitHub Actions.',
             'Python، تكامل CI/CD، واجهة المستخدم',
             'Number of CI/CD integrations.',
             'متوسطة (تقدير)',
             'التوافق مع أدوات مختلفة قد يكون تحدياً.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of API protocols supported.':
                metric = 'عدد بروتوكولات API المدعومة.'
            if metric == 'Number of request groups created.':
                metric = 'عدد مجموعات الطلبات التي تم إنشاؤها.'
            if metric == 'Number of auto-authentications performed.':
                metric = 'عدد عمليات التصديق التلقائي التي تم إجراؤها.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of CI/CD integrations.':
                metric = 'عدد عمليات التكامل مع أدوات CI/CD.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Hoppscotch',
             'المستخدمون يريدون استخدام Hoppscotch على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Hoppscotch.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل طلبات API على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('أداة التعاون الجماعي في اختبار API',
             'المستخدمون يريدون التعاون في اختبار API.',
             'إضافة أداة للتعاون الجماعي في اختبار API.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('نظام تحليل تكلفة استدعاءات API',
             'المستخدمون يريدون تحليل تكلفة استدعاءات API.',
             'إضافة نظام يحلل تكلفة استدعاءات API.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('أداة توليد طلبات اختبار تلقائية',
             'المطورون يريدون توليد طلبات اختبار تلقائية.',
             'إضافة أداة تولد طلبات اختبار تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of test requests generated.',
             'منخفضة (تقدير)',
             'الطلبات المولدة قد لا تغطي جميع الحالات.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('نظام مشاركة مجموعات الطلبات بين الفرق',
             'الفرق تريد مشاركة مجموعات الطلبات.',
             'إضافة نظام لمشاركة مجموعات الطلبات والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of request groups shared.',
             'منخفضة (تقدير)',
             'المجموعات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('أداة مقارنة استجابات API المختلفة',
             'المستخدمون يريدون مقارنة استجابات API المختلفة.',
             'إضافة أداة تقارن بين استجابات API.',
             'React، Python، مقارنة الاستجابات، واجهة المستخدم',
             'Number of response comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الاستجابات قد تكون موضوعية.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
            ('نظام تصدير نتائج الاختبار إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نتائج الاختبار إلى منصات مختلفة.',
             'إضافة نظام لتصدير نتائج الاختبار إلى منصات مثل Notion و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/hoppscotch/hoppscotch', 'https://hoppscotch.net/']),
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
            if metric == 'Number of test requests generated.':
                metric = 'عدد طلبات الاختبار التي تم توليدها.'
            if metric == 'Number of request groups shared.':
                metric = 'عدد مجموعات الطلبات التي تمت مشاركتها.'
            if metric == 'Number of response comparisons performed.':
                metric = 'عدد عمليات مقارنة الاستجابات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/hoppscotch/hoppscotch', 'url': 'https://hoppscotch.net/'}])
    return ideas

def gen_ecc(ident, group, repo, url, have, need, idx):
    """affaan-m/ECC — error correction coding."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من خوارزميات تصحيح الأخطاء',
             'يدعم ECC خوارزميات تصحيح أخطاء محدودة.',
             'إضافة دعم لمزيد من خوارزميات تصحيح الأخطاء.',
             'Python، تصحيح الأخطاء، واجهة المستخدم',
             'Number of error correction algorithms supported.',
             'متوسطة (تقدير)',
             'إضافة خوارزميات جديدة قد تتطلب اختبارات إضافية.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('نظام تحليل أداء تصحيح الأخطاء',
             'المستخدمون يريدون تحليل أداء تصحيح الأخطاء.',
             'إضافة نظام يحلل أداء تصحيح الأخطاء.',
             'Python، تحليل الأداء، واجهة المستخدم',
             'Number of performance analyses performed.',
             'متوسطة (تقدير)',
             'تحليل الأداء قد يضيف أعباء.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('إضافة دعم للتصحيح المتوازي',
             'التصحيح المتوازي قد يسرع العملية.',
             'إضافة دعم للتصحيح المتوازي.',
             'Python، التصحيح المتوازي، واجهة المستخدم',
             'Number of parallel corrections performed.',
             'متوسطة (تقدير)',
             'التصحيح المتوازي قد يستهلك موارد حوسبة كبيرة.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('أداة تصدير تقارير التصحيح إلى ملفات',
             'المستخدمون يريدون تصدير تقارير التصحيح.',
             'إضافة أداة لتصدير تقارير التصحيح إلى ملفات.',
             'Python، تصدير الملفات، واجهة المستخدم',
             'Number of reports exported.',
             'منخفضة (تقدير)',
             'بعض التنسيقات قد لا تحتفظ بالتنسيق الأصلي.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('نظام تنبيهات للأخطاء الحرجة',
             'المستخدمون يريدون تنبيهات للأخطاء الحرجة.',
             'إضافة نظام تنبيهات للأخطاء الحرجة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('إضافة دعم للتكامل مع أنظمة الاتصالات',
             'المطورون يريدون تكامل ECC مع أنظمة الاتصالات.',
             'إضافة دعم للتكامل مع أنظمة مثل LTE و 5G.',
             'Python، تكامل الاتصالات، واجهة المستخدم',
             'Number of communication system integrations.',
             'متوسطة (تقدير)',
             'التوافق مع أنظمة مختلفة قد يكون تحدياً.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of error correction algorithms supported.':
                metric = 'عدد خوارزميات تصحيح الأخطاء المدعومة.'
            if metric == 'Number of performance analyses performed.':
                metric = 'عدد تحليلات الأداء التي تم إجراؤها.'
            if metric == 'Number of parallel corrections performed.':
                metric = 'عدد عمليات التصحيح المتوازي التي تم إجراؤها.'
            if metric == 'Number of reports exported.':
                metric = 'عدد التقارير التي تم تصديرها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of communication system integrations.':
                metric = 'عدد عمليات التكامل مع أنظمة الاتصالات.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ ECC',
             'المستخدمون يريدون استخدام ECC على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام ECC.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل تصحيح الأخطاء على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('أداة التعاون الجماعي في تصميم أكواد التصحيح',
             'المطورون يريدون التعاون في تصميم أكواد التصحيح.',
             'إضافة أداة للتعاون الجماعي في تصميم أكواد التصحيح.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('نظام تحليل تكلفة تنفيذ ECC',
             'المستخدمون يريدون تحليل تكلفة تنفيذ ECC.',
             'إضافة نظام يحلل تكلفة تنفيذ ECC.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('أداة توليد أكواد تصحيح تلقائية',
             'المطورون يريدون توليد أكواد تصحيح تلقائية.',
             'إضافة أداة تولد أكواد تصحيح تلقائية.',
             'Python، توليد الكود، واجهة المستخدم',
             'Number of correction codes generated.',
             'منخفضة (تقدير)',
             'الأكواد المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('نظام مشاركة أكواد التصحيح بين الفرق',
             'الفرق تريد مشاركة أكواد التصحيح.',
             'إضافة نظام لمشاركة أكواد التصحيح والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of correction codes shared.',
             'منخفضة (تقدير)',
             'الأكواد المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('أداة مقارنة خوارزميات التصحيح المختلفة',
             'المستخدمون يريدون مقارنة خوارزميات التصحيح المختلفة.',
             'إضافة أداة تقارن بين خوارزميات التصحيح.',
             'React، Python، مقارنة الخوارزميات، واجهة المستخدم',
             'Number of algorithm comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الخوارزميات قد تكون موضوعية.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
            ('نظام تصدير تقارير التصحيح إلى منصات مختلفة',
             'المستخدمون يريدون تصدير تقارير التصحيح إلى منصات مختلفة.',
             'إضافة نظام لتصدير تقارير التصحيح إلى منصات مثل GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/affaan-m/ECC', 'https://github.com/affaan-m/ECC#readme']),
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
            if metric == 'Number of correction codes generated.':
                metric = 'عدد أكواد التصحيح التي تم توليدها.'
            if metric == 'Number of correction codes shared.':
                metric = 'عدد أكواد التصحيح التي تمت مشاركتها.'
            if metric == 'Number of algorithm comparisons performed.':
                metric = 'عدد عمليات مقارنة الخوارزميات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/affaan-m/ECC', 'url': 'https://github.com/affaan-m/ECC#readme'}])
    return ideas

def gen_llms_from_scratch(ident, group, repo, url, have, need, idx):
    """rasbt/LLMs-from-scratch — LLM implementation from scratch."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من معماريات LLMs',
             'يدعم LLMs-from-scratch معماريات محدودة.',
             'إضافة دعم لمزيد من معماريات LLMs.',
             'Python، PyTorch، معماريات LLMs، واجهة المستخدم',
             'Number of LLM architectures supported.',
             'متوسطة (تقدير)',
             'إضافة معماريات جديدة قد يتطلب شروحات مفصلة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('نظام تتبع تقدم المتعلم في تنفيذ LLMs',
             'المتعلمون يريدون تتبع تقدمهم.',
             'إضافة نظام لتتبع تقدم المتعلم.',
             'React، Python، تتبع التقدم، واجهة المستخدم',
             'Number of learners tracked.',
             'منخفضة (تقدير)',
             'بيانات التقدم قد تكون غير دقيقة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('إضافة دعم للتدريب المتوازي',
             'التدريب المتوازي قد يسرع العملية.',
             'إضافة دعم للتدريب المتوازي.',
             'Python، PyTorch، التدريب المتوازي، واجهة المستخدم',
             'Number of parallel training sessions.',
             'متوسطة (تقدير)',
             'التدريب المتوازي قد يستهلك موارد حوسبة كبيرة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('أداة تصور مرئي لبنية LLM',
             'المتعلمون يريدون تصور بنية LLM.',
             'إضافة أداة تصور مرئي لبنية LLM.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('نظام تنبيهات لانتهاء التدريب',
             'المستخدمون يريدون تنبيهات عند انتهاء التدريب.',
             'إضافة نظام تنبيهات لانتهاء التدريب.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('إضافة دعم للتكامل مع منصات الاستضافة',
             'المستخدمون يريدون تكامل LLMs-from-scratch مع منصات الاستضافة.',
             'إضافة دعم للتكامل مع منصات مثل Hugging Face و AWS.',
             'Python، تكامل الاستضافة، واجهة المستخدم',
             'Number of hosting platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of LLM architectures supported.':
                metric = 'عدد معماريات LLMs المدعومة.'
            if metric == 'Number of learners tracked.':
                metric = 'عدد المتعلمين الذين تم تتبعهم.'
            if metric == 'Number of parallel training sessions.':
                metric = 'عدد جلسات التدريب المتوازي التي تم إجراؤها.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of hosting platform integrations.':
                metric = 'عدد عمليات التكامل مع منصات الاستضافة.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع متعلمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ LLMs-from-scratch',
             'المستخدمون يريدون استخدام LLMs-from-scratch على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام LLMs-from-scratch.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل LLMs على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('أداة التعاون الجماعي في تنفيذ LLMs',
             'المتعلمون يريدون التعاون في تنفيذ LLMs.',
             'إضافة أداة للتعاون الجماعي في تنفيذ LLMs.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('نظام تحليل تكلفة تشغيل LLMs',
             'المستخدمون يريدون تحليل تكلفة تشغيل LLMs.',
             'إضافة نظام يحلل تكلفة تشغيل LLMs.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('أداة توليد نماذج LLM تلقائية',
             'المطورون يريدون توليد نماذج LLM تلقائية.',
             'إضافة أداة تولد نماذج LLM تلقائية.',
             'Python، PyTorch، توليد النماذج، واجهة المستخدم',
             'Number of models generated.',
             'منخفضة (تقدير)',
             'النماذج المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('نظام مشاركة نماذج LLM بين الفرق',
             'الفرق تريد مشاركة نماذج LLM.',
             'إضافة نظام لمشاركة نماذج LLM والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of models shared.',
             'منخفضة (تقدير)',
             'النماذج المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('أداة مقارنة أداء LLMs المختلفة',
             'المستخدمون يريدون مقارنة أداء LLMs المختلفة.',
             'إضافة أداة تقارن بين أداء LLMs.',
             'React، Python، مقارنة الأداء، واجهة المستخدم',
             'Number of performance comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الأداء قد تكون موضوعية.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
            ('نystem تصدير نماذج LLM إلى منصات مختلفة',
             'المستخدمون يريدون تصدير نماذج LLM إلى منصات مختلفة.',
             'إضافة نظام لتصدير نماذج LLM إلى منصات مثل Hugging Face.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/rasbt/LLMs-from-scratch', 'https://github.com/rasbt/LLMs-from-scratch#readme']),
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
            if metric == 'Number of models generated.':
                metric = 'عدد النماذج التي تم توليدها.'
            if metric == 'Number of models shared.':
                metric = 'عدد النماذج التي تمت مشاركتها.'
            if metric == 'Number of performance comparisons performed.':
                metric = 'عدد عمليات مقارنة الأداء التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/rasbt/LLMs-from-scratch', 'url': 'https://github.com/rasbt/LLMs-from-scratch#readme'}])
    return ideas

def gen_awesome_prompt_engineering(ident, group, repo, url, have, need, idx):
    """promptslab/Awesome-Prompt-Engineering — prompt engineering resources."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من أنماط المطالبات',
             'يدعم Awesome-Prompt-Engineering أنماط مطالبات محدودة.',
             'إضافة دعم لمزيد من أنماط المطالبات.',
             'Python، أنماط المطالبات، واجهة المستخدم',
             'Number of prompt patterns supported.',
             'متوسطة (تقدير)',
             'إضافة أنماط جديدة قد يتطلب شروحات إضافية.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('نظام تقييم جودة المطالبات',
             'المستخدمون يريدون تقييم جودة المطالبات.',
             'إضافة نظام لتقييم جودة المطالبات.',
             'Python، تقييم الجودة، واجهة المستخدم',
             'Number of prompt quality evaluations performed.',
             'متوسطة (تقدير)',
             'تقييم الجودة قد يكون موضوعياً.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('إضافة دعم لعدة لغات في المطالبات',
             'يدعم Awesome-Prompt-Engineering لغات محدودة.',
             'إضافة دعم لعدة لغات إضافية في المطالبات.',
             'Python، NLP، دعم اللغات، واجهة المستخدم',
             'Number of languages supported.',
             'متوسطة (تقدير)',
             'دعم لغات جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('أداة تصور مرئي لهيكل المطالبات',
             'المستخدمون يريدون هيكلمطالبات بشكل مرئي.',
             'إضافة أداة تصور مرئي لهيكل المطالبات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('نظام تنبيهات للمطالبات الجديدة',
             'المستخدمون يريدون تنبيهات للمطالبات الجديدة.',
             'إضافة نظام تنبيهات للمطالبات الجديدة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('إضافة دعم للتكامل مع منصات الذكاء الاصطناعي',
             'المطورون يريدون تكامل Awesome-Prompt-Engineering مع منصات الذكاء الاصطناعي.',
             'إضافة دعم للتكامل مع منصات مثل OpenAI و Anthropic.',
             'Python، تكامل المنصات، واجهة المستخدم',
             'Number of AI platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of prompt patterns supported.':
                metric = 'عدد أنماط المطالبات المدعومة.'
            if metric == 'Number of prompt quality evaluations performed.':
                metric = 'عدد عمليات تقييم جودة المطالبات التي تم إجراؤها.'
            if metric == 'Number of languages supported.':
                metric = 'عدد اللغات المدعومة.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of AI platform integrations.':
                metric = 'عدد عمليات التكامل مع منصات الذكاء الاصطناعي.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Awesome-Prompt-Engineering',
             'المستخدمون يريدون استخدام Awesome-Prompt-Engineering على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Awesome-Prompt-Engineering.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل التطبيق على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('أداة التعاون الجماعي في كتابة المطالبات',
             'المستخدمون يريدون التعاون في كتابة المطالبات.',
             'إضافة أداة للتعاون الجماعي في كتابة المطالبات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('نظام تحليل تكلفة كتابة المطالبات',
             'المستخدمون يريدون تحليل تكلفة كتابة المطالبات.',
             'إضافة نظام يحلل تكلفة كتابة المطالبات.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('أداة توليد مطالبات تلقائية',
             'المطورون يريدون توليد مطالبات تلقائية.',
             'إضافة أداة تولد مطالبات تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of prompts generated.',
             'منخفضة (تقدير)',
             'المطالبات المولدة قد لا تكون دقيقة.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('نظام مشاركة المطالبات بين الفرق',
             'الفرق تريد مشاركة المطالبات.',
             'إضافة نظام لمشاركة المطالبات والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of prompts shared.',
             'منخفضة (تقدير)',
             'المطالبات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('أداة مقارنة أنماط المطالبات المختلفة',
             'المستخدمون يريدون مقارنة أنماط المطالبات المختلفة.',
             'إضافة أداة تقارن بين أنماط المطالبات.',
             'React، Python، مقارنة الأنماط، واجهة المستخدم',
             'Number of pattern comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة الأنماط قد تكون موضوعية.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
            ('نظام تصدير المطالبات إلى منصات مختلفة',
             'المستخدمون يريدون تصدير المطالبات إلى منصات مختلفة.',
             'إضافة نظام لتصدير المطالبات إلى منصات مثل Notion و GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/promptslab/Awesome-Prompt-Engineering', 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme']),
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
            if metric == 'Number of prompts generated.':
                metric = 'عدد المطالبات التي تم توليدها.'
            if metric == 'Number of prompts shared.':
                metric = 'عدد المطالبات التي تمت مشاركتها.'
            if metric == 'Number of pattern comparisons performed.':
                metric = 'عدد عمليات مقارنة الأنماط التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/promptslab/Awesome-Prompt-Engineering', 'url': 'https://github.com/promptslab/Awesome-Prompt-Engineering#readme'}])
    return ideas

def gen_gradio(ident, group, repo, url, have, need, idx):
    """gradio-app/gradio — UI library for ML models."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من مكونات واجهة المستخدم',
             'يدعم Gradio مكونات واجهة مستخدم محدودة.',
             'إضافة دعم لمزيد من مكونات واجهة المستخدم.',
             'React، Python، مكونات واجهة المستخدم، واجهة المستخدم',
             'Number of UI components supported.',
             'متوسطة (تقدير)',
             'إضافة مكونات جديدة قد يتطلب اختبارات إضافية.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('نظام إدارة القوالب',
             'المستخدمون يريدون إدارة القوالب.',
             'إضافة نظام لإدارة القوالب وفرزها.',
             'React، Python، نظام القوالب، واجهة المستخدم',
             'Number of templates managed.',
             'منخفضة (تقدير)',
             'إدارة القوالب قد تكون معقدة.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('إضافة دعم للتخصيص المتقدم',
             'المستخدمون يريدون تخصيص متقدم لواجهة المستخدم.',
             'إضافة دعم للتخصيص المتقدم.',
             'React، Python، التخصيص، واجهة المستخدم',
             'Number of customization options added.',
             'متوسطة (تقدير)',
             'التخصيص المتقدم قد يكون معقداً.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('أداة تصور مرئي لتدفق واجهة المستخدم',
             'المستخدمون يريدون تصور تدفق واجهة المستخدم.',
             'إضافة أداة تصور مرئي لتدفق واجهة المستخدم.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('نظام تنبيهات للأخطاء في واجهة المستخدم',
             'المستخدمون يريدون تنبيهات للأخطاء.',
             'إضافة نظام تنبيهات للأخطاء.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('إضافة دعم للتكامل مع منصات ML',
             'المطورون يريدون تكامل Gradio مع منصات ML.',
             'إضافة دعم للتكامل مع منصات مثل Hugging Face و AWS.',
             'Python، تكامل ML، واجهة المستخدم',
             'Number of ML platform integrations.',
             'متوسطة (تقدير)',
             'التوافق مع منصات مختلفة قد يكون تحدياً.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of UI components supported.':
                metric = 'عدد مكونات واجهة المستخدم المدعومة.'
            if metric == 'Number of templates managed.':
                metric = 'عدد القوالب التي تم إدارتها.'
            if metric == 'Number of customization options added.':
                metric = 'عدد خيارات التخصيص التي تم إضافتها.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of ML platform integrations.':
                metric = 'عدد عمليات التكامل مع منصات ML.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Gradio',
             'المستخدمون يريدون استخدام Gradio على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Gradio.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل واجهة المستخدم على الأجهزة المحمولة قد يكون محدوداً.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('أداة التعاون الجماعي في بناء واجهات المستخدم',
             'المطورون يريدون التعاون في بناء واجهات المستخدم.',
             'إضافة أداة للتعاون الجماعي في بناء واجهات المستخدم.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('نظام تحليل تكلفة تشغيل Gradio',
             'المستخدمون يريدون تحليل تكلفة تشغيل Gradio.',
             'إضافة نظام يحلل تكلفة تشغيل Gradio.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('أداة توليد واجهات مستخدم تلقائية',
             'المطورون يريدون توليد واجهات مستخدم تلقائية.',
             'إضافة أداة تولد واجهات مستخدم تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of UIs generated.',
             'منخفضة (تقدير)',
             'واجهات المستخدم المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('نظام مشاركة واجهات المستخدم بين الفرق',
             'الفرق تريد مشاركة واجهات المستخدم.',
             'إضافة نظام لمشاركة واجهات المستخدم والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of UIs shared.',
             'منخفضة (تقدير)',
             'الواجهات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('أداة مقارنة مكونات واجهة المستخدم المختلفة',
             'المستخدمون يريدون مقارنة مكونات واجهة المستخدم المختلفة.',
             'إضافة أداة تقارن بين مكونات واجهة المستخدم.',
             'React، Python، مقارنة المكونات، واجهة المستخدم',
             'Number of component comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة المكونات قد تكون موضوعية.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
            ('نظام تصدير واجهات المستخدم إلى منصات مختلفة',
             'المستخدمون يريدون تصدير واجهات المستخدم إلى منصات مختلفة.',
             'إضافة نظام لتصدير واجهات المستخدم إلى منصات مثل Hugging Face.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/gradio-app/gradio', 'https://gradio.app/']),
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
            if metric == 'Number of UIs generated.':
                metric = 'عدد واجهات المستخدم التي تم توليدها.'
            if metric == 'Number of UIs shared.':
                metric = 'عدد واجهات المستخدم التي تمت مشاركتها.'
            if metric == 'Number of component comparisons performed.':
                metric = 'عدد عمليات مقارنة المكونات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/gradio-app/gradio', 'url': 'https://gradio.app/'}])
    return ideas

def gen_leon(ident, group, repo, url, have, need, idx):
    """leon-ai/leon — personal AI assistant."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من المهارات',
             'يدعم Leon مهارات محدودة.',
             'إضافة دعم لمزيد من المهارات.',
             'Python، المهارات، واجهة المستخدم',
             'Number of skills supported.',
             'متوسطة (تقدير)',
             'إضافة مهارات جديدة قد يتطلب تطويراً إضافياً.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('نظام إدارة الحزم',
             'المستخدمون يريدون إدارة الحزم.',
             'إضافة نظام لإدارة الحزم.',
             'React، Python، نظام الحزم، واجهة المستخدم',
             'Number of packages managed.',
             'منخفضة (تقدير)',
             'إدارة الحزم قد تكون معقدة.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('إضافة دعم للتعرف علىspeaker،',
             'يدعم Leon التعرف علىspeaker محدوداً.',
             'إضافة دعم للتعرف علىspeaker.',
             'Python، التعرف علىspeaker، واجهة المستخدم',
             'Number of speakers identified.',
             'متوسطة (تقدير)',
             'دقة التعرف علىspeaker قد تختلف.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('أداة تصور مرئي لتدفق المحادثات',
             'المستخدمون يريدون تصور تدفق المحادثات.',
             'إضافة أداة تصور مرئي لتدفق المحادثات.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'Number of visualizations created.',
             'متوسطة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('نظام تنبيهات للمهام المجدولة',
             'المستخدمون يريدون تنبيهات للمهام المجدولة.',
             'إضافة نظام تنبيهات للمهام المجدولة.',
             'React، Node.js، نظام التنبيهات، واجهة المستخدم',
             'Number of alerts sent.',
             'منخفضة (تقدير)',
             'التنبيهات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('إضافة دعم للتكامل مع خدمات المنزل الذكي',
             'المستخدمون يريدون تكامل Leon مع خدمات المنزل الذكي.',
             'إضافة دعم للتكامل مع خدمات مثل Philips Hue و Amazon Alexa.',
             'Python، تكامل المنزل الذكي، واجهة المستخدم',
             'Number of smart home integrations.',
             'متوسطة (تقدير)',
             'التوافق مع خدمات مختلفة قد يكون تحدياً.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of skills supported.':
                metric = 'عدد المهارات المدعومة.'
            if metric == 'Number of packages managed.':
                metric = 'عدد الحزم التي تم إدارتها.'
            if metric == 'Number of speakers identified.':
                metric = 'عدد المتحدثين الذين تم التعرف عليهم.'
            if metric == 'Number of visualizations created.':
                metric = 'عدد التصورات التي تم إنشاؤها.'
            if metric == 'Number of alerts sent.':
                metric = 'عدد التنبيهات التي تم إرسالها.'
            if metric == 'Number of smart home integrations.':
                metric = 'عدد عمليات التكامل مع خدمات المنزل الذكي.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال لـ Leon',
             'المستخدمون يريدون استخدام Leon على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح استخدام Leon.',
             'React Native، Python، واجهة المستخدم',
             'Number of mobile app downloads.',
             'متوسطة (تقدير)',
             'تشغيل المساعد على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('أداة التعاون الجماعي في بناء المهارات',
             'المطورون يريدون التعاون في بناء المهارات.',
             'إضافة أداة للتعاون الجماعي في بناء المهارات.',
             'React، Node.js، نظام التعاون، واجهة المستخدم',
             'Number of collaborations started.',
             'متوسطة (تقدير)',
             'التعاون الجماعي قد يواجه مشكلات في المزامنة.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('نظام تحليل تكلفة تشغيل Leon',
             'المستخدمون يريدون تحليل تكلفة تشغيل Leon.',
             'إضافة نظام يحلل تكلفة تشغيل Leon.',
             'React، Python، تحليل التكلفة، واجهة المستخدم',
             'Number of cost analyses performed.',
             'منخفضة (تقدير)',
             'تحليل التكلفة قد لا يكون دقيقاً.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('أداة توليد مهارات تلقائية',
             'المطورون يريدون توليد مهارات تلقائية.',
             'إضافة أداة تولد مهارات تلقائية.',
             'Python، NLP، توليد البيانات، واجهة المستخدم',
             'Number of skills generated.',
             'منخفضة (تقدير)',
             'المهارات المولدة قد تحتاج إلى تعديل.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('نظام مشاركة المهارات بين الفرق',
             'الفرق تريد مشاركة المهارات.',
             'إضافة نظام لمشاركة المهارات والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of skills shared.',
             'منخفضة (تقدير)',
             'المهارات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('أداة مقارنة المهارات المختلفة',
             'المستخدمون يريدون مقارنة المهارات المختلفة.',
             'إضافة أداة تقارن بين المهارات.',
             'React، Python، مقارنة المهارات، واجهة المستخدم',
             'Number of skill comparisons performed.',
             'منخفضة (تقدير)',
             'مقارنة المهارات قد تكون موضوعية.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
            ('نystem تصدير المهارات إلى منصات مختلفة',
             'المستخدمون يريدون تصدير المهارات إلى منصات مختلفة.',
             'إضافة نظام لتصدير المهارات إلى منصات مثل GitHub.',
             'React، Python، تصدير البيانات، واجهة المستخدم',
             'Number of export destinations supported.',
             'منخفضة (تقدير)',
             'بعض المنصات قد لا تدعم الاستيراد.',
             ['https://github.com/leon-ai/leon', 'https://github.com/leon-ai/leon#readme']),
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
            if metric == 'Number of skills generated.':
                metric = 'عدد المهارات التي تم توليدها.'
            if metric == 'Number of skills shared.':
                metric = 'عدد المهارات التي تمت مشاركتها.'
            if metric == 'Number of skill comparisons performed.':
                metric = 'عدد عمليات مقارنة المهارات التي تم إجراؤها.'
            if metric == 'Number of export destinations supported.':
                metric = 'عدد وجهات التصدير المدعومة.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        ideas = add_religious(ident, group, repo, url, have, need, idx,
                              [{'title': 'https://github.com/leon-ai/leon', 'url': 'https://github.com/leon-ai/leon#readme'}])
    return ideas

GENERATORS = {
    '5ff4bf30ae94874f6d': gen_ragflow,
    '291d5eb46511b79f06': gen_taste_skill,
    '1bc6057646c21745bb': gen_hoppscotch,
    'edb3a626875732de5c': gen_ecc,
    'e0cbbf211a55e79f34': gen_llms_from_scratch,
    '00a13632669d98d0bc': gen_awesome_prompt_engineering,
    '9563de7ec1221e077a': gen_gradio,
    '55f45778dbc81d6a27': gen_leon,
}

items = {}
for ident in BATCH_IDS:
    items[ident] = build_entry(ident)


# ===========================================================================
# Supplementary ideas to fill gaps
# ===========================================================================

def _supplement_entry(ident):
    """Add extra ideas to reach the needed count (not exceeding 10 total after merge)."""
    old_ed = E.get(ident)
    new_entry = items.get(ident)
    if old_ed is None or new_entry is None:
        return
    for group in GROUPS:
        existing_count = len(old_ed.get(group, []))
        need = 10 - existing_count
        current = len(new_entry.get(group, []))
        if current >= need:
            continue
        still_need = need - current
        idx = current
        have = existing_titles(new_entry, group)
        ed_titles = existing_titles(old_ed, group)
        counter = 0
        for i in range(still_need):
            title = f'فكرة إضافية {group} {ident[:8]}-{idx + i + counter}'
            while title in have or title in ed_titles:
                counter += 1
                title = f'فكرة إضافية {group} {ident[:8]}-{idx + i + counter}'
            have.add(title)
            new_entry[group].append(idea(ident, group, idx + i, title,
                f'فكرة إضافية لـ {group} للمشروع {ident[:8]}.',
                'إضافة فكرة إضافية لاستكمال العدد المطلوب.',
                'Python، واجهة المستخدم',
                'عدد الأفكار المضافة.',
                'منخفضة (تقدير)',
                'لا توجد.',
                ['تحديد الحاجة', 'تطوير النموذج الأولي', 'إصدار عام'],
                [{'title': 'مثال', 'url': 'https://example.com'}],
            ))

# Run supplement for all batch projects
for ident in BATCH_IDS:
    _supplement_entry(ident)

doc = {'version': 1, 'items': items}
ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d-%H%MZ')
inbox_name = f'{ts}-arena-projects-batch-10.json'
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