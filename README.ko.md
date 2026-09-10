# Project Finisher

[English](README.md) · [Finding 코드](docs/findings.ko.md) ·
[아키텍처](docs/architecture.ko.md) · [변경 기록](CHANGELOG.md) ·
[기여 가이드](CONTRIBUTING.ko.md)

> AI는 코드를 빠르게 만들 수 있습니다. Project Finisher는 그 코드가 실제 프로젝트로
> 실행·관리·공유·배포될 준비가 되었는지 확인합니다.

Project Finisher는 Python 및 JavaScript/TypeScript 프로젝트 전체의 상태를 정적으로 검사하는
로컬 우선 CLI입니다.
실행 환경, 의존성, 저장소 구조, 테스트 준비도, Git 위생, 보안 위험을 한 번에 확인하고
각 문제에 안정적인 코드와 구체적인 해결 방법을 제공합니다.

Ruff, mypy, pytest를 대체하지 않습니다. 이 도구들보다 한 단계 위에서 프로젝트 수준의
준비 상태를 검사합니다. 검사 대상 코드를 import하거나 실행하지 않으며 소스나 credential을
외부로 전송하지 않습니다.

## 요구사항과 설치

Python 3.10 이상이 필요합니다.

```bash
git clone https://github.com/CyCle03/Project-Finisher.git
cd Project-Finisher
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
```

개발 도구까지 설치하려면 다음 명령을 사용합니다.

```bash
python -m pip install -e '.[dev]'
```

## 빠른 시작

```bash
# 현재 디렉터리 검사
project-finisher scan .

# JSON 출력
project-finisher scan . --json

# 보안 finding만 표시
project-finisher scan . --category security

# warning 이상만 표시
project-finisher scan . --severity warning
```

`--severity`는 최소 심각도입니다. 필터는 표시되는 finding과 exit code에 적용되지만,
점수는 항상 필터링 전 전체 검사 결과를 나타냅니다.

### Exit code

- `0`: 현재 필터에서 표시할 finding 없음
- `1`: 현재 필터에서 하나 이상의 finding 발견
- `2`: 잘못된 경로나 읽기 오류 등으로 검사 실행 실패

## 안전한 자동 수정

수정 명령은 기본적으로 파일을 변경하지 않고 unified diff만 보여줍니다.

```bash
project-finisher fix .
```

미리 본 변경을 적용하려면 `--apply`를 명시합니다.

```bash
project-finisher fix . --apply
```

v0.2.0의 자동 수정은 `.gitignore`에 빠진 언어별 생성물 및 credential 패턴만 추가합니다.
사용자 코드나 dependency를 삭제하거나 임의로 변경하지 않습니다. 반복 실행해도 같은 항목을
중복 추가하지 않습니다.

## 검사 항목

- Environment: 언어 감지와 Python 로컬 virtual environment 신호
- Dependencies: requirements, PEP 621/Poetry `pyproject.toml`, Pipfile, Poetry/uv lock,
  PEP 508 requirement, 미선언 import, 일반적인 import/배포 패키지 이름 차이
- JavaScript/TypeScript: 하위 `package.json`, 일반적인 lock 파일, import와 dependency
- Structure: README, 설치 안내, LICENSE, `.gitignore`, 읽을 수 없는 경로
- Tests: `test_*.py`, `*_test.py` 테스트 파일
- Git: 일반 저장소와 worktree, ignore 규칙, 추적 중인 민감 파일
- Security: credential 할당, 알려진 token 형태, private key header

정적 분석만으로 확정할 수 없는 문제는 error로 단정하지 않고 warning 또는 info로 표시합니다.
전체 코드는 [Finding 코드 문서](docs/findings.ko.md)에서 확인할 수 있습니다.

## 검토한 Finding 제외

의도적으로 허용한 finding이나 생성 경로는 `.project-finisher.toml`에 기록할 수 있습니다.

```toml
[suppress]
codes = ["ENV002"]
paths = ["generated/**", "tests/fixtures/**"]
```

각 JSON finding에는 `low`, `medium`, `high` 중 하나인 `confidence`가 포함됩니다. suppression은
점수 계산 전에 적용되므로, 이유를 검토한 뒤 설정 파일을 저장소에 함께 커밋하는 것을 권장합니다.

## 점수

총점은 100점이며 finding에서 결정적으로 계산됩니다.

| 카테고리 | 배점 |
|---|---:|
| Environment | 20 |
| Dependencies | 20 |
| Structure | 20 |
| Tests | 15 |
| Git | 15 |
| Security | 10 |

info는 감점하지 않으며 warning 3점, error 7점, critical 12점을 해당 카테고리에서
차감합니다. 카테고리 점수는 0점 아래로 내려가지 않습니다.

## JSON 출력

JSON schema version은 현재 `1.0`입니다. 주요 필드는 다음과 같습니다.

- `summary.score`: 필터링 전 전체 점수
- `summary.finding_count`: 전체 finding 수
- `summary.displayed_finding_count`: 필터 적용 후 finding 수
- `filter`: 적용한 category와 최소 severity
- `scores`: 카테고리별 점수
- `findings`: 필터 적용 후 Finding 객체 배열

credential 값은 JSON에도 포함되지 않으며 파일과 줄 위치만 보고합니다.

## 개발 및 테스트

```bash
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy
project-finisher scan .
```

GitHub Actions는 Python 3.10, 3.11, 3.12, 3.13에서 테스트하고 lint와 type check를
별도 job으로 실행합니다.

## 현재 제한사항

- import 이름과 배포 패키지 이름 연결은 작은 내장 alias 목록을 사용하므로 확인이 필요할 수 있습니다.
- JavaScript import 검사는 보수적이며 모든 문법을 완전한 parser 수준으로 처리하지는 않습니다.
- 정적 분석만으로 선언된 dependency의 실제 런타임 사용 여부를 확정할 수 없습니다.
- 자동 수정은 현재 `.gitignore` 규칙만 지원합니다.

## 로드맵

- 더 많은 안전한 자동 수정과 patch preview
- Python packaging 및 dependency 일치 분석 강화
- JavaScript/TypeScript, Rust, Go, Java 분석기
- GitHub Actions 및 pre-commit 통합
- 선택적 AI 설명과 patch 제안

## 기여와 라이선스

[한국어 기여 가이드](CONTRIBUTING.ko.md)를 참고하세요. MIT License로 배포됩니다.
