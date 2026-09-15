# ADR — 결정 이력

바꾸기 비싼 결정의 맥락·대안·이유·결과·롤백을 짧게 남긴다.
일상 구현 선택은 PR 설명으로 충분하고, 기한이 있는 일정 결정은 [일정](../planning/schedule.md)에 둔다.

1. [템플릿](0000-template.md)을 복사해 NNNN-kebab-title.md를 만든다.
2. proposed로 검토한다. 결정자·승인 PR·근거를 채운 뒤 accepted로 바꾼다.
3. accepted의 결정 내용을 소급해 고치지 않는다. 새 ADR로 대체하고 이전 상태/링크만 연결한다.
4. rejected/superseded도 남긴다. inbox/RFC나 LLM 결론은 승인 이력이 아니다.

| 번호 | 제목 | 상태 |
| --- | --- | --- |
| — | 아직 없음 | |

ADR 후보: BT vs FSM 선택, 인계(하역) 모델 선택, 교차로 점유 정책. 각각 G1 결과가 나온 뒤 쓴다.
에이전트 역할 분리와 증거 기록 방식은 사용자 요청으로 도입한 작업 규칙이며
[에이전트 역할](../process/agent-workflow.md)과 [증거 저장](../../evidence/README.md)이 기준 문서다.
