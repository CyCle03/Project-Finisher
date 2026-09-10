# 아키텍처

## 처리 흐름

```text
프로젝트 경로
  → ProjectContext 파일 인덱스
  → 독립 Analyzer 모음
  → Finding 정렬 및 점수 계산
  → Terminal 또는 JSON Reporter
```

`ProjectContext`는 프로젝트 파일을 한 번만 순회해 analyzer가 공유할 인덱스를 만듭니다.
`.git`, 가상환경, cache, build 결과, `node_modules` 같은 디렉터리를 제외하고 symbolic link를
따라가지 않습니다. 이 경계는 성능 최적화인 동시에 프로젝트 외부 파일을 읽지 않기 위한
보안 장치입니다.

각 analyzer는 context를 입력받아 immutable `Finding` 목록을 반환합니다. Reporter는 분석을
수행하지 않고 완성된 `ScanResult`만 표현하므로 terminal과 JSON 결과의 의미가 일치합니다.

## Finding 모델

```python
Finding(
    category="security",
    severity=Severity.WARNING,
    code="SEC001",
    message="Possible hard-coded credential (value redacted)",
    recommendation="Move the value to protected configuration.",
    file="settings.py",
    line=14,
    fixable=False,
)
```

코드 prefix는 `ENV`, `DEP`, `STR`, `TST`, `GIT`, `SEC`입니다. 코드는 공개 계약이므로 기존
의미를 호환되지 않게 변경하거나 다른 검사에 재사용하지 않습니다.

## 점수 계산

카테고리 배점은 Environment 20, Dependencies 20, Structure 20, Tests 15, Git 15,
Security 10으로 총 100점입니다. Finding 하나마다 info 0, warning 3, error 7,
critical 12점을 해당 카테고리에서 차감하며 최저 점수는 0입니다.

출력 필터는 점수를 바꾸지 않습니다. JSON의 `finding_count`는 전체 결과,
`displayed_finding_count`는 필터 적용 결과를 의미합니다.

## 안전한 수정

수정 계획은 분석과 분리합니다. 기본 `fix` 명령은 unified diff만 생성하며 `--apply`가 있을
때만 기록합니다. 변경 내용은 대상 파일과 같은 디렉터리의 임시 파일에 쓴 다음 atomic replace로
교체합니다. 현재 fixer는 `.gitignore` 규칙을 추가할 뿐 사용자 코드를 삭제하거나 dependency를
변경하지 않습니다.

## 확장 방법

새 analyzer는 `category`와 `analyze(context)`를 구현하고 공통 Finding을 반환해야 합니다.
다른 언어 지원은 언어별 analyzer를 추가하되 Git, 구조, 보안처럼 언어에 독립적인 검사는
재사용하는 방향으로 확장합니다.

모든 새 finding에는 안정적인 코드, 실행 가능한 권장 조치, 정상/실패/잘못된 입력 테스트가
필요합니다.

## 언어 라우팅과 suppression

`ProjectContext.languages`가 언어별 analyzer를 선택하고 저장소 공통 검사는 모든 언어에
재사용됩니다. 하위 manifest를 검색해 모노레포를 지원합니다. 검토가 끝난 코드와 glob 경로는
`.project-finisher.toml`에서 제외할 수 있으며 점수 계산 전에 적용됩니다. 모든 finding에는
탐지 확실성을 나타내는 confidence가 포함됩니다.
