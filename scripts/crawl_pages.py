"""Crawlable, static English pages for OPC Radar (AI-search / GEO). Run from growth.py after ia_inject (idempotent).

Writes (all real data from site/data/items.json and site/data/digests.json, nothing invented):
  site/channel/<channel>/index.html   one page per channel: every item (title, source, date, link to the original)
  site/item/<slug>/index.html         one page per item (English-only visible fields; other locales via
                                      site/data/item-i18n.json + ?lang=, never Chinese hidden in the English HTML)
  site/sitemap-pages.xml              channel + item URLs; appended to site/sitemap.xml (the index robots.txt points to)
It also gives every daily digest page a clear English <title>/og:title ("OPC Radar by Incidental AI · Daily Digest · <date> · <issue title>")
and Article/ItemList JSON-LD in <head> (no visible change: the in-page h1 and the language boxes are untouched).
Non-Chinese rule: generated HTML is English and must contain zero Han characters (Japanese copy lives in the external i18n JSON, where kanji is allowed). The script refuses to write HTML that contains Han.
Reuses the existing styles.css (same classes as the digest pages); no new visual components."""
import json, os, re, html, collections, shutil, datetime

D = os.path.dirname(os.path.abspath(__file__)); S = os.path.normpath(os.path.join(D, '../site'))
BASE = 'https://siinxu.github.io/ai-opportunity-hub/'
HAN = re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
e = html.escape
CH = {'ai': 'AI', 'repos': 'GitHub repos', 'products': 'New products', 'news': 'News', 'deals': 'Deals', 'ideas': 'Ideas'}
CH_DESC = {'ai': 'AI tools, models, papers and news', 'repos': 'Trending and new open-source GitHub repositories', 'products': 'New products and launches',
           'news': 'Technology news', 'deals': 'Deals, free tiers and programs for builders', 'ideas': 'Ideas and opportunities for one-person companies'}
