#!/usr/bin/env python3
"""data/posts.json 을 읽어 블로그의 index.html 과 posts/YYYY-MM-DD.html 을 다시 짓는다.

    python3 tools/build.py

- `data/posts.json` 의 `posts` 가 유일한 원본이다. 지면 이미지는 `img/` 에 있고,
  `tools/render_day.py` 가 이미지와 함께 posts.json 한 줄을 갱신한다.
- index.html: 진행도(DAY NNN / 100) · 글 목록 · 100일 현황
- posts/YYYY-MM-DD.html: 분류 · 제목 · 날짜 다음에 지면 이미지 두 장만.
- posts.json 에 없는 posts/*.html 은 지운다(지면 이미지와 posts.json 만 있으면 다시 만들 수 있다).

제호를 바꾸려면 아래 MASTHEAD · TAGLINE · SITE 세 줄만 고치고 다시 빌드한다.
"""
import html
import json
import struct
import sys
from datetime import date as Date, timedelta
from pathlib import Path

MASTHEAD = "THE CHAE FINANCIAL TIMES"
TAGLINE = "100일 경제·VC 노트"
ACCOUNT = "@ch-archive"
SITE = "https://ch-archive.github.io"
TOTAL = 100
START = "2026-12-14"
DOW = ["월", "화", "수", "목", "금", "토", "일"]

REPO = Path(__file__).resolve().parent.parent


# ── 날짜 · 글쓰기 도우미 ────────────────────────────────────────────────
def parse(d):
    return Date.fromisoformat(d)


def day_no(d, start):
    return (parse(d) - parse(start)).days + 1


def fmt_date(d):
    x = parse(d)
    return f"{x.year}.{x.month:02d}.{x.day:02d} ({DOW[x.weekday()]})"


def esc(s):
    return html.escape(str(s or ""), quote=True)


def clean(s):
    return " ".join(str(s or "").split()).strip().rstrip(".")


def post_title(p, start):
    a, b = clean(p.get("title1")), clean(p.get("title2"))
    head = " / ".join(x for x in (a, b) if x) or "오늘의 지면"
    return f"[Day {day_no(p['date'], start):03d}] {head}"


def post_desc(p):
    a, b = clean(p.get("title1")), clean(p.get("title2"))
    return " · ".join(x for x in (a, b) if x) or "오늘의 경제·산업 지면"


def png_size(path):
    """PNG 헤더에서 (width, height). 없으면 (None, None)."""
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None, None
        return struct.unpack(">II", head[16:24])
    except OSError:
        return None, None


# ── 껍데기 ─────────────────────────────────────────────────────────────
def head(title, desc, canonical, css, image=None, is_article=False):
    if image:
        social = (f'<meta name="twitter:card" content="summary_large_image">\n'
                  f'<meta property="og:image" content="{esc(SITE + "/" + image)}">\n')
    else:
        social = '<meta name="twitter:card" content="summary">\n'
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#FAFAFA">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:site_name" content="{esc(MASTHEAD)}">
<meta property="og:type" content="{'article' if is_article else 'website'}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
{social}<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%231D1D1F'/%3E%3Ctext x='32' y='45' font-family='Georgia,serif' font-size='36' fill='%23FFFFFF' text-anchor='middle'%3EC%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{css}">
</head>
<body>
"""


def topbar(count, base=""):
    return f"""
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{base}index.html">{esc(MASTHEAD)}</a>
    <nav class="topnav">
      <a href="{base}index.html#posts">전체 글 ({count})</a>
      <a href="{base}index.html#progress">100일 현황</a>
    </nav>
  </div>
</header>
"""


def foot():
    return f"""
<footer class="foot">
  <span class="mark">{esc(MASTHEAD)}</span>
  <span>{esc(TAGLINE)} · {esc(ACCOUNT)}</span>
</footer>
</body>
</html>
"""


# ── index.html ─────────────────────────────────────────────────────────
def render_index(posts, start):
    count = len(posts)
    days = [day_no(p["date"], start) for p in posts]
    day = max([d for d in days if 0 < d <= TOTAL], default=0)
    pct = round(min(100, day / TOTAL * 100), 1)
    end = (parse(start) + timedelta(days=TOTAL - 1)).isoformat()

    rows = ""
    for p in posts:
        n = day_no(p["date"], start)
        rows += f"""      <li>
        <a class="post-row" href="posts/{esc(p['date'])}.html">
          <p class="post-cat">{esc(TAGLINE)} · Day {n:03d}</p>
          <h3 class="post-title">{esc(post_title(p, start))}</h3>
          <p class="post-meta">{fmt_date(p['date'])}</p>
        </a>
      </li>
"""
    if not rows:
        rows = f"""      <li class="empty">
        <p>첫 지면을 준비하고 있어요.</p>
        <p>{fmt_date(start)} 밤에 첫 호가 올라옵니다.</p>
      </li>
