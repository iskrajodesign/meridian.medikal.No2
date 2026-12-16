#!/usr/bin/env python3
"""Builds the English (en/) and Albanian (sq/) pages from the Macedonian pages in the repo root.

Run from the repo root:  python3 _i18n/build.py
Macedonian pages are the source. Text is swapped using _i18n/en.json and _i18n/sq.json
(key = exact Macedonian text, value = translation). Anything still in Cyrillic is reported.
"""
import re, json, glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DOMAIN = 'https://meridianmedikal.mk/'
CY = re.compile(r'[А-Яа-яЀ-ӿ]')
LANGS = ('mk', 'en', 'sq')
LOCALE = {'mk': 'mk_MK', 'en': 'en_US', 'sq': 'sq_AL'}
PAGES = ['index.html', 'za-nas.html', 'tretmani.html', 'specijalizirani-tretmani.html',
         'dijagnozi.html', 'fzo.html', 'profil-savo.html']
missing = {}


def url(lang, page):
    p = '' if page == 'index.html' else page
    return DOMAIN + ('' if lang == 'mk' else lang + '/') + p


def add_hreflang(s, page):
    if 'hreflang="x-default"' in s:
        return s
    block = ''.join('<link rel="alternate" hreflang="%s" href="%s">\n' % (l, url(l, page)) for l in LANGS)
    block += '<link rel="alternate" hreflang="x-default" href="%s">\n' % url('mk', page)
    return re.sub(r'(<link rel="canonical"[^>]*>\n)', lambda m: m.group(1) + block, s, count=1)


def translate(s, dic, page, lang):
    def tr(txt, where):
        key = txt.strip()
        if key in dic:
            return txt.replace(key, dic[key])
        if CY.search(key) and not key.startswith('{&quot;'):
            missing.setdefault(page + ' [' + lang + ']', set()).add(key[:70])
        return txt

    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>)', s, flags=re.S)
    out = []
    for part in parts:
        if part.startswith('<script') or part.startswith('<style'):
            if CY.search(part):
                part = re.sub(r'"([^"\n]*[А-Яа-яЀ-ӿ][^"\n]*)"', lambda m: '"' + tr(m.group(1), 'script') + '"', part)
            out.append(part)
            continue
        part = re.sub(r'>([^<]+)<', lambda m: '>' + tr(m.group(1), 'text') + '<', part)
        part = re.sub(r'\b(alt|title|aria-label|content|placeholder)="([^"]*)"',
                      lambda m: '%s="%s"' % (m.group(1), tr(m.group(2), 'attr')), part)
        out.append(part)
    return ''.join(out)


def switcher(s, page, lang):
    p = '' if page == 'index.html' else page

    def href(t):
        if t == lang:
            pre = ''
        elif lang == 'mk':
            pre = t + '/'
        elif t == 'mk':
            pre = '../'
        else:
            pre = '../' + t + '/'
        return (pre + p) or './'

    def one(m):
        t = m.group(1)
        cur = ' aria-current="true"' if t == lang else ''
        return '<a href="%s" data-lang="%s" hreflang="%s" lang="%s"%s>%s</a>' % (href(t), t, t, t, cur, t.upper())

    return re.sub(r'<a href="[^"]*" data-lang="(\w+)" hreflang="\w+" lang="\w+"(?: aria-current="true")?>\w+</a>', one, s)


def build(page, lang):
    s = open(page, encoding='utf-8').read()
    s = add_hreflang(s, page)
    if lang == 'mk':
        return s
    dic = json.load(open('_i18n/%s.json' % lang, encoding='utf-8'))
    s = translate(s, dic, page, lang)
    s = switcher(s, page, lang)
    s = s.replace('<html lang="mk">', '<html lang="%s">' % lang)
    s = s.replace('content="mk_MK"', 'content="%s"' % LOCALE[lang])
    s = s.replace('assets/logo-mk-w.png', 'assets/logo-%s-w.png' % lang).replace('assets/logo-mk.png', 'assets/logo-%s.png' % lang).replace('assets/og-mk.png', 'assets/og-%s.png' % lang)
    # canonical, og:url and schema urls point at the language version
    s = re.sub(r'(<link rel="canonical" href=")[^"]*"', lambda m: m.group(1) + url(lang, page) + '"', s)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*"', lambda m: m.group(1) + url(lang, page) + '"', s)
    s = s.replace('"url": "%s"' % DOMAIN, '"url": "%s%s/"' % (DOMAIN, lang)) if page == 'index.html' else s.replace(
        '"url": "%s%s"' % (DOMAIN, page), '"url": "%s"' % url(lang, page))
    # paths one level down
    s = re.sub(r'(["\'(=])assets/', r'\1../assets/', s)
    s = s.replace('"./support.js"', '"../support.js"').replace('"./image-slot.js"', '"../image-slot.js"')
    return s


def sitemap():
    pr = {'index.html': '1.0', 'za-nas.html': '0.8', 'tretmani.html': '0.8', 'specijalizirani-tretmani.html': '0.8',
          'dijagnozi.html': '0.7', 'fzo.html': '0.7', 'profil-savo.html': '0.6'}
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for pg in PAGES:
        for l in LANGS:
            alts = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (a, url(a, pg)) for a in LANGS)
            alts += '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % url('mk', pg)
            x.append('  <url><loc>%s</loc>%s<changefreq>monthly</changefreq><priority>%s</priority></url>' % (url(l, pg), alts, pr[pg]))
    x.append('</urlset>')
    open('sitemap.xml', 'w', encoding='utf-8').write('\n'.join(x) + '\n')


if __name__ == '__main__':
    for lang in LANGS:
        if lang != 'mk':
            os.makedirs(lang, exist_ok=True)
        for pg in PAGES:
            out = build(pg, lang)
            dest = pg if lang == 'mk' else os.path.join(lang, pg)
            open(dest, 'w', encoding='utf-8').write(out)
    sitemap()
    for k, v in sorted(missing.items()):
        print('NOT TRANSLATED', k, sorted(v))
    print('done')
