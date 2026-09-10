# Project Finisher 기여 가이드

Project Finisher 개선에 참여해 주셔서 감사합니다.

## 개발 환경

```bash
git clone https://github.com/CyCle03/Project-Finisher.git
cd Project-Finisher
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
```

## 변경 전후 검증

```bash
pytest
ruff check .
mypy
project-finisher scan .
```

Pull request를 만들기 전에 네 명령이 모두 성공해야 합니다. GitHub Actions는 Python
3.10~3.13에서 테스트를 반복하고 Ruff와 mypy를 별도로 실행합니다.

## Analyzer 추가

- 공통 `ProjectContext`를 사용하고 프로젝트를 다시 전체 순회하지 않습니다.
- 검사 대상 코드를 import하거나 실행하지 않습니다.
- symbolic link를 따라 프로젝트 경계 밖의 파일을 읽지 않습니다.
- 확정할 수 없는 정적 분석 결과는 warning 또는 info로 분류합니다.
- 새 의미에는 새 Finding 코드를 할당하고 기존 코드를 재사용하지 않습니다.
- message에는 문제를, recommendation에는 사용자가 실행할 수 있는 대응을 작성합니다.

테스트에는 정상 프로젝트, 예상 finding, 잘못된 입력, redaction이나 symbolic-link 경계 같은
보안 동작이 포함되어야 합니다.

## Fixer 추가

- 기본 동작은 파일을 변경하지 않는 dry-run이어야 합니다.
- 적용 전에 unified diff를 제공해야 합니다.
- 명시적인 `--apply`가 있을 때만 파일을 기록합니다.
- 반복 적용해도 결과가 달라지지 않는 idempotent 동작이어야 합니다.
- 사용자 코드 삭제, 임의 dependency 제거, credential 자동 변경은 허용하지 않습니다.

테스트나 예제에 실제 credential을 사용하지 마세요. 보안 finding과 JSON 출력에 의심 값의
원문이 포함되지 않는지도 반드시 검증해야 합니다.