"""

    cells = ""
    have = {p["date"] for p in posts}
    for i in range(TOTAL):
        d = (parse(start) + timedelta(days=i)).isoformat()
        n = i + 1
        if d in have:
            cells += (f'<a class="cell" href="posts/{d}.html" '
                      f'title="Day {n:03d} · {fmt_date(d)}"></a>')
        else:
            cells += f'<span class="cell" title="Day {n:03d} · {fmt_date(d)}"></span>'

    title = f"{MASTHEAD} — {TAGLINE}"
    desc = (f"{fmt_date(start)}부터 {fmt_date(end)}까지, 매일 경제·산업 지면 두 면과 "
            f"한 줄 생각을 남기는 100일 기록.")
    return (head(title, desc, SITE + "/", "styles.css") + topbar(count) + f"""
<main class="wrap">

  <section class="hero">
    <p class="hero-kicker">{esc(TAGLINE)}</p>
    <h1 class="hero-day">DAY {day:03d}<small> / {TOTAL}</small></h1>
    <div class="hero-bar"><i style="width:{pct}%"></i></div>
    <div class="hero-meta">
      <span>{fmt_date(start)} — {fmt_date(end)}</span>
      <span>{count}일 기록</span>
    </div>
  </section>

  <section id="posts">
    <div class="sec-head">
      <h2>전체 글</h2>
      <span>{count}편</span>
    </div>
    <ul class="list">
{rows}    </ul>
  </section>

  <section class="progress" id="progress">
    <div class="sec-head">
      <h2>100일 현황</h2>
      <span>{count} / {TOTAL}일</span>
    </div>
    <div class="grid">{cells}</div>
    <div class="grid-cap">
      <span>Day 001 · {fmt_date(start)}</span>
      <span>Day {TOTAL:03d} · {fmt_date(end)}</span>
    </div>
  </section>

</main>
""" + foot())


# ── posts/YYYY-MM-DD.html ──────────────────────────────────────────────
def render_post(p, start, count):
    n = day_no(p["date"], start)
    title = post_title(p, start)

    imgs = ""
    for idx, key in ((1, "p1"), (2, "p2")):
        rel = p.get(key)
        if not rel:
            continue
        w, h = png_size(REPO / rel)
        size = f' width="{w}" height="{h}"' if w else ""
        lbl = clean(p.get(f"title{idx}"))
        alt = (f"제{idx}면 · {lbl}" if lbl else f"제{idx}면 지면")
        loading = "eager" if idx == 1 else "lazy"
        imgs += (f'      <figure><a href="../{esc(rel)}"><img src="../{esc(rel)}" alt="{esc(alt)}"{size} '
                 f'loading="{loading}" decoding="async"></a></figure>\n')

    return (head(title, post_desc(p), f"{SITE}/posts/{p['date']}.html", "../styles.css",
                 image=p.get("p1"), is_article=True) + topbar(count, "../") + f"""
<main class="wrap">

  <article class="article">
    <p class="article-cat">{esc(TAGLINE)} · Day {n:03d}</p>
    <h1 class="article-title">{esc(title)}</h1>
    <p class="article-meta">{fmt_date(p['date'])} · {esc(ACCOUNT)}</p>
    <div class="article-rule"></div>

    <div class="pages">
{imgs}    </div>

    <div class="article-foot">
      <a href="../index.html">← 전체 글</a>
      <span class="day">DAY {n:03d} / {TOTAL}</span>
    </div>
  </article>

</main>
""" + foot())


def render_404(count):
    body = f"""
<main class="wrap">
  <article class="article">
    <p class="article-cat">{esc(TAGLINE)}</p>
    <h1 class="article-title">없는 지면이에요</h1>
    <p class="article-meta">주소가 바뀌었거나, 아직 올라오지 않은 날이에요.</p>
    <div class="article-rule"></div>
    <div class="article-foot">
      <a href="/index.html">← 전체 글</a>
      <span class="day">{esc(ACCOUNT)}</span>
    </div>
  </article>
</main>
"""
    return (head("없는 지면 — " + MASTHEAD, "없는 지면이에요.", SITE + "/404.html", "/styles.css")
            + topbar(count, "/") + body + foot())


# ── main ───────────────────────────────────────────────────────────────
def main():
    repo = REPO
    data_file = repo / "data/posts.json"
    if data_file.exists():
        data = json.loads(data_file.read_text(encoding="utf-8"))
    else:
        data = {"start": START, "total": TOTAL, "posts": []}
    start = data.get("start") or START
    posts = sorted(data.get("posts", []), key=lambda x: x["date"], reverse=True)
    count = len(posts)

    (repo / "posts").mkdir(exist_ok=True)
    (repo / "index.html").write_text(render_index(posts, start), encoding="utf-8")
    (repo / "404.html").write_text(render_404(count), encoding="utf-8")

    keep = set()
    for p in posts:
        name = f"{p['date']}.html"
        keep.add(name)
        (repo / "posts" / name).write_text(render_post(p, start, count), encoding="utf-8")

    for old in (repo / "posts").glob("*.html"):
        if old.name not in keep:
            old.unlink()
            print(f"  지운 글: posts/{old.name}")

    print(f"빌드 완료 — 글 {count}편 · Day {max([0] + [day_no(p['date'], start) for p in posts]):03d}/{TOTAL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
