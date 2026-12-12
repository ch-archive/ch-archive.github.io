#!/usr/bin/env python3
"""하루치 100일 노트 지면을 블로그용 전면 이미지 두 장으로 뽑는다.

미니앱 `📈 경제·산업 100일 노트` (id 371ef70b-…) 의 그날 저장값을 읽어
`mini-apps/economy-study-notes/index.html` 을 헤드리스 Chromium 으로 열고,
제1면·제2면을 각각 `img/YYYY-MM-DD-p1.png`, `img/YYYY-MM-DD-p2.png` 로 저장한다.
그날 지면 정보(머리글 두 개)는 `data/posts.json` 에 넣는다(같은 날짜는 덮어쓴다).

사용:
    python3 tools/render_day.py                      # 오늘(한국 시간)
    python3 tools/render_day.py --date 2026-12-13
    python3 tools/render_day.py --state ../tmp/state.json --date 2026-12-13
    python3 tools/render_day.py --date 2026-12-13 --dry-run --out /tmp/shots

종료 코드: 0 = 지면 저장됨, 3 = 그날 기록이 없어 아무것도 하지 않음, 2 = 오류.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import date as Date, datetime, timedelta
from pathlib import Path

APP_ID = "371ef70b-4442-4749-9ff5-d475b8646c65"
HOST = "http://mini-app.test/"
START = "2026-12-13"          # 1일차
TOTAL = 100

REPO = Path(__file__).resolve().parent.parent
WS = REPO.parent.parent        # 작업공간 루트 (mini-apps/ 가 있는 곳)
APP_DIR = WS / "mini-apps/economy-study-notes"


# ── 유틸 ────────────────────────────────────────────────────────────────
def today_kst():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Seoul")).date()
    except Exception:
        return Date.today()


def day_number(d):
    return (d - Date.fromisoformat(START)).days + 1


def state_values(path=None):
    """mini-app state get 결과에서 값(dict)만 꺼낸다."""
    if path:
        raw = Path(path).read_text(encoding="utf-8")
    else:
        raw = subprocess.run(["mini-app", "state", "get", APP_ID],
                             capture_output=True, text=True, check=True).stdout
    body = raw.split("---", 1)[1] if "---" in raw else raw
    return json.loads(body)["data"]["values"]


def brief_of(values, date, slot):
    key = ("brief_" if slot == 1 else "brief2_") + date
    try:
        b = json.loads(values.get(key) or "null")
    except json.JSONDecodeError:
        return None
    return b if isinstance(b, dict) else None


def thought_text(values, date, slot):
    key = ("thought_" if slot == 1 else "thought2_") + date
    try:
        t = json.loads(values.get(key) or "null")
    except json.JSONDecodeError:
        return "", ""
    if not isinstance(t, dict):
        return "", ""
    return (t.get("text") or "").strip(), (t.get("stance") or "").strip()


def clean_title(s):
    s = " ".join(str(s or "").split())
    return s.strip()


def optimize_png(path):
    """종이·먹 두 색 위주의 지면이라 팔레트 PNG 로 줄이면 1/3 크기가 된다."""
    try:
        from PIL import Image
    except ImportError:
        return
    try:
        im = Image.open(path).convert("RGB")
        im.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.NONE).save(path, optimize=True)
    except Exception as exc:                      # 실패해도 원본 그대로 둔다
        print(f"  (최적화 건너뜀: {exc})", file=sys.stderr)


# ── 캡처 ────────────────────────────────────────────────────────────────
CAPTURE_CSS = """
.capture .meter, .capture .daybar, .capture .tabs,
.capture .tracker, .capture .archive, .capture .foot { display:none !important }
.capture, .capture body { background:#E8E7E3 !important }
.capture body { padding:0 !important }
.capture.no-mast .mast { display:none !important }
.capture .chips, .capture .note-foot, .capture .status { display:none !important }
.capture .stamp { top:2px !important }
.capture .capture-thought {
  margin:0; padding:0 0 0 2px;
  font-family: var(--hand); font-size:16px; line-height:28px;
  color: var(--ink); word-break:keep-all; white-space:pre-wrap; text-align:left;
}
.capture .capture-stance {
  display:inline-block; margin:8px 0 0; padding:1px 7px 2px;
  border:1px solid var(--ink); font-size:9px; letter-spacing:.16em; color:var(--ink);
  opacity:.75;
}
.capture .note-empty { display:none !important }
"""

DATE_LABEL_JS = """
(date) => {
  const d = new Date(date + 'T00:00:00');
  const dow = ['일','월','화','수','목','금','토'][d.getDay()];
  const el = document.getElementById('mastDate');
  if (el) el.textContent = d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + dow + '요일';
}
"""

# 그날 지면에 없는 것(브리핑 없는 면, 내 생각 빈 면)은 지면에서 빼고 찍는다.
PREPARE_JS = """
([n, hasBrief, hasThought, stance]) => {
  const sheet = document.getElementById('sheet' + n);
  const insert = document.getElementById('insert' + n);
  const note = document.getElementById('thought' + n);
  if (!hasBrief) {
    if (sheet) sheet.style.display = 'none';
    if (insert) insert.style.display = 'none';
  }
  if (!hasThought) {
    if (note) note.style.display = 'none';
    return;
  }
  const ta = document.getElementById('text' + n);
  const lines = note.querySelector('.lines');
  const p = document.createElement('p');
  p.className = 'capture-thought';
  p.textContent = ta.value.trim();
  lines.innerHTML = '';
  lines.appendChild(p);
  const chips = note.querySelector('.chips');
  if (chips) chips.remove();
  if (stance) {
    const badge = document.createElement('span');
    badge.className = 'capture-stance';
    badge.textContent = '판단 · ' + stance;
    const title = note.querySelector('.note-title');
    if (title) title.insertAdjacentElement('afterend', badge);
  }
}
"""


def capture(values, date, out_dir, width=620, scale=2):
    """제1면·제2면을 찍어 (p1경로, p2경로, 메타)를 돌려준다."""
    from playwright.sync_api import sync_playwright

    deps = WS / ".cache/chromedeps/usr/lib/x86_64-linux-gnu"
    libs = WS / ".cache/chromedeps/lib/x86_64-linux-gnu"
    extra = os.pathsep.join(str(p) for p in (deps, libs) if p.exists())
    if extra:
        os.environ["LD_LIBRARY_PATH"] = extra + (
            os.pathsep + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

    briefs = [brief_of(values, date, 1), brief_of(values, date, 2)]
    thoughts = [thought_text(values, date, 1), thought_text(values, date, 2)]
    paths = [None, None]
    meta = {"date": date, "day": day_number(Date.fromisoformat(date)),
            "title1": clean_title(briefs[0].get("headline")) if briefs[0] else "",
            "title2": clean_title(briefs[1].get("headline")) if briefs[1] else "",
            "p1": None, "p2": None}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": 900},
                                  device_scale_factor=scale,
                                  color_scheme="light", reduced_motion="reduce")

        def serve(route):
            rel = route.request.url[len(HOST):].split("?")[0] or "index.html"
            f = APP_DIR / rel
            if not f.exists():
                return route.fulfill(status=404, body="not found")
            ctype = "text/html; charset=utf-8" if f.suffix == ".html" else "image/jpeg"
            return route.fulfill(status=200, body=f.read_bytes(), content_type=ctype)

        ctx.route(HOST + "**", serve)
        page = ctx.new_page()

        for n in (1, 2):
            has_brief = briefs[n - 1] is not None
            text, stance = thoughts[n - 1]
            if not has_brief and not text:
                continue                      # 이 면은 실을 것이 없다

            page.goto(HOST + "index.html")
            page.evaluate("""([seed, date]) => {
                localStorage.clear();
                for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v);
                sessionStorage.setItem('selected', date);
                sessionStorage.setItem('tab', String(1));
            }""", [values, date])
            page.reload()
            page.wait_for_timeout(600)
            page.evaluate(DATE_LABEL_JS, date)
            page.add_style_tag(content=CAPTURE_CSS)
            if n == 2:
                page.click("#tab2")
                page.wait_for_timeout(300)
            page.evaluate("""(noMast) => {
                const h = document.documentElement;
                h.classList.add('capture');
                h.classList.toggle('no-mast', noMast);
            }""", n == 2)
            page.evaluate(PREPARE_JS, [n, has_brief, bool(text), stance])
            page.wait_for_timeout(350)

            out = Path(out_dir) / f"{date}-p{n}.png"
            page.query_selector(".wrap").screenshot(path=str(out))
            optimize_png(out)
            paths[n - 1] = out
            meta[f"p{n}"] = f"img/{out.name}"
            print(f"  {out} ({out.stat().st_size // 1024} KB)")

        browser.close()
    return paths, meta


# ── posts.json ─────────────────────────────────────────────────────────
def update_posts(repo, meta):
    data_file = Path(repo) / "data/posts.json"
    if data_file.exists():
        data = json.loads(data_file.read_text(encoding="utf-8"))
    else:
        data = {}
    data.setdefault("start", START)
    data.setdefault("total", TOTAL)
    posts = [x for x in data.get("posts", []) if x.get("date") != meta["date"]]
    posts.append(meta)
    posts.sort(key=lambda x: x["date"], reverse=True)
    data["posts"] = posts
    data["updated"] = datetime.now().astimezone().replace(microsecond=0).isoformat()
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def main():
    ap = argparse.ArgumentParser(description="100일 노트 지면 이미지 뽑기")
    ap.add_argument("--date", default=None, help="YYYY-MM-DD (기본: 오늘·한국 시간)")
    ap.add_argument("--state", default=None, help="mini-app state get 결과 JSON 파일")
    ap.add_argument("--repo", default=str(REPO), help="사이트 저장소 경로 (기본: 이 저장소)")
    ap.add_argument("--out", default=None, help="이미지만 다른 폴더에 저장 (dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="posts.json 을 건드리지 않는다")
    ap.add_argument("--width", type=int, default=620)
    ap.add_argument("--scale", type=float, default=2)
    args = ap.parse_args()

    date = args.date or today_kst().isoformat()
    if args.out and not args.dry_run:
        print("--out 은 dry-run 확인용이다. posts.json 에 넣지 않으려면 --dry-run 을 함께 준다.",
              file=sys.stderr)
        return 2
    try:
        Date.fromisoformat(date)
    except ValueError:
        print(f"날짜 형식이 잘못됐어요: {date}", file=sys.stderr)
        return 2

    values = state_values(args.state)
    has_any = any(
        values.get(prefix + date) for prefix in ("brief_", "brief2_", "thought_", "thought2_")
    )
    if not has_any:
        print(f"{date}: 그날 저장된 기록이 없어요.")
        return 3

    out_dir = Path(args.out) if args.out else Path(args.repo) / "img"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths, meta = capture(values, date, out_dir, args.width, args.scale)
    if not any(paths):
        print(f"{date}: 지면으로 실을 내용이 없어요.")
        return 3

    if args.dry_run:
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 0

    update_posts(args.repo, meta)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
