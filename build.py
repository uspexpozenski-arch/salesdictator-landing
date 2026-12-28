#!/usr/bin/env python3
"""Сборка внутренних страниц salesdictator.ru (услуги и блог).

Главная страница (index.html) правится руками и этим скриптом не трогается.
Исходники страниц лежат в pages/*.html: первая строка — HTML-комментарий с JSON-описанием,
дальше — содержимое страницы. Скрипт оборачивает их в общий шаблон, собирает список статей
блога и карту сайта.

Запуск:  python3 build.py
"""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
SITE = "https://salesdictator.ru"
CSS_VERSION = "20261228h"  # поднимать при правке style.css (и в index.html тоже)
TG = "https://t.me/andrewsemenuk"
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()

TG_ICON = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" style="flex-shrink:0">'
    '<path d="M9.78 18.65l.28-4.23 7.68-6.92c.34-.31-.07-.46-.52-.19L7.74 13.3 3.64 12c-.88-.25-.89-.86.2-1.3'
    "l15.97-6.16c.73-.33 1.43.18 1.15 1.3l-2.72 12.81c-.19.91-.74 1.13-1.5.71L12.6 16.3l-1.99 1.93"
    'c-.23.23-.42.42-.83.42z"/></svg>'
)

SERVICES = [  # порядок в подвале и в блоке «Другие услуги»
    ("/uslugi/otdel-prodazh/", "Отдел продаж под ключ"),
    ("/uslugi/crm/", "CRM и автоматизация продаж"),
    ("/uslugi/telegram-boty/", "Telegram-боты и ИИ-ассистенты"),
    ("/uslugi/razrabotka/", "Приложения, сервисы и игры"),
]


def esc(s):
    return html.escape(s, quote=True)


def ru_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS[m - 1]} {y}"


def load_pages():
    pages = []
    for f in sorted((ROOT / "pages").glob("*.html")):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"<!--(\{.*?\})-->\n", raw, flags=re.S)
        if not m:
            raise SystemExit(f"{f.name}: нет JSON-описания в первой строке")
        meta = json.loads(m.group(1))
        meta["body"] = raw[m.end():]
        meta["src"] = f.name
        for key in ("url", "type", "title", "description", "h1", "lead"):
            if key not in meta:
                raise SystemExit(f"{f.name}: нет поля {key}")
        pages.append(meta)
    return pages


def jsonld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + "\n</script>"


PERSON = {"@type": "Person", "name": "Андрей Семенюк", "url": SITE + "/"}


def breadcrumbs(page):
    trail = [("Главная", "/")]
    if page["type"] == "service":
        trail.append(("Услуги", "/#services"))
    elif page["type"] == "article":
        trail.append(("Блог", "/blog/"))
    trail.append((page.get("crumb", page["h1"]), page["url"]))
    links = " <span>/</span> ".join(
        f'<a href="{u}">{esc(t)}</a>' if i < len(trail) - 1 else f"<b>{esc(t)}</b>" for i, (t, u) in enumerate(trail)
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": t, "item": SITE + u.split("#")[0]}
            for i, (t, u) in enumerate(trail)
        ],
    }
    return f'<p class="crumbs">{links}</p>', ld


def faq_block(page):
    faq = page.get("faq")
    if not faq:
        return "", None
    items = "\n".join(
        f"        <details class=\"faq__item\">\n          <summary>{esc(q)}</summary>\n          <p>{esc(a)}</p>\n        </details>"
        for q, a in faq
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq
        ],
    }
    return f'      <h2>Частые вопросы</h2>\n      <div class="faq">\n{items}\n      </div>', ld


def other_services(page):
    cards = "\n".join(
        f'        <a class="mini-card" href="{u}"><span class="mini-card__title">{esc(t)}</span><span class="mini-card__more">Подробнее →</span></a>'
        for u, t in SERVICES
        if u != page["url"]
    )
    return f'      <h2>Другие услуги</h2>\n      <div class="mini-cards">\n{cards}\n      </div>'


def cover_for(page):
    """Обложка страницы: img/covers/<адрес>.jpg, для услуг — с приставкой usluga-."""
    slug = page["url"].strip("/").split("/")[-1]
    name = "usluga-" + slug if page["type"] == "service" else slug
    return f"/img/covers/{name}.jpg" if (ROOT / "img" / "covers" / f"{name}.jpg").exists() else None


def post_cards(articles, limit=None):
    out = []
    for a in articles[:limit]:
        cover = cover_for(a)
        img = f'          <img class="post-card__cover" src="{cover}" alt="" width="1200" height="675" loading="lazy" />\n' if cover else ""
        out.append(
            f'        <a class="post-card" href="{a["url"]}">\n'
            f"{img}"
            f'          <span class="post-card__date">{ru_date(a["date"])}</span>\n'
            f'          <span class="post-card__title">{esc(a["h1"])}</span>\n'
            f'          <span class="post-card__lead">{esc(a["lead"])}</span>\n'
            f'          <span class="post-card__more">Читать →</span>\n'
            f"        </a>"
        )
    return "\n".join(out)


