#!/usr/bin/env bash
# 코드 업데이트: GitHub 최신 main 받기 → 패키지 갱신 → 재시작 → 헬스체크.
#     sudo bash /opt/the-associate/deploy/oracle/update.sh
set -euo pipefail
APP_DIR="/opt/the-associate"
BRANCH="${BRANCH:-main}"
if [ "$(id -u)" -ne 0 ]; then exec sudo -E bash "$0" "$@"; fi

git -C "$APP_DIR" fetch origin "$BRANCH"
git -C "$APP_DIR" reset --hard "origin/$BRANCH"      # .env 는 git 밖이라 유지된다
"$APP_DIR/.venv/bin/pip" install -q -r "$APP_DIR/requirements.txt"
chown -R associate:associate "$APP_DIR"
systemctl restart the-associate
sleep 4
curl -fsS http://127.0.0.1:8000/healthz && echo && echo "업데이트 완료: $(git -C "$APP_DIR" log --oneline -1)"