SRC = {'精选': 'Curated'}
LC = ['zh-Hans', 'zh-Hant', 'en', 'ja', 'ko', 'ms', 'vi', 'fr', 'es', 'de']
# Han in generated HTML is banned; Japanese kanji is allowed only in the external i18n JSON.
SAMEAS = ['https://incidental.site/', 'https://radar.incidental.site/']
UI = {
  'en': {'home': 'Home', 'digests': 'Digests', 'orig': 'Read the original ↗', 'disc': 'Discussion ↗', 'more': 'More in {ch}',
         'listed': 'Listed in the {ch} channel of OPC Radar. Source: {src}.',
         'src_note': 'Title and summary come from the source.',
         'no_en': 'This listing has no English title or summary in the catalogue. Open the original to read it.',
         'fallback_h': 'An item in {ch}'},
  'zh-Hans': {'home': '首页', 'digests': '日报', 'orig': '阅读原文 ↗', 'disc': '讨论 ↗', 'more': '同频道更多',
         'listed': '收录于 OPC Radar 的{ch}频道。来源：{src}。', 'src_note': '标题和摘要来自原文。',
         'no_en': '目录里没有这条的英文标题或摘要。请打开原文阅读。', 'fallback_h': '{ch}中的一条'},
  'zh-Hant': {'home': '首頁', 'digests': '日報', 'orig': '閱讀原文 ↗', 'disc': '討論 ↗', 'more': '同頻道更多',
         'listed': '收錄於 OPC Radar 的{ch}頻道。來源：{src}。', 'src_note': '標題和摘要來自原文。',
         'no_en': '目錄裡沒有這條的英文標題或摘要。請打開原文閱讀。', 'fallback_h': '{ch}中的一條'},
  'ja': {'home': 'ホーム', 'digests': 'ダイジェスト', 'orig': '原文を読む ↗', 'disc': '議論 ↗', 'more': '{ch}のほかの項目',
         'listed': 'OPC Radar の{ch}チャンネルに掲載。出典：{src}。', 'src_note': 'タイトルと要約は出典によります。',
         'no_en': 'カタログに英語のタイトルや要約はありません。原文を開いてください。', 'fallback_h': '{ch}の項目'},
  'ko': {'home': '홈', 'digests': '다이제스트', 'orig': '원문 읽기 ↗', 'disc': '토론 ↗', 'more': '{ch}의 더보기',
         'listed': 'OPC Radar의 {ch} 채널에 수록됨. 출처: {src}.', 'src_note': '제목과 요약은 출처에서 왔습니다.',
         'no_en': '목록에 영어 제목이나 요약이 없습니다. 원문을 열어 읽으세요.', 'fallback_h': '{ch}의 항목'},
  'ms': {'home': 'Laman utama', 'digests': 'Intisari', 'orig': 'Baca yang asal ↗', 'disc': 'Perbincangan ↗', 'more': 'Lagi dalam {ch}',
         'listed': 'Tersenarai dalam saluran {ch} OPC Radar. Sumber: {src}.', 'src_note': 'Tajuk dan ringkasan datang daripada sumber.',
         'no_en': 'Katalog tiada tajuk atau ringkasan bahasa Inggeris. Buka yang asal untuk membacanya.', 'fallback_h': 'Satu item dalam {ch}'},
  'vi': {'home': 'Trang chủ', 'digests': 'Bản tin', 'orig': 'Đọc bản gốc ↗', 'disc': 'Thảo luận ↗', 'more': 'Thêm trong {ch}',
         'listed': 'Được liệt kê trong kênh {ch} của OPC Radar. Nguồn: {src}.', 'src_note': 'Tiêu đề và tóm tắt đến từ nguồn.',
         'no_en': 'Danh mục không có tiêu đề hoặc tóm tắt tiếng Anh. Hãy mở bản gốc để đọc.', 'fallback_h': 'Một mục trong {ch}'},
  'fr': {'home': 'Accueil', 'digests': 'Digest', 'orig': 'Lire l’original ↗', 'disc': 'Discussion ↗', 'more': 'Plus dans {ch}',
         'listed': 'Figurant dans le canal {ch} d’OPC Radar. Source : {src}.', 'src_note': 'Le titre et le résumé viennent de la source.',
         'no_en': 'Le catalogue n’a pas de titre ni de résumé en anglais. Ouvrez l’original pour le lire.', 'fallback_h': 'Un élément dans {ch}'},
  'es': {'home': 'Inicio', 'digests': 'Resúmenes', 'orig': 'Leer el original ↗', 'disc': 'Debate ↗', 'more': 'Más en {ch}',
         'listed': 'Incluido en el canal {ch} de OPC Radar. Fuente: {src}.', 'src_note': 'El título y el resumen proceden de la fuente.',
         'no_en': 'El catálogo no tiene título ni resumen en inglés. Abre el original para leerlo.', 'fallback_h': 'Un elemento en {ch}'},
  'de': {'home': 'Start', 'digests': 'Digests', 'orig': 'Original lesen ↗', 'disc': 'Diskussion ↗', 'more': 'Mehr in {ch}',
         'listed': 'Gelistet im Kanal {ch} von OPC Radar. Quelle: {src}.', 'src_note': 'Titel und Zusammenfassung stammen aus der Quelle.',
         'no_en': 'Im Katalog gibt es keinen englischen Titel oder Kurztext. Öffnen Sie das Original.', 'fallback_h': 'Ein Eintrag in {ch}'},
}
def ascii_en(s):
    s = (s or '').strip()
    return s if s and not HAN.search(s) else ''
def loc_text(i, k, lang):
    # never fall back to Chinese when the requested locale is not Chinese
    raw = (i.get(k + '_i18n') or {}).get(lang) or ''
    if lang.startswith('zh'):
        return (raw or (i.get(k) if i.get('lang') == 'zh' else '') or '').strip()
    if lang == 'en':
        return ascii_en(raw) or (ascii_en(i.get(k)) if i.get('lang') == 'en' or k == 'title' else '')
    # ja may contain kanji; other non-zh locales must not contain Han
    s = (raw or '').strip()
    if not s: return ''
    if lang == 'ja': return s
    return s if not HAN.search(s) else ''

CF_TOKEN = '41d8abdb6f1247c08f2412afcd5f2143'
ANALYTICS = ('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{"token":"%s"}\'></script>'
             '<script defer src="https://stats.incidental.site/events.js" data-site="opc" data-goal="outbound"></script>' % CF_TOKEN)

def en(i, k): return ((i.get(k + '_i18n') or {}).get('en') or (i.get(k) if i.get('lang') == 'en' or k == 'title' else '') or '').strip()
def clean(s): return '' if (not s or HAN.search(s)) else re.sub(r'\s+', ' ', s).strip()
def slug(i): return re.sub(r'[^A-Za-z0-9._-]+', '-', i['id']).strip('-')
def src(i): return SRC.get(i.get('source', ''), i.get('source', ''))
def cut(s, n):
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',.;:') + '…'

