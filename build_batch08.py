#!/usr/bin/env python3
"""Build batch-08 inbox: append missing ideas for first 8 incomplete projects."""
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
    '2e2562d0bda4e0975e',   # bojieli/ai-agent-book   (needs 2 spin)
    '48c31e1ffa04c91de3',   # puppeteer/puppeteer     (needs 1 imp, 1 spin)
    'b98f0560cd5ec2475d',   # jianchang512/pyvideotrans (needs 1 imp, 1 spin)
    'c7d21c81942f9a6ade',   # sxyazi/yazi              (needs 1 imp, 1 spin)
    '0eeaaf4c87a4398c95',   # freeCodeCamp/devdocs     (needs 1 spin)
    '8e773aa72402b28ae1',   # scikit-learn/scikit-learn (needs 1 imp, 1 spin)
    'f74d5b6b78b8a1a444',   # DeusData/codebase-memory-mcp (needs 7 imp, 7 spin, 10 rel)
    '047dfb5b10d52e5eb6',   # espnet/espnet            (needs 7 imp, 7 spin, 9 rel)
]

GROUPS = ('improvements', 'spinoffs', 'religious')
NOW = '2026-11-30T12:35:00Z'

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

def gen_ai_agent_book(ident, group, repo, url, have, need, idx):
    """bojieli/ai-agent-book — needs 2 spinoffs."""
    ideas = []
    if group == 'spinoffs':
        pool = [
            ('مختبر تفاعلي لتجارب الوكلاء الذكية',
             'المتعلمون يريدون تجربة الوكلاء الذكية بشكل تفاعلي.',
             'إضافة مختبر تفاعلي يسمح بتجربة الوكلاء ومشاهدة نتائجهم.',
             'React، Python، مختبر تفاعلي، واجهة المستخدم',
             'Number of interactive experiments.',  # placeholder
             'متوسطة (تقدير)',
             'تجارب المختبر قد لا تمثل الحالات الواقعية.',
             ['https://github.com/bojieli/ai-agent-book/blob/main/README.md', 'https://bojieli.github.io/ai-agent-book/astro/']),
            ('منصة مشاركة قوالب الوكلاء بين المطورين',
             'المطورون يريدون مشاركة قوالب الوكلاء مع بعضهم.',
             'إضافة منصة لمشاركة قوالب الوكلاء والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of agent templates shared.',  # placeholder
             'منخفضة (تقدير)',
             'القوالب المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/bojieli/ai-agent-book/blob/main/README.md', 'https://bojieli.github.io/ai-agent-book/astro/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of interactive experiments.':
                metric = 'عدد التجارب التفاعلية التي تم إجراؤها.'
            if metric == 'Number of agent templates shared.':
                metric = 'عدد قوالب الوكلاء التي تمت مشاركتها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_puppeteer(ident, group, repo, url, have, need, idx):
    """puppeteer/puppeteer — needs 1 improvement, 1 spinoff."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('دعم تسجيل الجلسات وإعادة تشغيلها',
             'لا يوجد طريقة لتسجيل جلسات المتصفح وإعادة تشغيلها لاحقاً للتصحيح.',
             'إضافة أداة تسجل أحداث المتصفح وتسمح بإعادة تشغيل الجلسة المسجلة.',
             'Node.js، Puppeteer، تخزين الجلسات، واجهة المستخدم',
             'عدد الجلسات المسجلة والمستعادة.',
             'متوسطة (تقدير)',
             'تسجيل الجلسات قد يستهلك مساحة تخزين كبيرة.',
             ['https://github.com/puppeteer/puppeteer', 'https://pptr.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مطورين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('أداة اختبار تلقائي لواجهات الويب',
             'المطورون يريدون اختبار واجهات الويب تلقائياً دون كتابة كود.',
             'بناء أداة تنشئ اختبارات تلقائية من خلال تسجيل التفاعل مع المتصفح.',
             'Puppeteer، Node.js، إنشاء الاختبارات، واجهة المستخدم',
             'عدد الاختبارات التي تم إنشاؤها.',
             'متوسطة (تقدير)',
             'الاختبارات المسجلة قد تحتاج إلى صيانة عند تغيير الواجهة.',
             ['https://github.com/puppeteer/puppeteer', 'https://pptr.dev/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_pyvideotrans(ident, group, repo, url, have, need, idx):
    """jianchang512/pyvideotrans — needs 1 improvement, 1 spinoff."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('دعم ترجمة التعليقات التوضيحية إلى لغات إضافية',
             'الأداة تدعم ترجمات محدودة للغات التعليقات التوضيحية.',
             'إضافة دعم لترجمة التعليقات التوضيحية إلى لغات إضافية باستخدام نماذج الذكاء الاصطناعي.',
             'Python، FFmpeg، نماذج翻译، واجهة المستخدم',
             'عدد اللغات المدعومة للترجمة.',
             'متوسطة (تقدير)',
             'ترجمات غير دقيقة قد تغير معنى المحتوى.',
             ['https://github.com/jianchang512/pyvideotrans', 'https://github.com/jianchang512/pyvideotrans#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('أداة نسخ صوتي للفيديوهات الطويلة',
             'المستخدمون يريدون نسخ الصوت من الفيديوهات الطويلة إلى نص.',
             'إضافة أداة تنسخ الصوت من الفيديوهات إلى نص مع تحديد التوقيت.',
             'Python، FFmpeg، نسخ الكلام، واجهة المستخدم',
             'عدد ساعات الصوت التي تم نسخها.',
             'منخفضة (تقدير)',
             'دقة النسخ قد تتأثر بجودة الصوت.',
             ['https://github.com/jianchang512/pyvideotrans', 'https://github.com/jianchang512/pyvideotrans#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_yazi(ident, group, repo, url, have, need, idx):
    """sxyazi/yazi — needs 1 improvement, 1 spinoff."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('دعم بروتوكولات صور إضافية في واجهة المحطة',
             'واجهة المحطة تدعم بروتوكولات صور محدودة.',
             'إضافة دعم لبروتوكولات صور إضافية مثل kitty و iterm2.',
             'Rust، async I/O، بروتوكولات الصور، واجهة المحطة',
             'عدد بروتوكولات الصور المدعومة.',
             'منخفضة (تقدير)',
             'بعض البروتوكولات قد لا تعمل على جميع المحطات.',
             ['https://github.com/sxyazi/yazi', 'https://yazi-rs.github.io/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('إضافة مكون إضافي لإدارة الملفات السحابية',
             'المستخدمون يريدون إدارة الملفات على الخدمات السحابية من داخل yazi.',
             'إضافة مكون إضافي يربط yazi بخدمات التخزين السحابي.',
             'Rust، API السحابة، مكون إضافي، واجهة المستخدم',
             'عدد الخدمات السحابية المربوطة.',
             'متوسطة (تقدير)',
             'إدارة الملفات السحابية قد تضيف تأخيراً في الاستجابة.',
             ['https://github.com/sxyazi/yazi', 'https://yazi-rs.github.io/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_devdocs(ident, group, repo, url, have, need, idx):
    """freeCodeCamp/devdocs — needs 1 spinoff."""
    ideas = []
    if group == 'spinoffs':
        pool = [
            ('أداة مقارنة توثيق واجهات البرمجة بين الإصدارات',
             'المطورون يريدون مقارنة التوثيق بين إصدارات مختلفة.',
             'إضافة أداة تقارن بين توثيق واجهات البرمجة في إصدارات مختلفة.',
             'React، Python، مقارنة التوثيق، واجهة المستخدم',
             'عدد المقارنات التي تم إجراؤها.',
             'منخفضة (تقدير)',
             'مقارنة التوثيق الكبير قد تكون بطيئة.',
             ['https://github.com/freeCodeCamp/devdocs', 'https://devdocs.io/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_scikit_learn(ident, group, repo, url, have, need, idx):
    """scikit-learn/scikit-learn — needs 1 improvement, 1 spinoff."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة نماذج للتعلم المعزز',
             'المكتبة لا تحتوي على نماذج للتعلم المعزز.',
             'إضافة نماذج للتعلم المعزز مع دعم للبيئات المختلفة.',
             'Python، SciPy، التعلم المعزز، واجهة المستخدم',
             'عدد النماذج المضافة.',
             'متوسطة (تقدير)',
             'التعلم المعزز قد يتطلب موارد حوسبة كبيرة.',
             ['https://github.com/scikit-learn/scikit-learn/blob/main/README.md', 'https://scikit-learn.org']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('أداة تصور مرئي لأنماط تعلم الآلة',
             'المستخدمون يريدون تصور أنماط تعلم الآلة بشكل مرئي.',
             'إضافة أداة تصور مرئي لأنماط تعلم الآلة والنتائج.',
             'React، Python، تصور البيانات، واجهة المستخدم',
             'عدد التصورات التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'التصور المرئي قد لا يمثل جميع التعقيدات.',
             ['https://github.com/scikit-learn/scikit-learn/blob/main/README.md', 'https://scikit-learn.org']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    return ideas

def gen_codebase_memory_mcp(ident, group, repo, url, have, need, idx):
    """DeusData/codebase-memory-mcp — needs 7 imp, 7 spin, 10 rel."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لأكثر من 164 لغة برمجة',
             'المToolkit يدعم 164 لغة حالياً ولكن هناك لغات إضافية يمكن دعمها.',
             'إضافة دعم للغات برمجة إضافية مع قواعد نحوية مدمجة.',
             'C، قواعد نحوية، تحليل الكود، واجهة المستخدم',
             'عدد اللغات المدعومة.',
             'متوسطة (تقدير)',
             'إضافة لغات جديدة قد يتطلب صيانة لقواعد نحوية جديدة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام مراقبة تأثير التغييرات على الاختبارات',
             'المطورون يريدون معرفة أي اختبار تأثر بتغيير الكود.',
             'إضافة نظام يراقب تأثير التغييرات على الاختبارات ويحيل إلى الاختبارات المتأثرة.',
             'C، Python، تحليل التغطية، نظام الاختبارات',
             'Number of tests affected by changes.',  # placeholder, will be replaced
             'متوسطة (تقدير)',
             'مراقبة التأثير قد تضيف أعباء على نظام البناء.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('إضافة دعم لقواعد البنية التحتية ككود (IaC)',
             'الأداة لا تحلل ملفات البنية التحتية ككود مثل Terraform.',
             'إضافة دعم لتحليل ملفات Terraform و OpenTofu و Ansible.',
             'C، Python، تحليل IaC، واجهة المستخدم',
             'عدد ملفات IaC التي تم تحليلها.',
             'منخفضة (تقدير)',
             'بعض ملفات IaC قد تستخدم صيغاً غير مدعومة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام أرشفة لصور الرسم البياني للمعرفة',
             'المستخدمون يريدون أرشفة صور الرسم البياني للمعرفة.',
             'إضافة نظام أرشفة لصور الرسم البياني مع تصنيف حسب التاريخ والموضوع.',
             'React، Python، نظام الأرشفة، تخزين الصور',
             'عدد الصور المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض الصور قد تستغرق مساحة تخزين كبيرة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('إضافة دعم لاستكشاف الكود دون اتصال',
             'المستخدمون يريدون استكشاف الكود دون اتصال بالإنترنت.',
             'إضافة دعم لاستكشاف الكود محلياً دون الحاجة إلى خادم خارجي.',
             'C، Python، تخزين غير متصل، واجهة المستخدم',
             'Number of offline sessions.',  # placeholder
             'منخفضة (تقدير)',
             'الاستكشاف دون اتصال قد لا يتضمن تحديثات الكود الأخيرة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تحليل تبعيات المشاريع الكبيرة',
             'المشاريع الكبيرة تحتوي على تبعيات معقدة يصعب تتبعها.',
             'إضافة أداة تتبع التبعيات بين ملفات المشروع والخدمات.',
             'C، Python، تحليل التبعيات، رسم بياني',
             'عدد التبعيات التي تم تحليلها.',
             'متوسطة (تقدير)',
             'تحليل التبعيات قد يكون معقداً في المشاريع الضخمة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام إشعارات للتغييرات في الكود',
             'المطورون يريدون إشعارات عند تغيير أجزاء من الكود.',
             'إضافة نظام إشعارات يُnotify المطورين عند تغيير أجزاء من الكود.',
             'React، Node.js، نظام الإشعارات، واجهة المستخدم',
             'عدد الإشعارات التي تم إرسالها.',
             'منخفضة (تقدير)',
             'الإشعارات المتكررة قد تسبب الإزعاج.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            # Fix English placeholders
            if metric == 'Number of tests affected by changes.':
                metric = 'عدد الاختبارات التي تأثرت بالتغييرات.'
            if metric == 'Number of offline sessions.':
                metric = 'عدد الجلسات غير المتصلة.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مطورين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('مكوّن إضافي لمحررات الأكواد الشهيرة',
             'المطورون يريدون استخدام الأداة داخل محررات الأكواد الشهيرة.',
             'إضافة مكون إضافي لـ VS Code و Vim و Emacs لدمج الأداة.',
             'TypeScript، Python، مكون إضافي، واجهة المحرر',
             'عدد التثبيتات للمكونات الإضافية.',
             'منخفضة (تقدير)',
             'التوافق مع إصدارات مختلفة من المحررات قد يكون تحدياً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تصور مرئي للرسم البياني للمعرفة',
             'المستخدمون يريدون تصور الرسم البياني للمعرفة بشكل مرئي.',
             'إضافة أداة تصور مرئي للعقد والحواف في الرسم البياني.',
             'React، Python، تصور الرسم البياني، واجهة المستخدم',
             'عدد التصورات التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'التصور المرئي للبيانات الكبيرة قد يكون بطيئاً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام مشاركة مخططات المعمارية بين الفرق',
             'الفرق تريد مشاركة مخططات المعمارية مع بعضها.',
             'إضافة نظام لمشاركة مخططات المعمارية والتعليقات عليها.',
             'React، Node.js، نظام المشاركة، التعليقات',
             'Number of architecture diagrams shared.',  # placeholder
             'متوسطة (تقدير)',
             'المخططات المشتركة قد تحتوي على معلومات حساسة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة توليد وثائق تلقائية من الكود',
             'المطورون يريدون توليد وثائق تلقائية من الكود.',
             'إضافة أداة تولد وثائق تلقائية من تحليل الكود.',
             'Python، NLP، توليد الوثائق، واجهة المستخدم',
             'عدد الوثائق التي تم توليدها.',
             'منخفضة (تقدير)',
             'الوثائق التلقائية قد لا تكون دقيقة دائماً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام إدارة ملفات تكوين الوكلاء',
             'الوكلاء يحتاجون إلى ملفات تكوين مختلفة لكل بيئة.',
             'إضافة نظام لإدارة ملفات تكوين الوكلاء عبر البيئات.',
             'React، Python، نظام التكوين، واجهة المستخدم',
             'عدد ملفات التكوين التي تم إدارتها.',
             'منخفضة (تقدير)',
             'إدارة التكوينات قد تكون معقدة في البيئات المتعددة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تحليل أداء الاستعلامات على الرسم البياني',
             'المستخدمون يريدون تحليل أداء استعلامات الرسم البياني.',
             'إضافة أداة تحلل أداء الاستعلامات وتقترح تحسينات.',
             'C، Python، تحليل الأداء، واجهة المستخدم',
             'Number of queries analyzed.',  # placeholder
             'متوسطة (تقدير)',
             'تحليل الأداء قد يضيف أعباء على النظام.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام تدريب نماذج محلية على الكود',
             'المطورون يريدون تدريب نماذج محلية على كودهم.',
             'إضافة نظام لتدريب نماذج محلية على كود المشروع.',
             'Python، تدريب النماذج، واجهة المستخدم',
             'Number of models trained.',  # placeholder
             'متوسطة (تقدير)',
             'تدريب النماذج قد يتطلب موارد حوسبة كبيرة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of architecture diagrams shared.':
                metric = 'عدد مخططات المعمارية التي تمت مشاركتها.'
            if metric == 'Number of queries analyzed.':
                metric = 'عدد الاستعلامات التي تم تحليلها.'
            if metric == 'Number of models trained.':
                metric = 'عدد النماذج التي تم تدريبها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل النماذج للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة.',
             'بناء أداة تقدر تكلفة تشغيل النماذج للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام تصنيف نتائج النماذج حسب القيم الإسلامية',
             'نتائج النماذج قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب النتائج.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد النتائج المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تقارير الزكاة للإيرادات من النماذج',
             'الإيرادات من النماذج تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام أرشفة المستندات الخاصة بالنماذج',
             'المستندات الخاصة بالنماذج تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بالنماذج',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام النماذج',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تحسين مخرجات النماذج للمحتوى العربي الإسلامي',
             'مخرجات النماذج للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات النماذج.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بالنماذج',
             'المحتوى الديني المحسوب بالنماذج قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
            ('أداة تصنيف مهام النماذج الدينية حسب الموضوع',
             'مهام النماذج الدينية تحتاج إلى تصنيف.',
             'إضافة نظام تصنيف لمهام النماذج.',
             'React، Python، تصنيف المحتوى، البحث، تخزين',
             'عدد المهام المصنفة.',
             'منخفضة (تقدير)',
             'تصنيف المهام قد يكون موضوعياً.',
             ['https://github.com/DeusData/codebase-memory-mcp', 'https://github.com/DeusData/codebase-memory-mcp#readme']),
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

def gen_espnet(ident, group, repo, url, have, need, idx):
    """espnet/espnet — needs 7 imp, 7 spin, 9 rel."""
    ideas = []
    if group == 'improvements':
        pool = [
            ('إضافة دعم لمزيد من لغات التحويل من نص إلى كلام',
             'الأداة تدعم لغات محدودة للتحويل من نص إلى كلام.',
             'إضافة دعم لمزيد من اللغات في نموذج التحويل من نص إلى كلام.',
             'Python، PyTorch، نماذج الكلام، واجهة المستخدم',
             'عدد اللغات المدعومة.',
             'متوسطة (تقدير)',
             'دعم لغات جديدة قد يتطلب بيانات تدريب إضافية.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام تحسين جودة التعرف على الكلام في البيئات الصاخبة',
             'دقة التعرف على الكلام تنخفض في البيئات الصاخبة.',
             'إضافة نظام يحسن دقة التعرف على الكلام في البيئات الصاخبة.',
             'Python، PyTorch، معالجة الإشارات، واجهة المستخدم',
             'نسبة التحسن في دقة التعرف.',
             'متوسطة (تقدير)',
             'تحسين الجودة قد يزيد من وقت المعالجة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('إضافة دعم للترجمة الفورية للكلام',
             'المستخدمون يريدون ترجمة الكلام فوراً.',
             'إضافة دعم للترجمة الفورية للكلام بين اللغات.',
             'Python، PyTorch، ترجمة الكلام، واجهة المستخدم',
             'عدد مهام الترجمة الفورية التي تم تنفيذها.',
             'متوسطة (تقدير)',
             'الترجمة الفورية قد تتأخر في الاتصالات البطيئة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة تحليل المشاعر من نبرة الصوت',
             'المستخدمون يريدون تحليل المشاعر من نبرة الصوت.',
             'إضافة أداة تحلل المشاعر من نبرة الصوت واللغة.',
             'Python، PyTorch، تحليل المشاعر، واجهة المستخدم',
             'عدد التحليلات التي تم إجراؤها.',
             'منخفضة (تقدير)',
             'تحليل المشاعر قد يكون غير دقيق في بعض الحالات.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام ضغط نماذج الكلام للنشر على الأجهزة الحافة',
             'نماذج الكلام كبيرة الحجم يصعب نشرها على الأجهزة الحافة.',
             'إضافة نظام يضغط النماذج للنشر على الأجهزة الحافة.',
             'Python، PyTorch، ضغط النماذج، واجهة المستخدم',
             'عدد النماذج المضغوطة.',
             'متوسطة (تقدير)',
             'ضغط النماذج قد يقلل من الدقة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('إضافة دعم للتعرف علىspeaker،',
             'الأداة لا تدعم التعرف على هوية المتحدث.',
             'إضافة دعم للتعرف على هوية المتحدث في التسجيلات.',
             'Python، PyTorch، التعرف على المتحدث، واجهة المستخدم',
             'Number of speakers identified.',  # placeholder
             'متوسطة (تقدير)',
             'دقة التعرف على المتحدث قد تختلف.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة توليد بيانات تدريب اصطناعية لنماذج الكلام',
             'بيانات التدريب الحقيقية نادرة لبعض اللغات.',
             'إضافة أداة تولد بيانات تدريب اصطناعية لنماذج الكلام.',
             'Python، PyTorch، توليد البيانات، واجهة المستخدم',
             'Number of synthetic samples generated.',  # placeholder
             'منخفضة (تقدير)',
             'البيانات الاصطناعية قد لا تمثل التباين الحقيقي.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of speakers identified.':
                metric = 'عدد المتحدثين الذين تم التعرف عليهم.'
            if metric == 'Number of synthetic samples generated.':
                metric = 'عدد العينات الاصطناعية التي تم توليدها.'
            ideas.append(idea(ident, 'improvements', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصميم الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'توثيق', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'spinoffs':
        pool = [
            ('تطبيق جوال للتحويل من نص إلى كلام',
             'المستخدمون يريدون استخدام التحويل من نص إلى كلام على الأجهزة المحمولة.',
             'بناء تطبيق جوال يتيح التحويل من نص إلى كلام دون اتصال.',
             'React Native، Python، نماذج الكلام، واجهة المستخدم',
             'عدد تحميلات تطبيق الجوال.',
             'متوسطة (تقدير)',
             'تشغيل النماذج على الأجهزة المحمولة قد يستهلك بطارية كبيرة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة نسخ اجتماعات العمل إلى نص',
             'المستخدمون يريدون نسخ اجتماعات العمل إلى نص.',
             'إضافة أداة تنسخ اجتماعات العمل إلى نص مع تحديد المتحدثين.',
             'React، Python، نسخ الكلام، واجهة المستخدم',
             'عدد ساعات الاجتماعات التي تم نسخها.',
             'منخفضة (تقدير)',
             'دقة النسخ قد تتأثر بجودة الصوت.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام ترجمة الأفلام والفيديوهات',
             'المستخدمون يريدون ترجمة الأفلام والفيديوهات إلى لغات متعددة.',
             'إضافة نظام يترجم الأفلام والفيديوهات إلى لغات متعددة.',
             'React، Python، ترجمة الفيديو، واجهة المستخدم',
             'عدد الفيديوهات التي تم ترجمتها.',
             'متوسطة (تقدير)',
             'ترجمة الفيديو قد لا تناسب جميع الثقافات.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة تحليل نبرات الصوت للأغراض العلاجية',
             'المعالجون يريدون تحليل نبرات الصوت للأغراض العلاجية.',
             'إضافة أداة تحلل نبرات الصوت للأغراض العلاجية.',
             'Python، PyTorch، تحليل الصوت، واجهة المستخدم',
             'Number of voice analyses performed.',  # placeholder
             'متوسطة (تقدير)',
             'تحليل الصوت قد لا يكون بديلاً عن التقييم الطبي.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام تعليم اللغات باستخدام التعرف على الكلام',
             'المتعلمون يريدون تعلم اللغات باستخدام التعرف على الكلام.',
             'إضافة نظام لتعليم اللغات باستخدام التعرف على الكلام.',
             'React، Python، تعليم اللغات، واجهة المستخدم',
             'Number of language lessons completed.',  # placeholder
             'منخفضة (تقدير)',
             'دقة التعرف قد تؤثر على تجربة التعلم.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة إنتاج بودكاست تلقائي من النصوص',
             'المستخدمون يريدون إنتاج بودكاست تلقائي من النصوص.',
             'إضافة أداة تنتج بودكاست تلقائي من النصوص.',
             'React، Python، إنتاج الصوت، واجهة المستخدم',
             'Number of podcast episodes produced.',  # placeholder
             'منخفضة (تقدير)',
             'جودة الصوت المولدة قد لا تساوي جودة الاستوديو.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام تحليل لهجات الكلام الإقليمية',
             'لهجات الكلام الإقليمية تحتاج إلى تحليل.',
             'إضافة نظام يحلل لهجات الكلام الإقليمية.',
             'Python، PyTorch، تحليل اللهجات، واجهة المستخدم',
             'Number of dialects analyzed.',  # placeholder
             'متوسطة (تقدير)',
             'بعض اللهجات قد لا تكون ممثلة بشكل كافٍ في البيانات.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
        ]
        count = 0
        for title, problem, approach, stack, metric, difficulty, risks, sources in pool:
            if title in have:
                continue
            if count >= need:
                break
            if metric == 'Number of voice analyses performed.':
                metric = 'عدد تحليلات الصوت التي تم إجراؤها.'
            if metric == 'Number of language lessons completed.':
                metric = 'عدد دروس اللغات التي تم إكمالها.'
            if metric == 'Number of podcast episodes produced.':
                metric = 'عدد حلقات البودكاست التي تم إنتاجها.'
            if metric == 'Number of dialects analyzed.':
                metric = 'عدد اللهجات التي تم تحليلها.'
            ideas.append(idea(ident, 'spinoffs', idx + count, title, problem, approach, stack, metric, difficulty, risks,
                              ['تصور الميزة', 'تطوير النموذج الأولي', 'اختبار مع مستخدمين', 'نشر تجريبي', 'إصدار عام'],
                              [{'title': s['title'] if isinstance(s, dict) else s, 'url': s['url'] if isinstance(s, dict) else s} for s in sources]))
            count += 1
    elif group == 'religious':
        pool = [
            ('أداة تقدير تكلفة تشغيل نماذج الكلام للمؤسسات الخيرية',
             'المؤسسات الخيرية الإسلامية لديها ميزانيات محدودة لتشغيل النماذج.',
             'بناء أداة تقدر تكلفة تشغيل نماذج الكلام للمهام الخيرية.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التشغيل قد تختلف.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام تصنيف نتائج نماذج الكلام حسب القيم الإسلامية',
             'نتائج نماذج الكلام قد لا تتوافق مع القيم الإسلامية.',
             'إضافة نظام تصنيف يراقب النتائج.',
             'React، Python، تصنيف المحتوى، مراجعة القيم',
             'عدد النتائج المصنفة.',
             'متوسطة (تقدير)',
             'تصنيف القيم قد يكون موضوعياً.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة تقارير الزكاة للإيرادات من نماذج الكلام',
             'الإيرادات من نماذج الكلام تحتاج إلى حسابات زكاة.',
             'إضافة أداة تحسب الزكاة على الإيرادات.',
             'React، Python، حساب الزكاة، تقارير مالية',
             'عدد تقارير الزكاة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'حساب الزكاة قد يحتاج إلى مراجعة من أهل العلم.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام أرشفة المستندات الخاصة بنماذج الكلام',
             'المستندات الخاصة بنماذج الكلام تحتاج إلى أرشفة منظمة.',
             'بناء نظام أرشفة للمستندات مع تصنيف حسب النوع والموضوع.',
             'React، Python، نظام الأرشفة، البحث، تخزين الوثائق',
             'عدد المستندات المؤرشفة.',
             'منخفضة (تقدير)',
             'بعض المستندات قد تكون قديمة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة مراقبة إنفاق المحتوى الديني المحسوب بنماذج الكلام',
             'المؤسسات الإسلامية تريد مراقبة إنفاق المحتوى الديني.',
             'إضافة نظام يراقب الإنفاق وينبه عند تجاوز الحدود.',
             'React، Python، مراقبة الإنفاق، تنبيهات',
             'عدد التنبيهات التي تم تفعيلها.',
             'منخفضة (تقدير)',
             'مراقبة الإنفاق قد تضيف أعباء.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام مشاركة تجارب المؤسسات الإسلامية في استخدام نماذج الكلام',
             'المؤسسات الإسلامية لا تشارك تجاربها.',
             'بناء منصة لمشاركة دراسات الحالة.',
             'React، Node.js، نظام المقالات، التصويت، التعليقات',
             'عدد دراسات الحالة المشتركة.',
             'منخفضة (تقدير)',
             'المحتوى المشارك قد يحتوي على معلومات حساسة.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة تقدير تكلفة تطوير المحتوى الديني الرقمي باستخدام الكلام',
             'المؤسسات الإسلامية تريد معرفة تكلفة تطوير المحتوى.',
             'بناء أداة تقدر تكلفة التطوير.',
             'React، Python، آلة حاسبة تكلفة، تقارير',
             'عدد التقديرات التكلفة التي تم إنشاؤها.',
             'منخفضة (تقدير)',
             'تكاليف التطوير قد تختلف.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('أداة تحسين مخرجات نماذج الكلام للمحتوى العربي الإسلامي',
             'مخرجات نماذج الكلام للعربية في السياق الديني قد تكون غير دقيقة.',
             'بناء أداة تحسن مخرجات النماذج.',
             'React، Python، معالجة النصوص العربية، التحقق من المحتوى',
             'نسبة التحسين في دقة المخرجات.',
             'متوسطة (تقدير)',
             'التصحيح التلقائي قد يغير المعنى.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
            ('نظام مراجعة بشرية للمحتوى الديني المحسوب بنماذج الكلام',
             'المحتوى الديني المحسوب بنماذج الكلام قد يحتوي على أخطاء.',
             'إضافة نظام مراجعة بشرية لأهل العلم.',
             'React، Node.js، واجهة المراجعة، نظام المصادقة',
             'عدد العناصر التي تم مراجعتها.',
             'متوسطة (تقدير)',
             'توفير مراجعين مؤهلين قد يكون تحدياً.',
             ['https://github.com/espnet/espnet', 'https://espnet.github.io/']),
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
    '2e2562d0bda4e0975e': gen_ai_agent_book,
    '48c31e1ffa04c91de3': gen_puppeteer,
    'b98f0560cd5ec2475d': gen_pyvideotrans,
    'c7d21c81942f9a6ade': gen_yazi,
    '0eeaaf4c87a4398c95': gen_devdocs,
    '8e773aa72402b28ae1': gen_scikit_learn,
    'f74d5b6b78b8a1a444': gen_codebase_memory_mcp,
    '047dfb5b10d52e5eb6': gen_espnet,
}

items = {}
for ident in BATCH_IDS:
    items[ident] = build_entry(ident)

doc = {'version': 1, 'items': items}
ts = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d-%H%MZ')
inbox_name = f'{ts}-arena-projects-batch-08.json'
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