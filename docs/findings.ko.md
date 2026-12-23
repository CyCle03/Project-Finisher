# Finding 코드

Finding 코드는 외부 도구에서도 사용할 수 있는 안정적인 식별자입니다. 탐지 신뢰도가 개선되면
severity는 조정될 수 있지만, 이미 사용한 코드를 다른 의미로 재사용하지 않습니다.

| 코드 | 기본 심각도 | 의미 | 권장 대응 |
|---|---|---|---|
| ENV001 | info | Python 프로젝트를 찾지 못함 | Python 프로젝트를 지정하거나 추후 언어 지원을 기다립니다. |
| ENV002 | warning | 로컬 가상환경을 찾지 못함 | `.venv`를 만들거나 외부 환경 관리가 의도된 것인지 확인합니다. |
| DEP001 | error | 지원하는 dependency manifest 없음 | 지원되는 manifest를 추가합니다. |
| DEP002 | warning | import한 패키지가 선언되지 않음 | 배포 패키지 이름을 확인하고 dependency에 선언합니다. |
| DEP003 | error | TOML dependency 파일 파싱 실패 | TOML 문법을 수정합니다. |
| DEP004 | warning | PEP 508로 해석할 수 없는 requirement | 유효한 PEP 508 형식으로 작성합니다. |
| DEP005 | error | Python 문법 오류로 import 분석 실패 | 표시된 소스 줄을 수정합니다. |
| DEP006 | error | `package.json` 파싱 실패 | JSON 문법을 수정합니다. |
| DEP007 | info | JavaScript lock 파일 없음 | 선택한 package manager의 lock 파일을 커밋합니다. |
| DEP008 | warning | JavaScript import가 선언되지 않음 | 가장 가까운 `package.json`에 선언합니다. |
| DEP009 | warning | JavaScript 소스에 package manifest가 없음 | 외부 패키지가 필요하면 추가합니다. |
| STR001 | warning | README 없음 | 프로젝트 목적과 사용법을 문서화합니다. |
| STR002 | warning | 설치 안내 부족 | 재현 가능한 설치 명령을 추가합니다. |
| STR003 | warning | LICENSE 없음 | 라이선스를 선택하고 전문을 추가합니다. |
| STR004 | warning | `.gitignore` 없음 | Python용 ignore 파일을 추가합니다. 안전한 자동 수정이 가능합니다. |
| STR005 | warning | 검사하지 못한 경로 존재 | 권한을 수정하고 다시 검사합니다. |
| STR006 | error | `.project-finisher.toml` 파싱 실패 | TOML 문법을 수정합니다. |
| TST001 | warning | 테스트 파일 없음 | 핵심 동작을 검증하는 자동 테스트를 추가합니다. |
| GIT001 | warning | Git 저장소/worktree가 아님 | 버전 관리가 필요하면 Git을 초기화합니다. |
| GIT002 | warning | 보호용 ignore 규칙 누락 | 안전한 수정을 미리 보거나 규칙을 직접 추가합니다. |
| GIT003 | error | 민감할 수 있는 파일이 Git에 추적됨 | 추적/이력에서 제거하고 실제 credential을 교체합니다. |
| SEC001 | warning | 일반적인 credential 할당 의심 | 실제 값은 보호된 환경 설정으로 이동합니다. |
| SEC002 | critical | private key 내용 발견 | 즉시 제거·폐기·교체하고 Git 이력을 점검합니다. |
| SEC003 | critical | 알려진 credential token 형태 발견 | 즉시 폐기·교체하고 Git 이력을 점검합니다. |
| SEC004 | warning | URL에 포함된 credential 발견 | URL에서 credential을 제거하고 환경 변수로 주입합니다. |

Project Finisher는 의심되는 credential 값을 Finding에 포함하지 않습니다.