STYLE = ('<style>.dig{padding:36px 0 56px;max-width:760px}@media (max-width:760px){.dig{padding-left:18px;padding-right:18px}}'
         '.dig .crumb{font-size:13px;color:var(--ink2);margin-bottom:18px;display:flex;gap:8px;flex-wrap:wrap}.dig .crumb a{color:var(--ink2)}'
         '.dig h1{font-size:clamp(26px,4vw,36px);letter-spacing:-.035em;line-height:1.15;margin:0 0 10px;font-weight:700}'
         '.dig .lede{color:var(--ink2);font-size:15px;margin-bottom:24px}.dig h2{font-size:17px;margin:28px 0 12px;letter-spacing:-.02em}'
         '.dig .meta{font:12px "Geist Mono",monospace;color:var(--ink3);display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}'
         '.dig ul.ops{padding-left:1.1em;margin:0;color:var(--ink2);font-size:14px}.dig ul.ops li{margin:9px 0}'
         '.dig ul.ops a{color:var(--ink);font-weight:600}.dig .sum{font-size:15px;color:var(--ink2);margin:0 0 20px}'
         '.dig .go{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:18px 0}</style>')

def org():
    return {'@type': 'Organization', '@id': 'https://incidental.site/#org', 'name': 'Incidental AI', 'url': 'https://incidental.site/', 'sameAs': SAMEAS}

def hreflang(url):
    return ''.join(f'<link rel="alternate" hreflang="{l}" href="{e(url)}?lang={l}">' for l in LC) + f'<link rel="alternate" hreflang="x-default" href="{e(url)}">'

