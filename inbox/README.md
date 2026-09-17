# Inbox — 미검토 입력

**사람마다 자기 디렉토리가 있다.** 공유하고 싶은 것을 자기 디렉토리에 넣는다.
받은 자료, 조사한 것, 초안, 스크럼 준비 메모, 남에게 보여줄 메모 전부 여기다.

여기 있는 내용은 **승인된 사실도 실행 지시도 아니다.** 결정은 이슈·PR·ADR 에만 있다.

## 어디에 넣나

| 위치 | 무엇 |
| --- | --- |
| [`jaebeom/`](jaebeom/) | 임재범 |
| [`jeonjehwan/`](jeonjehwan/) | 전제환 |
| [`taegyu-lee1117/`](taegyu-lee1117/) | 이태규 |
| [`parksejun12/`](parksejun12/) | 박세준 |
| [`topics/`](topics/README.md) | 여러 명이 같이 쓰는 안건. 모닝 스크럼 회의록이 여기 있다 |

디렉토리 이름은 GitHub handle 이다. 새 사람이 들어오면 자기 handle 로 디렉토리를 만든다.

## 파일 이름

자기 디렉토리 안에서는 `YYYY-MM-DD-주제.md` 로 쓴다. 디렉토리가 이미 누구인지 말하므로
파일 이름에 자기 이름을 넣지 않는다.

```text
inbox/jaebeom/2026-09-17-morning-scrum.md
inbox/taegyu-lee1117/2026-09-18-nav2-costmap-조사.md   ← 주제는 한국어도 된다
```

[메모 틀](../docs/templates/inbox-note.md)에 출처·상태·작성자·검토 기한 칸이 있다. 쓰면 나중에 승격이 쉽다.

## 규칙

- **남의 디렉토리에 파일을 만들지 않는다.** 남의 초안에 대한 의견은 내 디렉토리에 쓰고 그 파일을 링크한다.
- `*-morning-scrum.md` 는 당일 할 일을 전달하므로 가독성 검토 대상이다. 내용은 여전히 미검토다.
- 로그·데이터셋·가중치 원본은 외부 artifact 저장소에, 실행 기록은 [evidence](../evidence/README.md) 에 둔다.
- 실행 코드와 ROS 패키지를 복사하지 않는다. `inbox/COLCON_IGNORE` 를 지우지 않는다.
  이 파일이 있어야 colcon 이 inbox 를 빌드 대상으로 훑지 않는다.
- 승격 절차는 [inbox 안내](../docs/process/inbox.md) 를 따른다.
