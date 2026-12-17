"""SKSQ_실행.bat 보조: 서버가 /healthz 에 응답하면 그때 브라우저를 연다.

서버 기동에 ~10초가 걸린다. 그 전에 브라우저를 열면 서비스워커가 '네트워크에 연결되지
않았습니다' 오프라인 화면을 띄운다. 90초 안에 안 뜨면 그냥 연다(오류 화면이라도 보이게).

    python open_when_ready.py           # 뜰 때까지 기다렸다가 연다
    python open_when_ready.py --check   # 이미 떠 있으면 브라우저 열고 exit 0, 아니면 exit 1
"""
import sys
import time
import urllib.request
import webbrowser

URL = "http://localhost:8501"
HEALTH = "http://127.0.0.1:8501/healthz"


def up() -> bool:
    try:
        urllib.request.urlopen(HEALTH, timeout=2)
        return True
    except Exception:
        return False


if "--check" in sys.argv:
    if up():
        webbrowser.open(URL)
        sys.exit(0)
    sys.exit(1)

deadline = time.time() + 90
while time.time() < deadline and not up():
    time.sleep(0.5)
webbrowser.open(URL)
