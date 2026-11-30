#!/usr/bin/env python3
"""data.json → index.html 안의 pickle-data 블록 주입 (매일 아침 갱신용).

사용법:
    python3 tools/build.py            # data.json을 읽어 index.html 갱신
    python3 tools/build.py --check    # 동기화 상태만 확인
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
DATA = ROOT / "data.json"
PATTERN = re.compile(
    r'(<script type="application/json" id="pickle-data">)(.*?)(</script>)', re.S
)

def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    html = HTML.read_text(encoding="utf-8")
    m = PATTERN.search(html)
    if not m:
        print("pickle-data 블록을 찾지 못했습니다.", file=sys.stderr)
        return 1
    if "--check" in sys.argv:
        same = json.loads(m.group(2)) == data
        print("in sync" if same else "out of sync")
        return 0 if same else 2
    HTML.write_text(html[: m.start(2)] + payload + html[m.end(2):], encoding="utf-8")
    print(f"index.html 갱신 완료 · 루틴 {len(data['routines'])}개 · Day {data['english']['day']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
