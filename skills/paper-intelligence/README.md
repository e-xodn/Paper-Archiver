# Paper Intelligence

공통 연구 레코드 0.3.0을 작성하고 기존 0.2.0 자율주행 레코드를 그대로 읽는 **논문 1편 분석 스킬**입니다. 프로필 선택과 확장 예시는 [분류 프로필 계약](references/profile-contract.md)에 있습니다.

- `SKILL.md`: Codex/Claude Code가 참조할 워크플로 지침
- `assets/research_summary.md`: 공통 연구 요약 목차 (`assets/summary_template.md`는 0.2.0용)
- `references/`: taxonomy, 메타데이터·관계 스키마, 원문 검증 정책
- `scripts/`: 로컬 파일 초기화, PDF Figure crop, HTML 렌더링, 데이터 검증
- `tests/test_smoke.py`: 예외처리 자체 시험
- `evals/evals.json`: 향후 Claude Code/Codex에서 비교 시험할 3개 실사용 프롬프트

## 필수 환경

로컬 Ubuntu/Windows Python 3.10+ 및 `requirements.txt` 패키지. 공용 데이터 서버에는 Python이 필요하지 않습니다. 공용 서버로의 SFTP 게시는 이 스킬의 범위 밖입니다.

## 직접 실행 예시

```bash
python3 -m pip install -r requirements.txt
python3 tests/test_smoke.py
python3 tests/test_profiles.py
python3 scripts/bootstrap_paper.py --help
python3 scripts/extract_figure.py --help
python3 scripts/build_preview.py --help
python3 scripts/validate_paper.py --help
```

사실 요약과 분류는 에이전트가 **PDF를 읽은 뒤 작성**해야 합니다. Python 스크립트만 실행하는 것으로 논문 분석이 자동 수행되는 것은 아닙니다.

## 팀 운영 경계

`metadata.yaml`과 `summary.md`는 로컬 초안입니다. 기존 공용 논문의 변경 승인, SFTP 게시, 연구 관계의 사실성 확인, 저작권 검증은 이 패키지에 포함되어 있지 않습니다. `notes.md`는 개인용입니다.
