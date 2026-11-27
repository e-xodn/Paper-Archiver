# {논문 제목 (원문 제목 유지)}

> **Paper ID:** `{paper_id}` · **Year:** `{year}` · **근거 범위:** `{full_text/abstract_only}` · **분류 검토:** `{proposed/reviewed}` · **Revision:** `{revision}`

## 한눈에 보는 요약
{한국어 2~3문장: 문제 / 접근법 / 의미. 논문 원문에서 확인된 내용만 사실처럼 표현. 첫 기술명은 예: 주행가능성 추정(Traversability Estimation)처럼 병기.}

## 연구 문제 (Research Problem)
{핵심 문제와 기존 접근의 부족함을 2~4문장으로. 확신이 부족하면 [해석] 표기.}

## 핵심 아이디어와 기여 (Key Contributions)
- [원문 확인] {핵심 기여 1} — `{§ 또는 page}`
- [원문 확인] {핵심 기여 2} — `{§ 또는 page}`

## 기존 연구 대비 차별점 (Difference from Prior Work)
{논문의 주장: 1~3문장. 분석자 비교 판단은 [AI 해석]으로 별도 표시.}

## 모델 구조와 Figure (Architecture)
- **원문 Figure:** `{Fig. N, p.N}` 또는 `확인 불가 / 해당 Figure 없음`
- **캡션:** `{논문에 실린 정확한 캡션 또는 사용 권한상 생략}`
- **그림:** `{figures/figure_N.png}` 또는 `공용 이미지 미포함: 원문 p.N 참조`
- **출처·이용조건:** `{논문/URL, permitted/restricted/unknown}`
- **구조 설명:** {한국어 1~3문장. 실제 그림에서 확인한 구성요소와 데이터 흐름만.}
- **재구성 도식(선택):** `{파일 경로}` — **AI 재구성 / 원문 아님**

## 핵심 결과와 해석 (Key Results)
> **핵심 해석:** {논문의 가장 중요한 결론을 수치 나열이 아닌 한 문장으로 설명. 무엇이 좋아지고 무엇이 trade-off인지 명시.}

| 비교 조건 | 핵심 지표 1 | 핵심 지표 2 | 해석 |
|---|---:|---:|---|
| {baseline 또는 설정 A} | {값} | {값} | {짧은 의미} |
| {제안법 또는 설정 B} | {값} | {값} | {짧은 의미} |

- [원문 확인] {가장 중요한 표의 번호·페이지·실험 조건과 핵심 수치}
- [AI 해석 / 검토 필요] {표가 지지하는 범위와 지지하지 않는 범위. fine-tuning, 내부 데이터, 평가 protocol 등 비교 제약을 명시}

{정량 비교가 없는 논문이면 표를 억지로 만들지 말고 “원문에 직접 비교 가능한 핵심 정량표 없음”이라고 적은 뒤, 검증된 정성 결과를 bullet로 정리한다.}

## 연구 한계 (Limitations)
**저자가 명시한 한계 [원문 확인]**
- {저자가 직접 기술한 한계 / 원문 위치 / 없으면 "명시적 한계 확인 불가"}

**분석자의 해석 [AI 해석 / 검토 필요]**
- {추론된 한계 / 추론 근거 / 반례 확인 필요 여부}

## 후속 연구 과제 (Future Directions)
**저자가 제안한 과제 [원문 확인]**
- {과제 / 원문 위치 / 없으면 "명시적 후속 과제 확인 불가"}

**Research Gap 후보 [AI 추론 / 검증 필요]**
- {후속 탐색 질문 / 근거 / 불확실성 및 반례 검토 필요}

## 학습·실험 확인 위치 (References Only)
- **학습(Training):** `{§3.2, Fig. 3 등}` 또는 `원문 확인 필요`
- **실험(Experiments):** `{§4, Table 2 등}` 또는 `원문 확인 필요`

## Atlas 분류와 연결 후보
- **Functional Areas:** `{perception, planning_decision, ...}`
- **Topics:** `{perception.terrain.traversability_estimation, ...}`
- **Paradigms / Environments / Modalities:** `{paradigms} / {environments} / {modalities}`
- **논문 간 연결:** `{대상 노드, 관계 종류, source_verified 또는 ai_inferred, 근거 위치}`
- **Unregistered Topic Candidates:** `{topic_candidates}` — 사전 검토 전 Atlas의 확정 분류로 반영 금지

## 출처 및 검토 정보
- **서지:** `{DOI/arXiv/원문 URL, 수집일}`
- **분석 모델·스킬 버전:** `{model_id, skill_version}`
- **검토:** `{작성자 승인 또는 검토 대기 상태}`
- **주의:** 원문 전체 확인 여부 / 불명확한 사실 / 권리 상태

<!--
분류 프로필·축·분류 값·후보 용어는 영어 또는 원문 기술명으로 작성한다. 요약 설명의 기본 작성 언어: 한국어. 전문 기술명/모델명/벤치마크명은 원문 영어를 병기한다.
핵심 결론은 blockquote의 **핵심 해석:** 형식을 사용하고, 직접 비교 가능한 주요 수치는 Markdown 표로 작성한다. 표에는 실험 조건과 metric 방향(↑/↓)을 적고 과도한 수치 전사는 피한다.
개인 notes.md 는 절대로 공용 게시·HTML 번들·PPT 입력에 자동 포함하지 않는다.
팀 메모 team_notes.md 는 별도 파일로 관리하며 공유 승인 후 게시한다.
재분석은 기존 요약 diff 를 보여주고 승인 후 반영한다.
-->
