# The Associate

**작업 전 `../dart-agent/HANDOFF.md`를 먼저 읽을 것** — 전 프로젝트 공통 맥락과 진행 중 작업이 정리되어 있다. 사용자가 가장 중요하게 여기는 프로젝트다.

- 배포: Railway 중단 → **Oracle Cloud Always Free VM**(Osaka 리전). 스크립트·가이드는 `deploy/oracle/`
- Oracle에서는 `.env`에 `DEPLOY_MODE=1` 필수. Claude CLI 엔진은 서버에서 사용 불가
- `.env`는 저장소에 없음 → `.env.example` 참고해 재설정
