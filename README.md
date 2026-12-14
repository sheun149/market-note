# 마켓 노트 (Market Note)

메르 블로그 분석과 한국경제·매일경제 장전 업황 브리핑, 연관 종목 판단을 **날짜별로 쌓아 두고**
종목·키워드로 다시 찾는 투자 브리핑 아카이브입니다.

**라이브:** https://sheun149.github.io/market-note/

## 구조

| 파일 | 역할 |
|---|---|
| `index.html` | 앱 전체 (HTML·CSS·JS 한 파일, 빌드 없음) |
| `posts.js` | 브리핑 데이터 — `window.ARCHIVE_DATA` 배열 하나 |
| `add-post.py` | 브리핑 1건 추가 도우미 (검증 + `posts.js` 갱신) |
| `publish-post.sh` | 추가 → 커밋 → 푸시 한 번에 |
| `PretendardVariable.woff2` | 본문 폰트 (상대 경로) |
| `NOTES.md` | 데이터 필드 설명과 화면 구성 |

## 브리핑 추가하기

`posts.js` 배열 맨 앞에 객체 1개를 넣으면 끝입니다. 화면 정렬은 앱이 하므로 배열 순서는 상관없습니다
(날짜 최신순 → 같은 날은 실제 글 먼저·예시 글 다음 → 시각 최신순).

```bash
# 검증만
python3 add-post.py new-post.json --dry-run

# 검증 + 파일 갱신
python3 add-post.py new-post.json

# 검증 + 갱신 + 커밋 + 푸시 (푸시 후 Pages 자동 반영, 1~2분)
bash publish-post.sh new-post.json
```

`new-post.json` 예시:

```json
{
  "id": "mer-2026-12-16-081000000000",
  "source": "mer",
  "date": "2026-12-16",
  "time": "08:10",
  "title": "제목",
  "lead": "상세 상단 한 줄 리드",
  "summary": ["핵심 1", "핵심 2", "핵심 3"],
  "thought": "콩이의 생각",
  "sectors": ["반도체", "메모리"],
  "tickers": [{"name": "삼성전자", "code": "005930", "market": "KR"}],
  "up": "상승 시나리오",
  "down": "하락 리스크",
  "url": "https://blog.naver.com/ranto28/000000000000",
  "readMin": 4,
  "isExample": false
}
```

- `source`: `mer`(메르 블로그) · `hankyung`(한국경제) · `mk`(매일경제)
- `id`: 고유값. 예 `mer-2026-12-16-081000000000`, `hankyung-2026-12-16-0730`, `mk-2026-12-16-0730`
- `tickers[].market`: `KR` | `US`
- 필드 전체 설명은 `NOTES.md`

## 자동 누적

아침 장전 브리핑과 메르 블로그 새 글 분석이 끝나면, 각 실행이 `publish-post.sh`로 이 저장소에
커밋·푸시해 새 브리핑이 자동으로 누적됩니다. (장전 브리핑은 한국경제·매일경제 두 건으로 나눠 넣습니다.)
