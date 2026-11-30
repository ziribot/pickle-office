#!/usr/bin/env bash
# 피히클 비서실 배포 스크립트
# 저장소(ziribot/pickle-office)가 준비되어 있으면 푸시 → GitHub Pages 활성화 → 상태 확인까지 수행합니다.
set -euo pipefail

REPO="ziribot/pickle-office"
URL="https://ziribot.github.io/pickle-office/"
cd "$(dirname "$0")"

echo "1) 저장소 확인 중… (${REPO})"
if ! gh api "repos/${REPO}" --jq .full_name >/dev/null 2>&1; then
  echo "   ✗ 저장소가 없습니다. github.com/new 에서 'pickle-office' (Public, 빈 저장소)를 먼저 만들어 주세요." >&2
  exit 1
fi
gh api "repos/${REPO}" --jq '"   ✓ " + .full_name + " (" + .visibility + ")"'

echo "2) 커밋 확인"
if ! git rev-parse --git-dir >/dev/null 2>&1; then
  git init -q
fi
git add -A
if ! git diff --cached --quiet; then
  git -c user.name="ziribot" -c user.email="ziribot@users.noreply.github.com" \
      commit -q -m "chore: update 피히클 비서실 dashboard"
fi
git branch -M main

echo "3) 푸시"
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "https://github.com/${REPO}.git"
else
  git remote add origin "https://github.com/${REPO}.git"
fi
git push -u origin main

echo "4) GitHub Pages 활성화"
if gh api "repos/${REPO}/pages" >/dev/null 2>&1; then
  echo "   • 이미 활성화되어 있습니다."
else
  gh api -X POST "repos/${REPO}/pages" -f "source[branch]=main" -f "source[path]=/" >/dev/null
  echo "   ✓ 활성화 요청 완료"
fi

echo "5) 상태"
for i in $(seq 1 12); do
  status=$(gh api "repos/${REPO}/pages" --jq '.status' 2>/dev/null || echo "pending")
  echo "   시도 ${i}: ${status}"
  [ "$status" = "built" ] && break
  sleep 10
done
echo "   라이브 URL: ${URL}"
