# Inbox 수집·검토·승격

inbox는 미검토 입력이다. 위치를 옮기는 것만으로 승인된 지식이 되지 않는다.
에이전트는 inbox 전체를 기본 컨텍스트에서 뺀다. 필요한 파일만 지정해 읽는다.

**모닝 스크럼만 가독성 검토 대상이다.** `inbox/topics/morning-scrum/` 과
각자의 `inbox/personal/<handle>/*-morning-scrum.md` 는 당일 할 일을 처음 읽는 팀원에게 전달해야 한다.
나머지 inbox는 다듬지 않는다. 모닝 스크럼 문장도 승인 사실이 아니다.

| 단계 | 기록 | 다음 위치 |
| --- | --- | --- |
| 수집 | unreviewed, 작성자, 출처·시각, 질문, 기한 | inbox/personal/<handle> 또는 inbox/topics |
| 선별 | 중복/무관/오래됨 판정, 담당, issue | 원본에 triaged 또는 rejected |
| 조사 | 근거·반증 가능한 가설·부족한 자료 | docs/rfc 또는 docs/analysis |
| 검증 | protocol·run·원본 hash·독립 리뷰 | evidence/reviews |
| 결정 | 대안·선택 이유·범위·결정자·승인 PR | docs/adr |
| 정리 | promoted + 목적지, rejected + 이유 | 원본 보존 또는 Git 이력 |

[메모 틀](../templates/inbox-note.md)의 필드를 채운다.
담당자는 작업일 시작 시 열린 안건을 확인한다. 기한 초과 건은 재지정·보류·종결한다.
변경 비용이 큰 결정에만 ADR을 쓴다. 회의 참석이나 LLM 확신은 검증을 대신하지 않는다.

## 형식·보존
공유하는 것은 Markdown/TXT와 작은 검토용 PDF·비식별 다이어그램이다. 코드는 아래 `reference/` 에만 둔다. 그 밖 자리에는 코드를 두지 않는다.
CSV는 참고 표다. 공식 실험 원장이 아니다.
10 MiB 초과 파일과 로그·rosbag·영상·가중치·데이터셋은 외부 저장소에 둔다.
검사기는 큰 파일과 명백한 raw 확장자를 막는다. 개인정보 탐지기는 아니다.
키·토큰·환자/개인정보·재배포 불가 자료를 커밋하지 않는다.
비밀이 있는 원본은 접근을 제한해 보존한다. 공유용 파생본은 따로 만든다.

## 이관
빈 `inbox/개인/<이름>`은 `inbox/personal/<handle>/` 로, 빈 `inbox/주제`는 `inbox/topics/` 로 정리했다.
사람 디렉토리를 inbox 루트에 두지 않는다. 루트는 `personal/` 과 `topics/` 만 둔다.
현장 로그는 [evidence](../../evidence/README.md)로 간다. 네트워크 정식 안내는
[docs/setup](../setup/README.md)로 간다.

## 참고 코드 — `reference/`

개인은 `inbox/personal/<handle>/reference/` 다. 안건은 `inbox/topics/<안건>/reference/` 다. 여기에는 **코드를 올릴 수 있다**.
예는 수업 예제·다른 팀 코드·외부 샘플·실험 스크립트다. 재범 9/23 결정이다.

- **참고용이다.** 에이전트는 사람이 경로를 짚어 부를 때만 읽는다. 스스로 찾아 읽거나 기본 컨텍스트에 넣지 않는다.
- **실행·import·빌드·복사해 쓰지 않는다.** 쓰려면 PR 로 `src/`·`sim/`·`tools/` 에 옮긴다. 그걸 승격이라 한다. 옮긴 쪽 검사를 받는다.
- 폴더마다 `README.md` 한 장: 출처(URL·수업·팀), 받은 날, 라이선스·재배포 가능 여부, 무엇을 참고하려는지.
- ruff 는 이 폴더를 건너뛴다(`ruff.toml` `extend-exclude`). 빌드는 `inbox/COLCON_IGNORE` 로 빠진다. 위 크기·raw 파일·비밀 규칙은 그대로다.