def render(page, articles):
    crumbs_html, crumbs_ld = breadcrumbs(page)
    lds = [crumbs_ld]
    body = page["body"]
    faq_html, faq_ld = faq_block(page)
    if faq_ld:
        lds.append(faq_ld)
    body = body.replace("{{faq}}", faq_html)
    body = body.replace("{{other_services}}", other_services(page))
    body = body.replace("{{posts}}", post_cards(articles))
    body = body.replace("{{tg}}", TG)
    if "{{" in body:
        raise SystemExit(f'{page["src"]}: неизвестная вставка {re.search(r"{{.*?}}", body).group(0)}')

    cover = cover_for(page)
    og_image, og_h = (SITE + cover, 675) if cover else (SITE + "/og.jpg", 630)
    cover_html = (
        f'<img class="page__cover" src="{cover}" alt="{esc(page.get("crumb", page["h1"]))}" width="1200" height="675" />'
        if cover else ""
    )
    meta_line = ""
    if page["type"] == "service":
        lds.append({
            "@context": "https://schema.org", "@type": "Service", "name": page["h1"],
            "description": page["description"], "url": SITE + page["url"],
            "provider": PERSON, "areaServed": "RU",
        })
    elif page["type"] == "article":
        lds.append({
            "@context": "https://schema.org", "@type": "Article", "headline": page["h1"],
            "description": page["description"], "url": SITE + page["url"],
            "datePublished": page["date"], "dateModified": page.get("updated", page["date"]),
            "author": PERSON, "publisher": PERSON, "image": og_image,
            "mainEntityOfPage": SITE + page["url"],
        })
        meta_line = f'<p class="page__meta">Андрей Семенюк · {ru_date(page["date"])}</p>'

    wide = " page--wide" if page["type"] == "blog" else ""
    footer_links = "\n".join(f'        <a href="{u}">{esc(t)}</a>' for u, t in SERVICES)
    ld_html = "\n  ".join(jsonld(x).replace("\n", "\n  ") for x in lds)
    og_type = "article" if page["type"] == "article" else "website"

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(page["title"])}</title>
  <meta name="description" content="{esc(page["description"])}" />
  <meta name="author" content="Андрей Семенюк" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{SITE}{page["url"]}" />

  <meta property="og:type" content="{og_type}" />
  <meta property="og:url" content="{SITE}{page["url"]}" />
  <meta property="og:title" content="{esc(page["h1"])}" />
  <meta property="og:description" content="{esc(page["description"])}" />
  <meta property="og:image" content="{og_image}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="{og_h}" />
  <meta property="og:locale" content="ru_RU" />
  <meta property="og:site_name" content="salesdictator.ru" />
  <meta name="twitter:card" content="summary_large_image" />

  {ld_html}

  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/style.css?v={CSS_VERSION}" />
</head>
<body class="subpage">

  <nav class="nav">
    <div class="nav__inner">
      <a href="/" class="nav__logo">Андрей <span class="accent">Семенюк</span></a>
      <ul class="nav__links">
        <li><a href="/#projects">Проекты</a></li>
        <li><a href="/#services">Услуги</a></li>
        <li><a href="/blog/">Блог</a></li>
        <li><a href="/#contacts">Контакты</a></li>
      </ul>
      <a href="{TG}" target="_blank" class="btn btn--sm btn--primary btn--nav-tg">
        {TG_ICON}
        Написать
      </a>
    </div>
  </nav>

  <main class="page{wide}">
    <div class="container">
      {crumbs_html}
      <h1 class="page__title">{esc(page["h1"])}</h1>
      {meta_line}
      <p class="page__lead">{esc(page["lead"])}</p>
      {cover_html}
      <div class="prose">
{body.rstrip()}
      </div>

      <div class="cta-strip">
        <p class="cta-strip__text">{esc(page.get("cta", "Есть похожая задача? Расскажите — предложу решение."))}</p>
        <div class="cta-strip__btns">
          <a href="{TG}" target="_blank" class="btn btn--primary">Написать в Telegram</a>
          <a href="/#contacts" class="btn btn--outline">Все контакты</a>
        </div>
      </div>
    </div>
  </main>

  <footer class="footer">
    <div class="container">
      <nav class="footer__nav">
        <a href="/">Главная</a>
{footer_links}
        <a href="/blog/">Блог</a>
        <a href="/#contacts">Контакты</a>
      </nav>
      <p>© 2026 Андрей Семенюк. Все права защищены.</p>
    </div>
  </footer>

</body>
</html>
"""


def main():
    pages = load_pages()
    articles = sorted((p for p in pages if p["type"] == "article"), key=lambda p: p["date"], reverse=True)
    today = date.today().isoformat()
    urls = [("/", today)]
    for p in pages:
        out = ROOT / p["url"].strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(p, articles), encoding="utf-8")
        urls.append((p["url"], p.get("updated", p.get("date", today))))
        print("собрано:", p["url"])
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append(f"  <url>\n    <loc>{SITE}{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>")
    sm.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    print("карта сайта:", len(urls), "адресов")


if __name__ == "__main__":
    main()
