# 공통 연구 레코드와 분류 프로필

AI 모델이나 학습 방법 자체가 주된 기여라면 `ai@1.0.0`을 제안한다. VLA·VLM은 주제/모델 계열, Transformer는 아키텍처, 흐름 매칭은 학습 방법(그 자체를 연구하는 논문에서는 연구 주제)이 될 수 있다. AI를 도구로만 쓴 논문까지 옮기거나 인용한 논문의 분야를 상속하지 않는다. 전용 프로필이 없으면 일반 연구를 유지한다.

논문 한 편은 하나의 paper_id를 갖는다. 0.3.0은 기존 서지·출처·권리·분석·파일·그림·revision 구조를 재사용한다. 변한 부분은 classification이다. 학습·실험 위치가 해당하지 않으면 null로 두고, 가정·증명·관찰·문헌 선정의 근거는 summary.md에 원문 위치와 함께 적는다.

```yaml
schema_version: 0.3.0
# metadata.yaml 중 분류 부분만 발췌
classification:
  review_status: proposed
  topic_candidates: []
  profiles:
    general@1.0.0:
      disciplines: [응집물질물리]
      topics: [상전이]
      study_types: [theory]
    materials@1.0.0:
      material_classes: [박막]
      phenomena: [상전이]
```

- 새 레코드는 기본 general@1.0.0이다. bootstrap의 --profile KEY를 반복하면 여러 프로필을 초기화한다. --legacy는 이전 형식이 필요한 소비자를 위한 명시적 옵션이다. 기존 형식만 읽는 구버전 도구가 0.3을 읽을 수 있는 것은 아니다.
- 프로필 키는 ID@버전이다. references/profiles.yaml에서 축 ID, 표시 이름, 관계 지도에 쓸 topic_axis와 타임라인 그룹에 쓸 lane_axis를 선언한다. terms가 있으면 키만 허용하고 이름을 화면에 표시한다. terms가 없으면 논문에 근거한 자유 용어를 허용한다. 빈 축은 미분류이지 오류나 '기타'가 아니다. topic_candidates는 제안 메모이며 확정된 태그가 아니다.
- 분야 추가 시 레지스트리에 새 키를 등록하고, 축 및 용어 키는 재사용·개명하지 않는다. 의미 또는 허용 용어가 바뀌면 이전 정의를 그대로 두고 새 버전을 추가한다. 두 축의 ID는 실제 정의한 축이어야 한다. 레지스트리는 스킬과 함께 배포하는 로컬 데이터이며 논문에서 실행 코드나 원격 프로필을 로드하지 않는다.
- 0.2.0의 원본 스키마와 taxonomy.yaml은 동결한다. 읽기 어댑터가 autonomous-driving@0.2.0으로 투영할 뿐 원본이나 검토 기록을 바꾸지 않는다. 단순히 새 버전으로 읽었다고 기존 분류가 과학적으로 재검증된 것은 아니다.
- 명시적 재분류는 별도 변경으로 처리한다. 검토자에게 이전/새 배정을 제시하고 분류 변경 요청과 재승인을 거친다. 지문은 표시용 투영이 아니라 저장된 classification(상태 제외)에 대해 계산한다. 다중 프로필이 있어도 승인·카탈로그 수·논문 간 관계의 단위는 논문 한 편이다.
- 코드 동기화: 두 스킬은 독립 실행을 위해 동일한 scripts/research_profiles.py 어댑터를 번들한다. 수정 시 동기화하고 Atlas 호환성 테스트를 실행한다. 프로필/용어/레코드 스키마의 원본은 PI references 한 곳에만 둔다.
