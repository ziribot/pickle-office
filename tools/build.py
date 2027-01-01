#!/usr/bin/env python3
"""data.json → index.html 안의 pickle-data 블록 주입 + 공개 페이지 안전 점검.

사용법:
    python3 tools/build.py              # data.json을 읽어 index.html 갱신 (+ 점검)
    python3 tools/build.py --check      # 동기화 상태만 확인
    python3 tools/build.py --no-guard   # 금지어 점검만 생략

점검 항목
  1) study 블록 구조 — 도메인 4개 · 개념도 이미지 파일 존재 · 노션 링크 https
  2) 공개 금지어 — 개인정보(전화·메일)와 이력·지원 관련 단어가 없는지

매일 아침 데일리 업데이트를 반영할 때:
  data.json 의 study.daily.items / domains[].facts 만 고치고 이 스크립트를 돌리면 됩니다.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
DATA = ROOT / "data.json"
ARTICLES = ROOT / "articles.json"   # 본문 원문(공부자료 4편 + 데일리/월간 브리핑) — 선택
PATTERN = re.compile(
    r'(<script type="application/json" id="pickle-data">)(.*?)(</script>)', re.S
)

# 공개 페이지에 남으면 안 되는 말들 (개인정보 · 이력/지원 관련)
FORBIDDEN = [
    r"\bBD\b", r"연구기획", r"포트폴리오", r"이직", r"자소서", r"자기소개서", r"이력서",
    r"경력", r"경력기술서", r"면접", r"채용", r"입사", r"지원서", r"지원팀", r"지원",
    r"차바이오텍", r"경보제약", r"알지노믹스", r"한화제약", r"제이시스메디칼",
    r"녹십자웰빙", r"트라이얼인포매틱스", r"허지희",
    r"(?i)\bjihui\b", r"(?i)heojihui", r"(?i)\bjihee\b", r"(?i)\bji-hui\b", r"(?i)\bji hui\b",
    r"(?<!\d)010[-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)", r"(?<!\d)4460[-.\s]?9235(?!\d)",
    r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}",
]
FORBIDDEN_RE = [(p, re.compile(p)) for p in FORBIDDEN]


def check_study(data: dict) -> list:
    problems = []
    study = data.get("study")
    if not study:
        problems.append("study 블록이 없습니다.")
        return problems

    domains = study.get("domains") or []
    if len(domains) != 4:
        problems.append("study.domains 는 4개여야 합니다 (현재 %d개)." % len(domains))

    fig_total = 0
    for d in domains:
        did = d.get("id") or d.get("title") or "?"
        for key in ("emoji", "title", "sub", "lede", "notion"):
            if not d.get(key):
                problems.append("%s: %s 값이 비었습니다." % (did, key))
        if not str(d.get("notion", "")).startswith("https://"):
            problems.append("%s: notion 링크가 https가 아닙니다." % did)
        if not d.get("platforms"):
            problems.append("%s: platforms 가 비었습니다." % did)
        for f in d.get("figures") or []:
            fig_total += 1
            for key in ("full", "thumb", "alt", "caption", "w", "h"):
                if not f.get(key):
                    problems.append("%s: 그림 %s 의 %s 값이 비었습니다." % (did, f.get("no"), key))
            for key in ("full", "thumb", "png"):
                rel = str(f.get(key, "")).lstrip("./")
                if rel and not (ROOT / rel).exists():
                    problems.append("%s: 이미지 파일이 없습니다 — %s" % (did, rel))
    if fig_total != 8:
        problems.append("개념도는 8장이어야 합니다 (현재 %d장)." % fig_total)

    daily = study.get("daily") or {}
    if not daily.get("label"):
        problems.append("study.daily.label 이 비었습니다.")
    for it in daily.get("items") or []:
        if not it.get("kind") or not it.get("tag") or not it.get("text"):
            problems.append("데일리 항목에 kind/tag/text 누락: %s" % it)
    for key in ("hub", "dailyLog"):
        url = str((study.get(key) or {}).get("url", ""))
        if not url.startswith("https://"):
            problems.append("study.%s.url 이 https가 아닙니다." % key)
    return problems


def check_forbidden(text: str, where: str) -> list:
    hits = []
    for label, rx in FORBIDDEN_RE:
        for m in rx.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            hits.append("%s %d행: '%s' (%s)" % (where, line, m.group(0), label))
    return hits


def check_articles(data: dict) -> list:
    """articles.json 이 있으면 본문 수록 상태까지 점검한다."""
    problems = []
    art = data.get("articles")
    if not art:
        return problems
    study_art = art.get("study") or {}
    for d in (data.get("study") or {}).get("domains") or []:
        a = study_art.get(d.get("id"))
        if not a or not a.get("html"):
            problems.append("%s: 본문(article) HTML 이 없습니다." % d.get("id"))
            continue
        if a.get("figures", 0) < 1:
            problems.append("%s: 본문에 그림이 하나도 없습니다." % d.get("id"))
        for f in d.get("figures") or []:
            full = str(f.get("full", "")).lstrip("./")
            if full and full not in a["html"]:
                problems.append("%s: 본문에 %s 그림이 빠졌습니다." % (d.get("id"), full))
    readers = art.get("readers") or {}
    for key in ("daily-2027-01-02", "news-2027-01-02", "english-2027-01-02",
                "quote-2027-01-02",
                "daily-2027-01-01", "news-2027-01-01", "english-2027-01-01",
                "quote-2027-01-01", "monthly-2026-12",
                "daily-2026-12-31", "news-2026-12-31", "english-2026-12-31",
                "quote-2026-12-31",
                "daily-2026-12-30", "news-2026-12-30", "english-2026-12-30",
                "quote-2026-12-30",
                "daily-2026-12-29", "news-2026-12-29", "english-2026-12-29",
                "quote-2026-12-29",
                "daily-2026-12-28", "news-2026-12-28", "english-2026-12-28",
                "quote-2026-12-28", "weekly-2026-W52",
                "daily-2026-12-27", "news-2026-12-27", "english-2026-12-27",
                "quote-2026-12-27",
                "daily-2026-12-26", "news-2026-12-26", "english-2026-12-26",
                "quote-2026-12-26",
                "daily-2026-12-25", "news-2026-12-25", "english-2026-12-25",
                "quote-2026-12-25",
                "daily-2026-12-24", "news-2026-12-24", "english-2026-12-24",
                "quote-2026-12-24",
                "daily-2026-12-23", "news-2026-12-23", "english-2026-12-23",
                "quote-2026-12-23",
                "daily-2026-12-22", "news-2026-12-22", "english-2026-12-22",
                "quote-2026-12-22",
                "daily-2026-12-21", "news-2026-12-21", "english-2026-12-21",
                "quote-2026-12-21", "weekly-2026-W51",
                "daily-2026-12-20", "news-2026-12-20", "english-2026-12-20", "quote-2026-12-20",
                "daily-2026-12-19", "news-2026-12-19", "english-2026-12-19", "quote-2026-12-19",
                "daily-2026-12-18", "news-2026-12-18", "english-2026-12-18", "quote-2026-12-18",
                "daily-2026-12-17", "news-2026-12-17", "english-2026-12-17", "quote-2026-12-17",
                "daily-2026-12-16", "news-2026-12-16", "english-2026-12-16", "quote-2026-12-16",
                "daily-2026-12-15", "news-2026-12-15", "english-2026-12-15",
                "quote-2026-12-15",
                "daily-2026-12-14", "news-2026-12-14", "english-2026-12-14",
                "weekly-2026-W50",
                "daily-2026-12-13", "news-2026-12-13", "english-2026-12-13",
                "quote-2026-12-13",
                "daily-2026-12-12", "news-2026-12-12", "english-2026-12-12",
                "quote-2026-12-12",
                "daily-2026-12-11", "news-2026-12-11", "english-2026-12-11",
                "quote-2026-12-11", "quote-2026-12-10",
                "daily-2026-12-10", "news-2026-12-10", "english-2026-12-10",
                "daily-2026-12-09", "news-2026-12-09", "english-2026-12-09",
                "quote-2026-12-09",
                "daily-2026-12-08", "news-2026-12-08", "english-2026-12-08",
                "daily-2026-12-07", "news-2026-12-07", "english-2026-12-07",
                "quote-2026-12-07", "weekly-2026-W49",
                "daily-2026-12-06", "news-2026-12-06", "english-2026-12-06",
                "quote-2026-12-06", "daily-2026-12-05", "news-2026-12-05", "english-2026-12-05",
                "quote-2026-12-05", "daily-2026-12-04", "news-2026-12-04", "english-2026-12-04",
                "quote-2026-12-04", "daily-2026-12-03", "news-2026-12-03", "english-2026-12-03",
                "quote-2026-12-03", "daily-2026-12-02", "news-2026-12-02", "english-2026-12-02",
                "quote-2026-12-02", "daily-2026-12-01", "monthly-2026-11",
                "news-2026-12-01", "english-2026-12-01", "quote-2026-12-01"):
        r = readers.get(key)
        if not r or not r.get("html"):
            problems.append("브리핑 전문 누락: %s" % key)
    return problems


def load_payload() -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if ARTICLES.exists():
        data["articles"] = json.loads(ARTICLES.read_text(encoding="utf-8"))
    return data


def main() -> int:
    data = load_payload()
    html = HTML.read_text(encoding="utf-8")
    m = PATTERN.search(html)
    if not m:
        print("pickle-data 블록을 찾지 못했습니다.", file=sys.stderr)
        return 1

    if "--check" in sys.argv:
        same = json.loads(m.group(2)) == data
        print("in sync" if same else "out of sync")
        return 0 if same else 2

    problems = check_study(data) + check_articles(data)
    if problems:
        print("data.json 점검 실패:", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1

    payload = json.dumps(data, ensure_ascii=False, indent=2)
    new_html = html[: m.start(2)] + payload + html[m.end(2):]

    if "--no-guard" not in sys.argv:
        hits = check_forbidden(new_html, "index.html") + check_forbidden(
            DATA.read_text(encoding="utf-8"), "data.json"
        )
        if ARTICLES.exists():
            hits += check_forbidden(ARTICLES.read_text(encoding="utf-8"), "articles.json")
        if hits:
            print("공개 금지어가 발견되어 반영하지 않았습니다:", file=sys.stderr)
            for h in hits:
                print("  - " + h, file=sys.stderr)
            return 3

    HTML.write_text(new_html, encoding="utf-8")
    study = data["study"]
    fig_total = sum(len(d.get("figures") or []) for d in study["domains"])
    print(
        "index.html 갱신 완료 · 루틴 %d개 · Day %d · 공부자료 %d주제/개념도 %d장 · 데일리 %d건"
        % (
            len(data["routines"]),
            data["english"]["day"],
            len(study["domains"]),
            fig_total,
            len(study.get("daily", {}).get("items") or []),
        )
    )
    print("공개 점검 통과 · 금지어 0건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
