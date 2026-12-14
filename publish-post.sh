#!/usr/bin/env bash
# 마켓 노트 — 새 브리핑 1건(또는 여러 건)을 posts.js 에 추가하고 GitHub 에 푸시한다.
#
# 사용법:
#   bash publish-post.sh new-post.json
#   bash publish-post.sh new-post.json "커밋 메시지"
#
# JSON 형식은 add-post.py / NOTES.md 참고.
# 스크립트가 하는 일: 원격 최신화 → add-post.py 검증(--dry-run) → posts.js 갱신 → 커밋 → 푸시
# 푸시 대상 브랜치는 기본 main (환경변수 BRANCH 로 바꿀 수 있음 — 검증용).
set -euo pipefail

BRANCH="${BRANCH:-main}"
JSON_IN="${1:?usage: publish-post.sh <post.json> [commit message]}"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"

GIT_NAME="sheun149"
GIT_EMAIL="361875303+sheun149@users.noreply.github.com"

JSON_PATH="$JSON_IN"
case "$JSON_PATH" in
  /*) ;;
  *) [ -f "$JSON_PATH" ] || JSON_PATH="$REPO_DIR/$JSON_PATH" ;;
esac
[ -f "$JSON_PATH" ] || { echo "JSON 파일이 없습니다: $JSON_IN" >&2; exit 1; }

# 다른 곳(수동 편집 등)에서 커밋했을 수 있으므로 원격에 맞춰 둔다
git fetch origin "$BRANCH" --quiet 2>/dev/null || true
if git rev-parse --verify --quiet "origin/$BRANCH" >/dev/null; then
  if ! git merge-base --is-ancestor "origin/$BRANCH" HEAD; then
    git pull --rebase --autostash origin "$BRANCH" --quiet
  fi
fi

python3 add-post.py "$JSON_PATH" --dry-run
python3 add-post.py "$JSON_PATH"

MSG="${2:-}"
if [ -z "$MSG" ]; then
  MSG="$(python3 - "$JSON_PATH" <<'PY'
import json, sys
p = json.load(open(sys.argv[1], encoding="utf-8"))
p = p[0] if isinstance(p, list) else p
print(f"{p.get('source', 'post')} {p.get('date', '')} 브리핑 추가 — {p.get('title', '')}")
PY
)"
fi

if git diff --quiet -- posts.js; then
  echo "posts.js 변경 없음 (이미 반영된 글일 수 있습니다): $MSG"
  exit 0
fi

git add posts.js
git -c user.name="$GIT_NAME" -c user.email="$GIT_EMAIL" commit -q -m "$MSG"

# 같은 시각에 다른 스케줄이 함께 푸시했을 수 있으니 한 번은 다시 맞춰 보고 푸시한다
if ! git push origin "HEAD:$BRANCH" 2>/tmp/market-note-push.err; then
  cat /tmp/market-note-push.err >&2
  git pull --rebase --autostash origin "$BRANCH" --quiet
  git push origin "HEAD:$BRANCH"
fi
echo "pushed $(git rev-parse --short HEAD) → $BRANCH — https://sheun149.github.io/market-note/"
