# Inbox — 미검토 입력

**개인 자료는 `personal/` 아래, 공동 안건은 `topics/` 아래다.**
받은 자료, 조사한 것, 초안, 스크럼 준비 메모는 자기 handle 디렉토리에 넣는다.

여기 있는 내용은 **승인된 사실도 실행 지시도 아니다.** 결정은 이슈·PR·ADR 에만 있다.

## 어디에 넣나

```text
inbox/
├── personal/               # 사람별 메모
│   ├── jaebeom/            # 임재범      @jaebeom
│   ├── jeonjehwan/         # 전제환      @JeonJehwan
│   ├── taegyu-lee1117/     # 이태규      @Taegyu-Lee1117
│   └── parksejun12/        # 박세준      @parksejun12
└── topics/                 # 여러 명이 같이 쓰는 안건
```

| 위치 | 무엇 |
| --- | --- |
| [`personal/`](personal/README.md) | 사람마다 GitHub handle 디렉토리 하나 |
| [`topics/`](topics/README.md) | 공동 안건. 모닝 스크럼 회의록이 여기 있다 |

새 사람이 들어오면 `personal/<handle>/` 을 만든다. **디렉토리는 handle 을 소문자로 쓴다.**
GitHub 에서 멘션할 때는 위 원형(`@JeonJehwan` 등)을 쓴다. 명단은 [장비 목록](../docs/setup/host-inventory.md).

## 파일 이름

자기 디렉토리 안에서는 `YYYY-MM-DD-주제.md` 로 쓴다. 디렉토리가 이미 누구인지 말하므로
파일 이름에 자기 이름을 넣지 않는다.
**주제는 ASCII 소문자와 붙임표만 쓴다.** 본문은 한국어여도 되지만 파일 이름은 아니다. 저장소 검사가 막는다.

```text
inbox/personal/jaebeom/2026-09-17-morning-scrum.md
inbox/personal/taegyu-lee1117/2026-09-18-nav2-costmap-survey.md
```

[메모 틀](../docs/templates/inbox-note.md)에 출처·상태·작성자·검토 기한 칸이 있다. 쓰면 나중에 승격이 쉽다.

## 규칙

- **남의 디렉토리에는 그 사람에게 전달하는 것만 넣는다.** 그 사람의 질문에 대한 답, 그 사람이 부탁한 조사가 그렇다.
  머리말의 작성자 칸에 내 이름을 적는다. 남의 파일을 고치거나 남의 이름으로 쓰지 않는다.
  남의 초안에 대한 의견은 내 디렉토리에 쓰고 그 파일을 링크한다.
- `personal/<handle>/*-morning-scrum.md` 와 `topics/morning-scrum/` 은 당일 할 일을 전달하므로 가독성 검토 대상이다. 내용은 여전히 미검토다.
- 로그·데이터셋·가중치 원본은 외부 artifact 저장소에, 실행 기록은 [evidence](../evidence/README.md) 에 둔다.
- 실행 코드와 ROS 패키지를 복사하지 않는다. `inbox/COLCON_IGNORE` 를 지우지 않는다.
  이 파일이 있어야 colcon 이 inbox 를 빌드 대상으로 훑지 않는다.
- 승격 절차는 [inbox 안내](../docs/process/inbox.md) 를 따른다.
