# CH ARCHIVE

**100일 경제·VC 노트** — 2026.12.13부터 2027.03.22까지, 매일 아침 경제·산업 뉴스 두 건을 읽고
신문 지면 두 면(제1면·제2면)과 한 줄 생각을 남긴 기록. 하루치 지면을 이미지 두 장으로 그대로
올리는 정적 블로그다.

- 사이트: <https://ch-archive.github.io>
- 지면 원본: 미니앱 `📈 경제·산업 100일 노트` (`mini-apps/economy-study-notes/`)

## 구조

```
index.html                     목록 · DAY NNN / 100 · 100일 현황 (build.py 가 만든다)
posts/YYYY-MM-DD.html          하루치 글 (build.py 가 만든다)
img/YYYY-MM-DD-p1.png          그날 제1면 전면 이미지 (render_day.py 가 만든다)
img/YYYY-MM-DD-p2.png          그날 제2면 전면 이미지
data/posts.json                글 원장 — 날짜·회차·두 머리글·이미지 경로
styles.css                     사이트 스타일
404.html                       없는 주소
tools/render_day.py            저장값 → 지면 이미지 두 장 + posts.json 한 줄
tools/build.py                 posts.json → index.html · posts/*.html
```

`data/posts.json` 이 원본이다. 이미지와 이 파일만 있으면 `python3 tools/build.py` 로
사이트 전체를 언제든 다시 지을 수 있다.

## 하루치 올리기

```bash
# 그날(한국 시간) 저장값으로 지면을 뽑고, 글을 다시 짓는다
python3 tools/render_day.py            # 0=저장됨, 3=그날 기록 없음
python3 tools/build.py
git add -A && git commit -m "Day 001 · 2026-12-13" && git push
```

- `render_day.py` 는 `mini-app state get 371ef70b-4442-4749-9ff5-d475b8646c65` 의
  `brief_DATE` · `thought_DATE` · `breves_DATE` · `markets_DATE` 를 읽는다. 그날 기록이
  하나도 없으면 아무것도 쓰지 않고 종료 코드 3으로 끝난다.
- 지면은 `mini-apps/economy-study-notes/index.html` 을 헤드리스 Chromium(Playwright)으로
  열어 캡처한다. 저장값은 `localStorage` 에 심고, 앱의 날짜 이동·탭·100일 색인 같은
  군더더기는 숨긴 뒤 `.wrap` 만 찍는다(폭 620 CSS px, 2배 = 1240 px). PNG 는 팔레트 128색으로
  줄여 한 장 600~700KB로 맞춘다.
- 제1면 이미지에는 제호(製號)와 시세 한 줄이 함께 실리고, 제2면은 지면부터 시작한다.
  그 면에 브리핑이 없으면 지면 대신 `내 생각` 만 실리고, 둘 다 없으면 그 면은 빠진다.
- 날짜별 회차는 `2026-12-13 = Day 001` 로 센다(`tools/build.py` 의 `START`).

## 손보는 곳

- 제호·부제·주소: `tools/build.py` 맨 위 `MASTHEAD` · `TAGLINE` · `SITE`.
- 색·활자·여백: `styles.css`.
- 개인정보는 쓰지 않는다. 표기는 `CH ARCHIVE` / `@ch-archive` 뿐이고, 커밋 또한
  `CH Archive <368270008+ch-archive@users.noreply.github.com>` 로 남긴다.

## 배포

GitHub Pages — `main` 브랜치 루트. `.nojekyll` 이 있어 Jekyll 처리를 건너뛴다.
