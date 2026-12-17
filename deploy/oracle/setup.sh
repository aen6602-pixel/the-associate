#!/usr/bin/env bash
# The Associate — Oracle Cloud (Ubuntu 24.04) 최초 설치 스크립트.
#
# 쓰는 법 (VM 에 SSH 로 들어가서, 홈 디렉터리에 이 파일과 .env 를 올려둔 뒤):
#     bash setup.sh
#
# 하는 일
#   1) 패키지 설치 (python3.12 venv, git, caddy) + 스왑 2GB + 시간대 Asia/Seoul
#   2) 저장소 clone → venv → requirements 설치
#   3) .env 배치 + 배포 필수값(DEPLOY_MODE·DATA_DIR·SESSION_SECRET·APP_USERS) 채우기
#   4) systemd 서비스(the-associate) 등록 — 부팅 시 자동 시작, 죽으면 자동 재시작
#   5) Caddy 로 HTTPS (https://<IP>.sslip.io, Let's Encrypt 자동 발급)
#   6) Oracle Ubuntu 이미지의 iptables 에 80/443 허용
#
# 여러 번 실행해도 안전하다(이미 된 단계는 건너뛰거나 덮어쓴다).
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/aen6602-pixel/the-associate.git}"
BRANCH="${BRANCH:-main}"
APP_DIR="/opt/the-associate"
DATA_DIR="/var/lib/the-associate"
SVC_USER="associate"
PORT=8000

say() { printf '\n\033[1;33m== %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m[오류] %s\033[0m\n' "$*" >&2; exit 1; }

if [ "$(id -u)" -ne 0 ]; then exec sudo -E bash "$0" "$@"; fi
HOME_DIR="$(getent passwd "${SUDO_USER:-ubuntu}" | cut -d: -f6)"
ENV_SRC="${ENV_SRC:-$HOME_DIR/.env}"

# ── 1. 시스템 ────────────────────────────────────────────────────
say "1/6 시스템 패키지"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-dev build-essential \
    libxml2-dev libxslt1-dev git curl debian-keyring debian-archive-keyring \
    apt-transport-https iptables-persistent
timedatectl set-timezone Asia/Seoul || true

if ! swapon --show | grep -q /swapfile; then
    fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
    grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

if ! command -v caddy >/dev/null; then
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
        | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
        > /etc/apt/sources.list.d/caddy-stable.list
    apt-get update -y && apt-get install -y caddy
fi

id "$SVC_USER" >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin "$SVC_USER"
mkdir -p "$DATA_DIR" && chown "$SVC_USER:$SVC_USER" "$DATA_DIR"

# ── 2. 코드 ──────────────────────────────────────────────────────
say "2/6 저장소 받기 ($REPO_URL, $BRANCH)"
git config --global --add safe.directory "$APP_DIR"
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" fetch origin "$BRANCH" && git -C "$APP_DIR" reset --hard "origin/$BRANCH"
else
    if ! git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"; then
        die "clone 실패. 저장소가 Private 이면 README 의 'Private 저장소' 절을 따라 REPO_URL 을 바꿔 다시 실행하세요."
    fi
fi

say "3/6 파이썬 패키지 (ARM 이면 몇 분 걸림)"
[ -x "$APP_DIR/.venv/bin/python" ] || python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip -q
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"

# ── 3. 비밀값 ────────────────────────────────────────────────────
say "4/6 .env"
ENV_DST="$APP_DIR/.env"
if [ ! -f "$ENV_DST" ]; then
    [ -f "$ENV_SRC" ] || die "$ENV_SRC 가 없습니다. PC 의 .env 를 먼저 scp 로 올려주세요(README 3단계)."
    cp "$ENV_SRC" "$ENV_DST"
fi
# Windows 에서 온 파일이면 CRLF 제거
sed -i 's/\r$//' "$ENV_DST"

set_env() {  # set_env KEY VALUE — 기존 줄을 지우고 새로 추가 (값에 & | / 가 있어도 안전)
    grep -vE "^$1=" "$ENV_DST" > "$ENV_DST.tmp" || true
    printf '%s=%s\n' "$1" "$2" >> "$ENV_DST.tmp"
    mv "$ENV_DST.tmp" "$ENV_DST"
}
get_env() { grep -E "^$1=" "$ENV_DST" | tail -1 | cut -d= -f2- || true; }