def shell(rel_depth, title, desc, url, ld, body, og='website', item_id=''):
    up = '../' * rel_depth
    g = {'@context': 'https://schema.org', '@graph': [org()] + ld}
    ld_json = json.dumps(g, ensure_ascii=False).replace('<', '\\u003c')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<script>try{{var th=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.dataset.theme=th}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@400;500&family=Geist:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="{up}styles.css?v=8">
<link rel="canonical" href="{url}">
{hreflang(url)}
<meta property="og:type" content="{og}"><meta property="og:site_name" content="OPC Radar"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}og.png"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{BASE}og.png">
{STYLE}
<!--IA--><script type="application/ld+json">{ld_json}</script>{ANALYTICS}<!--/IA-->
</head><body>
<header class="nav"><div class="wrap navin">
<a class="brand" href="{up}"><span class="logo"></span>OPC Radar</a>
<nav id="navlinks"><a href="{up}" data-i="home">Home</a><a href="{up}digest/" data-i="digests">Digests</a></nav>
<div class="tools"><button class="icon" id="themeBtn" aria-label="theme">◐</button></div></div></header>
<main class="wrap dig">
{body}
</main>
<footer class="wrap foot"><span>OPC Radar · opportunity radar for one-person companies</span><span>Incidental AI</span></footer>
<script>document.getElementById('themeBtn').onclick=function(){{var n=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=n;try{{localStorage.setItem('theme',n)}}catch(e){{}}}}</script>
<script src="{up}item-i18n.js" data-item="{item_id}"></script>
</body></html>
'''

def channel_li(x, pages):
    label = CH.get(x.get('ch'), x.get('ch', ''))
    t = e(x.get('_t') or ('An item in ' + label)); sc = e(src(x)); d = e(x.get('date', '')[:10]); u = e(x['url'])
    extra = e(cut(x.get('_s') or '', 160))
    mid = ('<br><span class="meta">%s</span>' % extra) if extra else ''
    return ('<li><a href="../../item/%s/">%s</a> — %s, %s · <a href="%s" rel="noopener" target="_blank">original ↗</a>%s</li>'
            % (slug(x), t, sc, d, u, mid))

def build():
    data = json.load(open(os.path.join(S, 'data/items.json'), encoding='utf-8')); items = data['items']
    upd = (data.get('updated') or '')[:10] or datetime.date.today().isoformat()
    # item pages: one page per item. Visible English fields are English/ASCII only.
    # Source-English title/summary are preferred; i18n English is used only when it is Han-free.
    # Machine-translated English is not required for a page to exist. Chinese source text never appears in the HTML.
    pages = {}
    for i in items:
        src_t = ascii_en(i.get('title')) if i.get('lang') == 'en' else ascii_en(i.get('title')) if not HAN.search(i.get('title') or '') else ''
        # titles like repo names may be ASCII even when lang is zh
        if not src_t: src_t = ascii_en(i.get('title'))
        src_s = ''
        if i.get('lang') == 'en' and (i.get('summary') or '').strip() and ascii_en(i.get('summary')) == (i.get('summary') or '').strip():
            src_s = ascii_en(i.get('summary'))
        i['_t'] = src_t or loc_text(i, 'title', 'en')
        i['_s'] = src_s  # visible English summary: source English only, never MT
        i['_en_t'] = i['_t']
        i['_has_en_sum'] = bool(src_s)
        pages[i['id']] = i
    by_ch = collections.defaultdict(list)
    for i in sorted(items, key=lambda x: x.get('date', ''), reverse=True):
        by_ch[i['ch']].append(i)
    i18n_blob = {}
    out = {}; urls = []
    # ---- item pages
    for i in pages.values():
        sl = slug(i); rel = f'item/{sl}/'; url = BASE + rel; ch = i['ch']; label = CH.get(ch, ch)
        rel_items = [x for x in by_ch[ch] if x['id'] != i['id'] and x.get('_t')][:6]
        tags = [tg for tg in (i.get('tags') or []) if tg.isascii() and tg.strip()]
        meta = [e(src(i)), e(i.get('date', ''))] + ([e(i['meta'])] if i.get('meta') and i['meta'].isascii() else []) + [e(tg) for tg in tags[:4]]
        h1 = i['_t'] or UI['en']['fallback_h'].format(ch=label)
        sum_html = f'<p class="sum" data-i="sum">{e(i["_s"])}</p>' if i['_s'] else f'<p class="sum" data-i="no_en">{e(UI["en"]["no_en"])}</p>'
        crumb_t = cut(h1, 60)
        lede_extra = (' ' + UI['en']['src_note']) if i['_s'] or i['_t'] else ''
        body = (f'<p class="crumb"><a href="../../">OPC Radar</a><span>/</span><a href="../../channel/{ch}/">{e(label)}</a><span>/</span><span data-i="crumb">{e(crumb_t)}</span></p>'
                f'<h1 data-i="title">{e(h1)}</h1><div class="meta">{"".join(f"<span>{m}</span>" for m in meta if m)}</div>'
                + sum_html +
                f'<div class="go"><a class="btn pri" href="{e(i["url"])}" rel="noopener" target="_blank" data-i="orig">Read the original ↗</a>'
                + (f'<a class="btn" href="{e(i["discuss"])}" rel="noopener" target="_blank" data-i="disc">Discussion ↗</a>' if i.get('discuss') else '') + '</div>'
                f'<p class="lede" data-i="listed">{e(UI["en"]["listed"].format(ch=label, src=src(i)) + lede_extra)}</p>'
                + ('<h2 data-i="more">' + e(UI['en']['more'].format(ch=label)) + '</h2><ul class="ops">' + ''.join(f'<li><a href="../{slug(x)}/">{e(x["_t"] or UI["en"]["fallback_h"].format(ch=label))}</a> — {e(src(x))}, {e(x.get("date", "")[:10])}</li>' for x in rel_items) + '</ul>' if rel_items else ''))
        page_name = i['_t'] or UI['en']['fallback_h'].format(ch=label)
        page_desc = cut(i['_s'], 300) or UI['en']['no_en']
        ld = [{'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'name': nm, 'item': u} for n, (nm, u) in enumerate([('OPC Radar', BASE), (label, f'{BASE}channel/{ch}/'), (cut(page_name, 60), url)])]},
              {'@type': 'WebPage', '@id': url, 'url': url, 'name': page_name, 'inLanguage': 'en', 'description': page_desc, 'isPartOf': {'@type': 'WebSite', 'name': 'OPC Radar', 'url': BASE},
               'about': {'@type': 'CreativeWork', 'name': page_name, 'url': i['url']}, 'publisher': {'@id': 'https://incidental.site/#org'}, 'dateModified': (i.get('date') or upd)[:10]}]
        out[os.path.join(S, rel, 'index.html')] = shell(2, f'{cut(page_name, 90)} — {label} | OPC Radar', cut(page_desc, 155), url, ld, body, 'article', item_id=i['id'])
        # per-item locale strings (external JSON; not inlined in the English HTML)
        rec = {'ch': ch, 'label': label, 'src': src(i)}
        for L in LC:
            rec[L] = {'title': loc_text(i, 'title', L), 'sum': loc_text(i, 'summary', L)}
        i18n_blob[i['id']] = rec
        urls.append((url, (i.get('date') or upd)[:10]))
    # ---- channel pages
    for ch, lst in by_ch.items():
        rel = f'channel/{ch}/'; url = BASE + rel; label = CH.get(ch, ch)
        srcs = collections.Counter(src(x) for x in lst)
        desc = f'{len(lst)} {label} items on OPC Radar: {CH_DESC.get(ch, label)}. Sources: ' + ', '.join(f'{k} ({v})' for k, v in srcs.most_common(5)) + '.'
        lis = ''.join(channel_li(x, pages) for x in lst)
        nav = ' · '.join(f'<a href="../{k}/">{e(v)}</a>' if k != ch else f'<b>{e(v)}</b>' for k, v in CH.items() if k in by_ch)
        body = (f'<p class="crumb"><a href="../../">OPC Radar</a><span>/</span><span>{e(label)}</span></p><h1>{e(label)} — OPC Radar</h1>'
                f'<p class="lede">{e(desc)} Updated {e(upd)}. Channels: {nav}</p><ul class="ops">{lis}</ul>')
        ld = [{'@type': 'CollectionPage', '@id': url, 'url': url, 'name': f'{label} — OPC Radar', 'inLanguage': 'en', 'description': desc, 'dateModified': upd, 'numberOfItems': len(lst),
               'isPartOf': {'@type': 'WebSite', 'name': 'OPC Radar', 'url': BASE}, 'publisher': {'@id': 'https://incidental.site/#org'},
               'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'url': (f'{BASE}item/{slug(x)}/' if x['id'] in pages else x['url']), 'name': (x['_t'] or ('An item in ' + label))} for n, x in enumerate(lst[:50])]}},
              {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'OPC Radar', 'item': BASE}, {'@type': 'ListItem', 'position': 2, 'name': label, 'item': url}]}]
        out[os.path.join(S, rel, 'index.html')] = shell(2, f'{label} — latest items | OPC Radar', desc, url, ld, body)
        urls.insert(0, (url, upd))
    return out, urls, i18n_blob

def item_i18n_js():
    return '(function(){\nvar LC=["zh-Hans","zh-Hant","en","ja","ko","ms","vi","fr","es","de"];\nfunction pick(){\n  var q=(location.search.match(/[?&]lang=([^&]+)/)||[])[1];\n  if(q&&LC.indexOf(q)>-1)return q;\n  try{var s=localStorage.getItem("lang");if(s&&LC.indexOf(s)>-1)return s}catch(e){}\n  return "en";\n}\nvar L=pick();\nif(L!=="en")document.documentElement.lang=L;\nvar src=document.querySelector("script[src$=\'item-i18n.js\']");\nvar id=src&&src.getAttribute("data-item")||"";\nvar base=(src&&src.getAttribute("src")||"").replace(/item-i18n\\.js$/,"")||"./";\nfetch(base+"data/item-i18n.json").then(function(r){return r.json()}).then(function(D){\n  var ui=(D.ui&&D.ui[L])||(D.ui&&D.ui.en)||{};\n  function set(sel,val){if(!val)return;document.querySelectorAll(sel).forEach(function(n){n.textContent=val})}\n  set(\'a[data-i="home"]\',ui.home);set(\'a[data-i="digests"]\',ui.digests);\n  if(!id||!D.items||!D.items[id])return;\n  var it=D.items[id], loc=it[L]||{}, en=it.en||{};\n  var title=loc.title||en.title||"";\n  var sum=loc.sum||"";\n  if(title){set(\'h1[data-i="title"]\',title);set(\'[data-i="crumb"]\',title);}\n  if(sum){var s=document.querySelector(\'[data-i="sum"],[data-i="no_en"]\');if(s){s.setAttribute("data-i","sum");s.textContent=sum;}}\n  else if(L!=="en"&&ui.no_en){set(\'[data-i="no_en"]\',ui.no_en)}\n  set(\'a[data-i="orig"]\',ui.orig);set(\'a[data-i="disc"]\',ui.disc);\n  var ch=it.label||"";\n  if(ui.more)set("h2[data-i=more]",ui.more.replace("{ch}",ch));\n  if(ui.listed){\n    var extra=(sum||title)&&(ui.src_note?(" "+ui.src_note):"");\n    set("p.lede[data-i=listed]",ui.listed.replace("{ch}",ch).replace("{src}",it.src||"")+extra);\n  }\n  if(title){document.title=title+" — "+ch+" | OPC Radar";\n    var m=document.querySelector(\'meta[name="description"]\');if(m&&(sum||m.content))m.setAttribute("content",sum||m.content)}\n}).catch(function(){});\n})();\n'

def write(out, urls, i18n_blob=None):
    bad = [(p, HAN.search(s).group()) for p, s in out.items() if HAN.search(s)]
    if bad: raise SystemExit(f'crawl_pages: Han characters in English pages, nothing written: {bad[:3]}')
    for sub in ('channel', 'item'): shutil.rmtree(os.path.join(S, sub), ignore_errors=True)
    for p, s in out.items():
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(s)
    if i18n_blob is not None:
        os.makedirs(os.path.join(S, 'data'), exist_ok=True)
        open(os.path.join(S, 'data/item-i18n.json'), 'w', encoding='utf-8').write(json.dumps({'ui': UI, 'items': i18n_blob}, ensure_ascii=False))
        open(os.path.join(S, 'item-i18n.js'), 'w', encoding='utf-8').write(item_i18n_js())
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + '\n'.join(f'<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>' for u, m in urls) + '\n</urlset>\n')
    open(os.path.join(S, 'sitemap-pages.xml'), 'w', encoding='utf-8').write(sm)
    p = os.path.join(S, 'sitemap.xml'); s = open(p, encoding='utf-8').read()
    if 'sitemap-pages.xml' not in s:
        today = datetime.date.today().isoformat()
        s = s.replace('</sitemapindex>', f'<sitemap><loc>{BASE}sitemap-pages.xml</loc><lastmod>{today}</lastmod></sitemap>\n</sitemapindex>'); open(p, 'w', encoding='utf-8').write(s)

# ---------------- daily digest pages: clear English <title>, JSON-LD ----------------
def digest_title(dg):
    d = dg['date']; issue = dg['title']['en']
    issue_nodate = re.sub(r'\s*[·\-–—]\s*' + re.escape(d), '', issue).strip() or issue
    return f'OPC Radar by Incidental AI · Daily Digest · {d} · {issue_nodate}'

def digest_head(G):
    n = 0
    for dg in G['digests']:
        p = os.path.join(S, 'digest', dg['date'], 'index.html')
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read(); d = dg['date']; url = f'{BASE}digest/{d}/'
        title = digest_title(dg)
        desc = dg['lede']['en']
        top = dg.get('top') or []
        ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', '@id': url, 'url': url, 'name': title, 'headline': title, 'inLanguage': 'en', 'description': desc,
              'datePublished': dg.get('generated') or d, 'dateModified': dg.get('generated') or d, 'isPartOf': {'@type': 'WebSite', 'name': 'OPC Radar', 'url': BASE},
              'publisher': org(),
              'mainEntity': {'@type': 'ItemList', 'name': f'Top items, {d}', 'itemListElement': [{'@type': 'ListItem', 'position': k + 1, 'url': x['url'], 'name': (x.get('title') or {}).get('en') if isinstance(x.get('title'), dict) else x.get('title')} for k, x in enumerate(top) if x.get('url')]}}
        for x in ld['mainEntity']['itemListElement']:
            if not x['name']: x.pop('name')
        if HAN.search(json.dumps(ld, ensure_ascii=False)): ld['mainEntity']['itemListElement'] = [{'@type': 'ListItem', 'position': k + 1, 'url': x['url']} for k, x in enumerate(top) if x.get('url')]
        block = '<!--DG--><script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c') + '</script><!--/DG-->'
        t = e(title)
        new = re.sub(r'<title>.*?</title>', lambda m: f'<title>{t}</title>', s, count=1, flags=re.S)
        new = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + t + m.group(2), new, count=1)
        new = re.sub(r'<!--DG-->.*?<!--/DG-->', '', new, flags=re.S)
        new = new.replace('</head>', block + '</head>', 1)
        if new != s: open(p, 'w', encoding='utf-8').write(new); n += 1
    p = os.path.join(S, 'digest', 'index.html')   # archive page
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read(); t = 'OPC Radar by Incidental AI · Daily Digest archive · every morning tech digest'
        new = re.sub(r'<title>.*?</title>', f'<title>{t}</title>', s, count=1, flags=re.S)
        if new != s: open(p, 'w', encoding='utf-8').write(new); n += 1
    return n

def main():
    out, urls, blob = build(); write(out, urls, blob)
    G = json.load(open(os.path.join(S, 'data/digests.json'), encoding='utf-8'))
    nd = digest_head(G)
    print(f'crawl_pages ok: {sum(1 for p in out if "/item/" in p)} item pages, {sum(1 for p in out if "/channel/" in p)} channel pages, {nd} digest heads updated')

if __name__ == '__main__': main()
