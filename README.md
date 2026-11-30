# 🏢 피히클 비서실

지희 님의 하루를 대신 챙기는 개인 비서실 대시보드입니다.
매일 아침 7시 루틴(브리핑 · 뉴스 · 비즈니스 영어 · 명언)과 8시 모닝콜, 평일 영어 전화 회화,
주간·월간 리포트에 더해, 바이오·의료기기·AI 모달리티 공부자료 4개 축과 개념도 8장이 한 화면에 모여 있습니다.

> 공개 페이지입니다. 전화번호·이메일·주소 같은 개인정보와 개인적인 자료는 담지 않았습니다.

## 구성

| 파일 | 역할 |
| --- | --- |
| `index.html` | 대시보드 본체 (단일 페이지, 외부 프레임워크 없음) |
| `data.json` | 화면에 뿌려지는 데이터 (루틴·영어 진도·케어 항목·공부자료·데일리 피드) |
| `articles.json` | **본문 전문** — 공부자료 4편(그림 위치 포함) + 데일리/월간 브리핑·뉴스·영어·명언 원문을 웹용 HTML로 담은 파일 |
| `assets/room.png` | 아이소메트릭 비서실 일러스트 원본 |
| `assets/room.webp` · `assets/room.jpg` | 웹용 경량 이미지 (페이지가 실제로 불러오는 파일) |
| `assets/study/*.png` | 개념도 원본 8장 |
| `assets/study/*.webp` · `*.thumb.webp` | 개념도 웹용(라이트박스용 / 카드 썸네일용) |
| `tools/build.py` | `data.json` + `articles.json` → `index.html` 주입 + 공개 점검 스크립트 |

## 매일 갱신하는 법

`data.json`만 고치고 스크립트를 돌리면 페이지 전체(날짜, Day 진도, 카드 내용)가 함께 바뀝니다.

```bash
# 1) data.json 수정 (updated, english.day, routines, care ...)
# 2) index.html에 반영
python3 tools/build.py

# 3) 반영 확인
python3 tools/build.py --check   # → in sync
```

주로 손대는 값:

- `updated` — 마지막 업데이트 날짜 (`YYYY-MM-DD`)
- `english.day` — 완료한 Day 수 (1~30). 진행 바와 30칸 눈금이 자동으로 따라갑니다.
- `english.next` — 다음 회차 제목·설명
- `routines[]` — 루틴 카드 (시간·이모지·설명·태그·`cat`: `morning` / `call` / `periodic`)
- `study.daily` — 오늘의 데일리 업데이트 피드 (라벨·한 줄 요약·원문 링크)
- `study.domains[].platforms` / `.facts` — 4개 주제의 세부 플랫폼·한 줄 체크
- `articles.json` — `study.<id>.html`(공부자료 본문) 과 `readers.<key>.html`(브리핑 전문). 브리핑을 갱신할 때는 해당 `readers` 항목의 `html`·`summary`·`label`만 바꾸면 사이트의 브리핑 아카이브 카드와 리더 모달에 그대로 반영됩니다.

`tools/build.py`는 반영 전에 세 가지를 점검합니다.

1. **study 구조** — 주제 4개, 개념도 8장, 이미지 파일 존재, 노션 링크 `https`
2. **본문 수록** — 4개 주제 본문과 그림·브리핑 전문이 `articles.json`에 들어 있는지
3. **공개 금지어** — 전화·메일 같은 개인정보와 이력/지원 관련 단어가 있으면 반영하지 않고 멈춥니다. (`--no-guard` 로 생략)

## 로컬에서 보기

```bash
cd pickle-office
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000
```

`index.html`을 파일로 바로 열어도 동작합니다(데이터가 페이지 안에 함께 들어 있습니다).

## 배포

GitHub Pages — `main` 브랜치 루트를 그대로 서빙합니다. 빌드 단계 없음.