set_env DEPLOY_MODE 1          # Oracle 은 자동 감지가 안 된다 — 이게 없으면 로그인 게이트가 꺼진다
set_env DATA_DIR "$DATA_DIR"
[ -n "$(get_env SESSION_SECRET)" ] || set_env SESSION_SECRET "$(python3 -c 'import secrets;print(secrets.token_hex(32))')"

if [ -z "$(get_env APP_USERS)" ]; then
    echo
    echo "로그인 계정을 정합니다. 형식: 이름:비밀번호,이름2:비밀번호2  (예: sanghwa:긴비밀번호)"
    read -r -p "APP_USERS = " users
    [ -n "$users" ] || die "APP_USERS 가 비어 있으면 앱이 열리지 않습니다."
    set_env APP_USERS "$users"
    admin="${users%%:*}"
    [ -n "$(get_env ADMIN_USERS)" ] || set_env ADMIN_USERS "$admin"
fi
chown "$SVC_USER:$SVC_USER" "$ENV_DST" && chmod 600 "$ENV_DST"
chown -R "$SVC_USER:$SVC_USER" "$APP_DIR"

# 기존 Market Muse DB 가 있으면 데이터 폴더로 (첫 실행만)
if [ -f "$HOME_DIR/muse.db" ] && [ ! -f "$DATA_DIR/muse.db" ]; then
    cp "$HOME_DIR/muse.db" "$DATA_DIR/muse.db" && chown "$SVC_USER:$SVC_USER" "$DATA_DIR/muse.db"
fi

# ── 4. 서비스 ────────────────────────────────────────────────────
say "5/6 systemd 서비스"
cat > /etc/systemd/system/the-associate.service <<EOF
[Unit]
Description=The Associate (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
User=$SVC_USER
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/.venv/bin/uvicorn server.main:app --host 127.0.0.1 --port $PORT --proxy-headers --forwarded-allow-ips 127.0.0.1
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now the-associate
systemctl restart the-associate

# ── 5. HTTPS ─────────────────────────────────────────────────────
say "6/6 HTTPS (Caddy) + 방화벽"
PUBLIC_IP="${PUBLIC_IP:-$(curl -s https://api.ipify.org || true)}"
[ -n "$PUBLIC_IP" ] || die "공인 IP 를 알 수 없습니다. PUBLIC_IP=1.2.3.4 bash setup.sh 로 다시 실행하세요."
HOST="${DOMAIN:-${PUBLIC_IP//./-}.sslip.io}"

cat > /etc/caddy/Caddyfile <<EOF
$HOST {
    encode gzip
    reverse_proxy 127.0.0.1:$PORT {
        flush_interval -1      # SSE 스트리밍을 버퍼링하지 않는다
        transport http {
            read_timeout 10m   # 긴 DCF 조사도 끊기지 않게
        }
    }
}
EOF
systemctl reload caddy || systemctl restart caddy

# Oracle Ubuntu 이미지는 iptables 에 22 번만 열고 나머지를 REJECT 한다.
# REJECT 규칙보다 앞에 넣어야 효과가 있다.
for p in 80 443; do
    iptables -C INPUT -p tcp -m state --state NEW --dport "$p" -j ACCEPT 2>/dev/null && continue
    n="$(iptables -L INPUT --line-numbers -n | awk '/REJECT/{print $1; exit}')"
    if [ -n "$n" ]; then
        iptables -I INPUT "$n" -p tcp -m state --state NEW --dport "$p" -j ACCEPT
    else
        iptables -A INPUT -p tcp -m state --state NEW --dport "$p" -j ACCEPT
    fi
done
netfilter-persistent save >/dev/null

# ── 확인 ─────────────────────────────────────────────────────────
sleep 4
if curl -fsS "http://127.0.0.1:$PORT/healthz"; then
    echo
    say "완료"
    echo "  주소:   https://$HOST"
    echo "  (인증서 발급에 1~2분 걸릴 수 있음. 안 열리면 README '안 될 때' 참고)"
    echo "  로그:   sudo journalctl -u the-associate -f"
else
    die "앱이 응답하지 않습니다. sudo journalctl -u the-associate -n 80 로 로그를 확인하세요."
fi
