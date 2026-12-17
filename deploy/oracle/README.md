# Oracle Cloud 무료 VM 배포 (Always Free)

결과물: `https://<공인IP>.sslip.io` — 이 URL 과 계정(APP_USERS)만 주면 누구나 브라우저로 쓴다.
PC 를 꺼도 돌아가고, 비용은 0원(Always Free 한도 안).

사람이 할 일은 **1~4단계(웹 콘솔 클릭)** 와 **5단계 명령 두 줄**이 전부다. 나머지는 `setup.sh` 가 한다.

---

## 1. 계정 만들기

https://www.oracle.com/kr/cloud/free/ → 무료로 시작하기

- 카드 등록은 본인확인용이다(Always Free 자원만 쓰면 청구되지 않음).
- **Home Region 은 한국(Seoul/Chuncheon), 목록에 없으면 `Japan Central (Osaka)` 나 `Japan East (Tokyo)`.**
  ⚠️ 나중에 바꿀 수 없고, Always Free VM 은 Home Region 에만 만들 수 있다.
  (가입 화면에 한국 리전이 안 보이는 경우가 있다. 일본 리전도 한국 소스(네이버·DART) 조회에 문제없다 —
  예전 Railway 는 싱가포르에서 돌았다.)

## 2. VM 만들기

콘솔 → ☰ → Compute → **Instances** → **Create instance**

| 항목 | 값 |
|---|---|
| Name | `the-associate` |
| Image | **Canonical Ubuntu 24.04** (Change image 에서 선택) |
| Shape | Change shape → Ampere → **VM.Standard.A1.Flex**, OCPU **2**, Memory **12 GB** (Always Free eligible 표시 확인) |
| Networking | 기본값(새 VCN 생성) · **Assign a public IPv4 address = 예** |
| SSH keys | **Generate a key pair for me** → **Save private key** 눌러 다운로드 |

> **"Out of capacity" 가 뜨면**: 무료 ARM 재고가 없는 것. 몇 시간~하루 뒤 다시 시도하거나,
> Shape 를 **VM.Standard.E2.1.Micro**(AMD, 1GB)로 — 느리지만 돌아간다(setup 이 스왑 2GB 를 붙인다).

만들어지면 인스턴스 화면의 **Public IP address** 를 적어둔다.

## 3. 포트 열기 (80, 443)

인스턴스 화면 → Primary VNIC 의 **Subnet** 링크 → **Security Lists** → Default Security List →
**Add Ingress Rules** 를 두 번:

| Source CIDR | IP Protocol | Destination Port |
|---|---|---|
| `0.0.0.0/0` | TCP | `80` |
| `0.0.0.0/0` | TCP | `443` |

(서버 안쪽 iptables 는 setup.sh 가 연다.)

## 4. 키 파일 정리 (PC, PowerShell)

다운받은 키를 옮기고 권한을 본인만 읽게 한다 — 안 하면 ssh 가 `UNPROTECTED PRIVATE KEY` 로 거부한다.

```powershell
mkdir $HOME\.ssh -Force
move $HOME\Downloads\ssh-key-*.key $HOME\.ssh\oracle_associate.key
icacls $HOME\.ssh\oracle_associate.key /inheritance:r /grant:r "$($env:USERNAME):R"
```

## 5. 올리고 실행

프로젝트 폴더에서 (`<IP>` 를 바꿔서):

```powershell
scp -i $HOME\.ssh\oracle_associate.key .env deploy\oracle\setup.sh muse.db ubuntu@<IP>:~
ssh -i $HOME\.ssh\oracle_associate.key ubuntu@<IP>
```

서버에 들어가면:

```bash
bash setup.sh
```

중간에 **로그인 계정**을 묻는다 → `sanghwa:긴비밀번호,동료:비밀번호2` 형식.
끝나면 `주소: https://xxx-xxx-xxx-xxx.sslip.io` 가 찍힌다.

> `.env` 에는 API 키와 텔레그램 세션이 들어 있다. 서버에선 `/opt/the-associate/.env`
> (권한 600)로 옮겨지니, 홈에 남은 사본은 확인 후 `rm ~/.env` 로 지워도 된다.

### Private 저장소면

clone 이 실패한다. 서버에서 읽기전용 Deploy key 를 만들어 GitHub 에 등록한 뒤 다시 실행:

```bash
sudo ssh-keygen -t ed25519 -N "" -f /root/.ssh/id_ed25519
sudo sh -c 'ssh-keyscan github.com >> /root/.ssh/known_hosts'
sudo cat /root/.ssh/id_ed25519.pub     # 이 한 줄을 복사
```

GitHub 저장소 → Settings → **Deploy keys** → Add (Allow write 체크 **안 함**) → 붙여넣기.

```bash
REPO_URL=git@github.com:aen6602-pixel/the-associate.git bash setup.sh
```

---

## 코드 업데이트

PC 에서 `main` 에 push 한 뒤:

```powershell
ssh -i $HOME\.ssh\oracle_associate.key ubuntu@<IP> "sudo bash /opt/the-associate/deploy/oracle/update.sh"
```

## 운영 명령 (서버에서)

| 하고 싶은 것 | 명령 |
|---|---|
| 실시간 로그 | `sudo journalctl -u the-associate -f` |
| 재시작 | `sudo systemctl restart the-associate` |
| 계정·키 바꾸기 | `sudo nano /opt/the-associate/.env` → 재시작 |
| 대화기록·캐시 위치 | `/var/lib/the-associate` |

## 안 될 때

- **https 주소가 안 열림** → 3단계 Ingress 규칙 확인. 그 다음 `sudo journalctl -u caddy -n 50`
  (인증서 발급 실패 메시지가 보통 원인을 말해준다).
- **회사망에서 ssh(22번)가 막힘** → Oracle 콘솔 우상단 **Cloud Shell**(브라우저 터미널) 에서
  키를 업로드해 접속하거나, 집 네트워크에서 진행.
- **로그인 화면이 안 나오고 바로 열림** → `.env` 에 `DEPLOY_MODE=1` 과 `APP_USERS` 가 있는지.
- **한동안 아무도 안 쓰면 VM 이 회수될 수 있음** — Oracle 은 Always Free 인스턴스가 7일간
  CPU 사용률이 매우 낮으면 정지시킬 수 있다. 정지되면 콘솔에서 **Start** 만 누르면 된다
  (디스크·설정은 그대로).
- **Claude 엔진**은 서버에서 쓸 수 없다(로컬 CLI 로그인 방식). 배포 모드에서 목록에서 자동으로 숨겨진다.
