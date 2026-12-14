#!/usr/bin/env python3
"""마켓 노트 아카이브에 브리핑 1건을 추가한다.

사용법:
    python3 add-post.py new-post.json          # 추가
    python3 add-post.py new-post.json --dry-run # 검증만

new-post.json 은 아래 형식의 객체 1개(또는 객체 배열)입니다.
    {
      "id": "mer-2026-12-15-224517000000",   # 고유값 (필수)
      "source": "mer",                        # mer | hankyung | mk (필수)
      "date": "2026-12-15", "time": "08:10",  # 필수
      "title": "...", "lead": "...",
      "summary": ["...", "...", "..."],       # 3줄 권장
      "thought": "...",
      "sectors": ["반도체"],
      "tickers": [{"name":"삼성전자","code":"005930","market":"KR"}],
      "up": "...", "down": "...",
      "url": "https://blog.naver.com/ranto28/...",
      "readMin": 4,
      "isExample": false
    }

스크립트는 posts.js 의 `window.ARCHIVE_DATA = [...]` 부분만 다시 씁니다.
(파일 맨 위 주석은 그대로 유지)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "posts.js"
HEADER = """/* ============================================================================
   마켓 노트 아카이브 데이터
   ----------------------------------------------------------------------------
   새 브리핑을 추가할 때는 아래 ARCHIVE_DATA 배열의 맨 앞에 객체 1개를 넣으면
   됩니다. index.html은 이 파일만 읽으므로 다른 곳은 고칠 필요가 없습니다.
   (검증·추가 도우미: `python3 add-post.py new-post.json`)

   필드 설명은 NOTES.md 참고.
   ========================================================================== */
"""
REQUIRED = ["id", "source", "date", "time", "title", "summary", "thought", "tickers", "up", "down"]
SOURCES = {"mer", "hankyung", "mk"}


def load_existing(text):
    m = re.search(r"window\.ARCHIVE_DATA\s*=\s*(\[.*\])\s*;\s*$", text, re.S)
    if not m:
        raise SystemExit("posts.js 에서 ARCHIVE_DATA 배열을 찾지 못했습니다.")
    return json.loads(m.group(1))


def validate(post):
    missing = [k for k in REQUIRED if not post.get(k)]
    if missing:
        raise SystemExit(f"필수 필드 누락: {', '.join(missing)}")
    if post["source"] not in SOURCES:
        raise SystemExit(f"source 는 {sorted(SOURCES)} 중 하나여야 합니다: {post['source']}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", post["date"]):
        raise SystemExit(f"date 형식이 YYYY-MM-DD 가 아닙니다: {post['date']}")
    if not re.fullmatch(r"\d{2}:\d{2}", post["time"]):
        raise SystemExit(f"time 형식이 HH:MM 이 아닙니다: {post['time']}")
    if not isinstance(post["summary"], list) or not post["summary"]:
        raise SystemExit("summary 는 문자열 배열이어야 합니다.")
    if not isinstance(post["tickers"], list):
        raise SystemExit("tickers 는 배열이어야 합니다.")
    for t in post["tickers"]:
        if not {"name", "code", "market"} <= set(t) or t.get("market") not in {"KR", "US"}:
            raise SystemExit(f"ticker 형식 오류: {t}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if not args:
        raise SystemExit(__doc__)
    payload = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    new = payload if isinstance(payload, list) else [payload]

    text = DATA_FILE.read_text(encoding="utf-8")
    data = load_existing(text)
    ids = {p["id"] for p in data}

    for post in new:
        validate(post)
        if post["id"] in ids:
            raise SystemExit(f"이미 있는 id 입니다: {post['id']}")
        post.setdefault("sectors", [])
        post.setdefault("readMin", 3)
        post.setdefault("isExample", False)
        post.setdefault("url", "")
        ids.add(post["id"])

    merged = new + data
    # 화면과 같은 정렬: 날짜 최신순 → 같은 날은 실제 글 먼저, 예시 글 다음 → 시각 최신순
    merged.sort(key=lambda p: (p["date"], not p.get("isExample"), p["time"]), reverse=True)

    body = HEADER + "window.ARCHIVE_DATA = " + json.dumps(merged, ensure_ascii=False, indent=2) + ";\n"
    if dry:
        print(f"[dry-run] {len(new)}건 검증 통과 · 현재 {len(data)}건 → {len(merged)}건")
        return
    DATA_FILE.write_text(body, encoding="utf-8")
    print(f"{len(new)}건 추가 · 총 {len(merged)}건  ({DATA_FILE})")


if __name__ == "__main__":
    main()
