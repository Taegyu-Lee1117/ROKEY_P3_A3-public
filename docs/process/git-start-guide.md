# Git 시작 가이드

Git을 처음 쓰는 팀원이 저장소를 망가뜨리지 않고 자신의 작업을 브랜치와 Pull Request로
제출하는 데 필요한 최소 지식을 정리한다.

이 문서는 **명령을 어떻게 치는가**를 다룬다. 무엇을 제출해야 하는지는
[기여 방법](../../CONTRIBUTING.md), 이름 규칙은 [이름과 위치](naming.md),
GitHub 설정 강제는 [GitHub 적용 상태](github-governance.md)를 따른다.
셋이 충돌하면 그쪽이 우선한다.

## 먼저 큰 그림 — Git이 처음이면 여기부터

### 한 문장으로

> 내 PC에서 `main`의 **작업용 갈래(브랜치)** 를 만들어 거기서만 고치고,
> 다 되면 GitHub에 올려 **"`main`에 합쳐 주세요"** 라고 요청(Pull Request)한다.

`main`을 직접 고치지 않는 이유는 하나다. 여러 사람이 동시에 `main`을 고치면
**나중에 올린 사람이 앞사람 작업을 덮어쓰거나, 아예 올리지 못한다.**
갈래를 따로 만들면 서로 방해하지 않고 동시에 작업할 수 있다.

### 한 사람의 전체 흐름

```mermaid
flowchart LR
    A["<b>main</b><br/>팀 공용 기준"]
    B["내 브랜치<br/>내 PC"]
    C["커밋<br/>내 PC"]
    D["내 브랜치<br/>GitHub"]
    E["Pull Request<br/>검토"]

    A -->|"① 갈래 만들기<br/>git switch -c"| B
    B -->|"② 고치고 저장<br/>git add → git commit"| C
    C -->|"③ 인터넷에 올리기<br/>git push"| D
    D -->|"④ 합쳐달라고 요청<br/>GitHub에서 PR 생성"| E
    E -->|"⑤ 팀원 1명 승인 → 병합"| A
```

①②③은 **내 컴퓨터에서 하는 일**, ④⑤는 **GitHub에서 하는 일**이다.
`git push`까지 해도 아직 `main`에는 아무것도 안 들어갔다.
**PR이 병합돼야** 비로소 `main`이 바뀐다.

### 마스터 1과 마스터 2가 동시에 작업할 때

두 PC가 각자 갈래를 만들어 각자 PR을 올린다. 여기까지는 서로 몰라도 된다.

```mermaid
flowchart TB
    MAIN0["<b>main</b>"]
    B1["마스터 1 의 갈래<br/>feat/scene-import"]
    B2["마스터 2 의 갈래<br/>feat/vision-node"]
    PR1["PR — 검토 후 병합"]
    MAIN1["<b>main</b> 갱신됨<br/>마스터 1 작업 포함"]
    SYNC["마스터 2 가 최신 main 을 받아<br/>자기 갈래에 합친다<br/>git fetch origin<br/>git merge origin/main"]
    PR2["PR — 검토 후 병합"]
    MAIN2["<b>main</b><br/>두 작업 모두 포함"]

    MAIN0 -->|"각자 여기서 갈라진다"| B1
    MAIN0 -->|"각자 여기서 갈라진다"| B2
    B1 --> PR1 --> MAIN1
    MAIN1 -.->|"마스터 2 는 이 변화를 모른다"| SYNC
    B2 --> SYNC --> PR2 --> MAIN2
```

**핵심은 마지막 한 단계다.** 마스터 1의 PR이 먼저 병합되면 `main`이 바뀐다.
마스터 2의 갈래는 **갈라져 나온 시점의 옛날 `main`** 을 기준으로 하고 있어서
그 변화를 모른다. 그래서 마스터 2는 PR을 올리기 전에 최신 `main`을 자기 갈래에 한 번 합친다.

```bash
git fetch origin
git merge origin/main
```

두 PC가 서로 다른 파일을 고쳤으면 이 명령은 조용히 끝난다.
**같은 파일의 같은 줄**을 고쳤을 때만 충돌이 나고, 그때는
[충돌이 발생했을 때](#충돌이-발생했을-때)를 따른다.

### 복사해서 쓰는 전체 순서

```bash
# 0. 항상 최신 main 에서 시작한다
git switch main
git pull --ff-only origin main

# 1. 내 갈래를 만든다 (이름은 '하는 일'로 짓는다)
git switch -c feat/scene-import

# 2. 파일을 고친 뒤, 내가 고친 것만 담아 커밋한다
git status
git add <내가 고친 파일>
git commit -m "feat(scene): 병원 씬 임포트"

# 3. GitHub 에 올린다
git push -u origin feat/scene-import

# 4. 터미널에 출력된 링크를 눌러 Pull Request 를 만든다 (Base 는 main)
```

각 단계의 자세한 확인 사항은 아래 [매 작업의 표준 순서](#매-작업의-표준-순서)에 있다.

### 자주 하는 오해 네 가지

| 오해 | 실제 |
|---|---|
| 브랜치를 만들면 폴더가 하나 더 생긴다 | 폴더는 그대로다. `git switch`를 하면 **같은 폴더 안의 파일 내용이 그 갈래의 상태로 바뀐다** |
| `git push` 하면 `main`에 들어간다 | GitHub의 **내 갈래**에만 올라간다. `main`은 PR이 병합될 때 바뀐다 |
| 마스터 1에서 만든 갈래를 마스터 2가 바로 볼 수 있다 | 못 본다. `git push`로 GitHub에 올라간 뒤 상대가 `git fetch`를 해야 보인다 |
| 브랜치 이름은 내 PC 이름으로 짓는다 | **하는 일**로 짓는다. `master01` 같은 이름은 다음 주에 내용을 알 수 없고, 그 PC에서 두 가지 일을 하면 곧바로 꼬인다 ([이름과 위치](naming.md)) |

### 마스터 PC에서 작업할 때만 추가로

- **커밋 작성자를 먼저 확인한다.** 마스터 PC는 공용 계정이라 내 커밋이 다른 사람 이름으로
  남을 수 있다. 아래 [작성자 확인](#작성자-확인)을 먼저 한다.
- **사람이 마스터 PC에서 브랜치를 만들어 PR을 올리는 것은 정상이다.**
  [에이전트 역할](agent-workflow.md)이 제한하는 것은 마스터에 붙은 Claude Code가
  현장에서 즉석으로 코드를 고치는 것이지, 사람의 작업이 아니다.
- **긴 작업은 마스터에서 하지 않는 편이 낫다.** 마스터 1은 Isaac Sim이 GPU를 다 쓰므로
  빌드나 편집을 얹으면 시뮬레이션이 느려진다. 코드 작성은 개인 노트북에서 하고,
  마스터에서는 실행·측정에 필요한 변경만 다룬다.

## 이것만은 반드시 지킵니다

1. 작업을 시작할 때와 커밋하기 전에 항상 `git status`를 확인한다.
2. `main`에서 직접 작업하거나 푸시하지 않는다.
3. 최신 `main`에서 목적이 하나인 브랜치를 새로 만든다.
4. `git add .`보다 내가 수정한 파일을 지정해서 추가한다.
5. 다른 팀원의 변경을 삭제하거나 덮어쓰지 않는다.
6. 커밋하기 전에 `git diff`와 `git diff --staged`를 확인한다.
7. 원격에 올린 뒤에는 Pull Request와 작성자 외 1명의 검토를 거쳐 `main`에 병합한다.
8. 모르는 오류가 나오면 명령을 반복하거나 강제 옵션을 쓰지 말고 화면을 캡처해 도움을 요청한다.

다음 명령은 팀 합의와 충분한 이해 없이 쓰지 않는다.

```text
git push --force
git reset --hard
git clean -fd
git checkout -- <파일>      # 요즘 형태는 git restore <파일>
```

이 명령들은 다른 사람의 커밋이나 아직 복구 지점이 없는 로컬 작업을 없앨 수 있다.

> `--force`가 꼭 필요한 드문 경우에는 `--force-with-lease`를 쓴다.
> 내가 마지막으로 본 원격 상태와 지금이 다르면 푸시를 거부해 주므로,
> 그 사이 다른 사람이 올린 커밋을 말없이 지우는 사고를 막는다.

## Git과 GitHub의 차이

- **Git**: 내 컴퓨터에서 파일 변경 이력을 저장하고 브랜치를 관리하는 프로그램.
- **GitHub**: Git 저장소를 인터넷에서 공유하고 이슈·Pull Request·리뷰를 관리하는 서비스.

인터넷이 없어도 로컬에서 수정·커밋할 수 있다. 다만 `fetch`, `pull`, `push`는
원격 GitHub 저장소와 통신하므로 인터넷과 저장소 권한이 필요하다.

## 꼭 알아야 하는 구조

```text
Working tree  →  Staging area  →  Local repository  →  Remote repository
   파일 수정        git add           git commit            git push
```

- **Working tree(작업 트리)**: 지금 폴더에 보이는 실제 파일.
- **Staging area(스테이징 영역)**: 다음 커밋에 포함하기로 고른 변경.
- **Local repository(로컬 저장소)**: 내 컴퓨터의 커밋과 브랜치 기록.
- **Remote repository(원격 저장소)**: GitHub에 있는 팀 공유 저장소.

`git add`는 GitHub에 업로드하는 명령이 아니다. 다음 커밋에 넣을 변경을 고르는 명령이다.
`git commit`도 내 컴퓨터에 기록할 뿐이고, `git push`를 해야 GitHub에 올라간다.

## 최초 한 번 설정

### 저장소 복제

```bash
git clone https://github.com/jaebeom/ROKEY_P3_A3.git
cd ROKEY_P3_A3
```

이미 받은 폴더가 있으면 다시 `clone`하지 않는다. `pull`이나 `fetch`로 최신 변경을 가져온다.

### 작성자 확인

마스터 PC를 여러 사람이 공용 계정으로 쓰면 내 커밋이 다른 사람 이름으로 남는다.
[기여 방법](../../CONTRIBUTING.md)이 말하는 「기여의 1차 기록은 Git author」가
여기서 깨진다.

```bash
git config user.name
git config user.email
```

값이 없거나 다른 사람 것이면 **이 저장소에서만** 설정한다(`--global`을 쓰지 않는다).

```bash
git config user.name "본인 이름"
git config user.email "GitHub에 등록된 이메일 또는 noreply 이메일"
```

공동 작업은 커밋 메시지 끝에 `Co-authored-by:`를 쓴다. 실제로 함께 작업한 사람만 적는다.

## 매 작업의 표준 순서

### 1. 현재 상태 확인

```bash
git status
git branch --show-current
```

수정 중인 파일이 남아 있으면 먼저 내 작업이 맞는지 확인한다.
누구 작업인지 모르는 변경은 삭제하지도, 커밋하지도 않는다.

### 2. 최신 `main` 받기

작업 트리가 깨끗할 때 실행한다.

```bash
git switch main
git pull --ff-only origin main
```

`--ff-only`는 로컬 `main`에 예상 못 한 커밋이 있으면 복잡한 병합을 자동으로 만들지 않고
그냥 멈춰 준다.

### 3. 작업 브랜치 만들기

브랜치 이름은 [이름과 위치](naming.md)를 따른다.
`feat` / `fix` / `docs` / `test` / `refactor` / `chore` / `ci` 뒤에 **주제**를 쓴다.
도구 이름 `codex` / `claude` 도 허용한다.

```bash
git switch -c fix/interlock-timeout
git switch -c docs/git-start-guide
git switch -c feat/intersection-lease
```

**브랜치 이름에 사람 이름을 넣지 않는다.** `naming.md`가 말하듯 이름은
사람별 코드 복사본이 아니라 책임과 계약을 나타낸다. 담당은 issue와 PR로 드러낸다.

브랜치 하나는 목적 하나다. 관계없는 변경을 한 브랜치에 섞지 않는다.

### 4. 파일 수정 후 변경 확인

```bash
git status
git diff
```

이 저장소에서 특히 확인할 것:

- 새 문서·디렉토리 이름이 **ASCII kebab-case** 인가 (`naming.md`)
- inbox 메모가 `YYYY-MM-DD-owner-topic.md` 형식인가
- 측정 결과·run 파일이 규칙에 맞는 이름인가
- 비밀번호·토큰·호스트 주소·개인정보가 섞이지 않았는가
- 큰 원본을 저장소에 직접 넣고 있지 않은가 → [evidence](../../evidence/README.md)의 외부 저장소로 보낸다

### 5. 필요한 파일만 스테이징

```bash
git add docs/process/git-start-guide.md
git add tests/test_evidence.py
```

폴더 전체가 전부 내 작업일 때만 폴더를 지정한다. 스테이징 결과를 다시 확인한다.

```bash
git diff --staged
git status
```

잘못 넣은 파일은 내용은 그대로 두고 스테이징에서만 뺀다.

```bash
git restore --staged <파일경로>
```

### 6. 검사 실행

[기여 방법](../../CONTRIBUTING.md)의 저장소 검사를 돌린다.

```bash
python3 tools/check_repository.py
python3 tools/evidence.py validate --base origin/main
python3 -m unittest discover -s tests -v
```

ROS 변경은 `colcon build` / `colcon test`, Isaac 변경은 [sim 안내](../../sim/README.md)를 따른다.

**충돌 표시가 남아 있는지 확인한다.**

```bash
grep -rn "^<<<<<<<\|^>>>>>>>" --include=*.py --include=*.md . | head
```

검사가 실패하면 원인을 고치고 다시 스테이징한다. 실패한 검사를 숨기거나 테스트를
지워서 통과시키지 않는다. **CI와 실제 장비 검증은 구분해 보고한다.**

### 7. 커밋

```bash
git commit -m "docs(process): Git 시작 가이드 추가"
```

권장 형식은 `종류(영역): 작업 결과`다.

- `feat(interfaces): 교차로 lease 메시지 추가`
- `fix(nav): interlock timeout 시 정지하도록 수정`
- `docs(process): Git 시작 가이드 추가`
- `test(evidence): run 스키마 실패 경로 보강`

「수정」, 「작업함」, 「최종」, 「진짜 최종」처럼 결과를 알 수 없는 메시지는 쓰지 않는다.
`latest`, `final2`, `new_new` 를 버전 식별자로 쓰지 않는다(`naming.md`).

### 8. 내 브랜치를 GitHub에 푸시

```bash
git branch --show-current
git push -u origin fix/interlock-timeout
```

이후 같은 브랜치에서는 `git push`만 하면 된다.
`main`이 표시되면 푸시하지 말고 작업 브랜치를 만들었는지 다시 확인한다.

### 9. Pull Request 생성

- Base: `main`
- Compare: 자신의 작업 브랜치
- 요구사항·변경·검사 결과·run·한계를 연결한다([기여 방법](../../CONTRIBUTING.md) 5번)
- 통과한 검사뿐 아니라 **못 돌려본 검증**도 적는다
- 단순 구현 선택은 PR에, 비용이 큰 결정은 [ADR](../adr/README.md)에 남긴다
- [inbox](inbox.md)의 미검토 주장을 승인 사실로 인용하지 않는다

작성자 외 팀원 1명이 검토한 뒤 병합한다. 수정 요청을 받으면 같은 브랜치에서
수정·커밋·푸시하면 기존 PR이 자동으로 갱신된다.

### 10. 병합 후 정리

PR이 GitHub에서 병합된 것을 확인한 뒤 실행한다.

```bash
git switch main
git pull --ff-only origin main
git branch -d docs/git-start-guide
```

이 저장소는 **merge commit** 방식으로 병합한다(squash가 아니다). 정상 병합됐다면
`-d`가 그대로 성공한다. **`-d`가 실패하면 진짜로 병합이 안 된 것이므로,
`-D`로 지우지 말고 먼저 PR 상태를 확인한다.**

> 저장소 설정이 squash merge로 바뀌면 이 절이 뒤집힌다. 그때는 병합된 브랜치에서도
> `-d`가 항상 실패하므로, PR이 `Merged`임을 확인한 뒤에만 `-D`를 쓴다.

## 작업 중 `main`이 바뀐 경우

다른 팀원의 PR이 먼저 병합됐다면 내 브랜치에 최신 `main`을 합친다.

```bash
git status
git fetch origin
git merge origin/main
```

작업 트리가 깨끗할 때 실행한다. 충돌이 없으면 검사 후 푸시한다.

**푸시 직전에 한 번 더 한다.** 작업이 하루 걸렸다면 시작할 때 받은 `main`은 이미 낡았다.
`evidence.py validate --base origin/main` 도 이때 다시 돌린다.

이미 공유한 커밋의 이력을 다시 쓰는 `rebase`보다 `merge`를 먼저 쓴다.
팀원이 함께 쓰는 브랜치에서 임의로 rebase 하거나 force push 하지 않는다.

## 병렬 작업에서 충돌 줄이기

### 어디서 충돌이 나는가

담당별로 디렉토리가 갈려 있어 대부분의 작업은 물리적으로 겹치지 않는다.
실제로 부딪히는 곳은 좁다.

| 경로 | 충돌 위험 | 이유 |
|---|---|---|
| `docs/process/`, `CONTRIBUTING.md`, `AGENTS.md` | **높음** | 규약이 바뀌면 여러 PR이 동시에 건드린다 |
| `docs/architecture/`, `schemas/` | **높음** | 계약을 바꾸면 메시지·검사·예제가 함께 움직인다 |
| `docs/planning/`, `docs/adr/`, `docs/rfc/` | 중간 | 번호가 겹칠 수 있다. 충돌은 PR에서 조정한다 |
| `config/`, `tools/` | 중간 | 검사기 변경은 모든 PR에 영향을 준다 |
| `src/<패키지>/`, `inbox/<본인 handle>/` | 낮음 | 담당자 단독 영역이다 |

**높음** 경로는 먼저 팀에 알리고 한 사람이 한 PR로 짧게 끝낸다.
이 파일들을 건드리는 PR을 이틀 이상 열어두지 않는다.
검사기·schema·정책·agent 규칙 자체의 변경도 사람의 리뷰 대상이다.

### git이 잡아주지 못하는 충돌

같은 줄을 고쳐야 git이 충돌로 알려준다. **다른 파일의 상태를 서술한 문서**는
그 파일이 바뀌어도 충돌이 나지 않고 조용히 틀린 내용이 된다.

이 저장소는 문서가 서로를 인용하는 구조라 특히 그렇다. 계획 문서가 설정값을,
리뷰 메모가 다른 문서의 현재 내용을, 검사 결과가 도구 버전을 인용한다.
`mergeable_state`가 끝까지 `clean`이어도 병합 시점에는 틀린 문장이 될 수 있다.

→ PR이 하루 넘게 열려 있었다면 병합 전에 **내가 쓴 내용이 지금도 사실인지**
사람이 다시 확인한다. 특히 다른 문서나 코드의 현재 상태를 인용한 부분을 본다.

## 충돌이 발생했을 때

충돌은 Git이 두 변경 중 무엇을 고를지 자동으로 판단하지 못했다는 뜻이지,
저장소가 망가졌다는 뜻이 아니다.

### 1. 충돌 파일 확인

```bash
git status
```

파일 안에는 다음 표시가 생긴다.

```text
<<<<<<< HEAD
내 브랜치의 내용
=======
가져오려는 브랜치의 내용
>>>>>>> origin/main
```

### 2. 올바른 최종 내용으로 직접 편집

표시 줄을 포함해 필요 없는 내용을 지운다. 한쪽을 무조건 고르지 말고
두 작업의 의도를 확인한다. 다른 팀원 담당 코드면 당사자와 함께 정한다.

### 3. 해결한 파일 추가와 병합 완료

```bash
git add <해결한 파일>
grep -rn "^<<<<<<<\|^>>>>>>>" . | head    # 0건이어야 한다
python3 tools/check_repository.py
git status
git commit -m "merge main into feature branch"
```

**표시를 지웠는지 도구로 확인한다.** 편집기에서 지웠다고 생각하고 닫으면 남는다.
파이썬 파일에 표시가 남으면 `SyntaxError: invalid decimal literal` 로 죽는다.
`>>>>>>> 9a8bc1e…` 의 커밋 해시를 파이썬이 숫자로 읽으려다 나는 오류다.

아직 방법을 모르겠으면 병합 시작 전으로 되돌릴 수 있다.

```bash
git merge --abort
```

`git merge --abort` 후 `git status`를 확인하고 도움을 요청한다.

## 자주 생기는 상황

### 내가 어느 브랜치인지 모르겠다

```bash
git branch --show-current
git status
```

### 수정한 파일이 커밋에 포함되지 않았다

`git add`하지 않은 파일은 커밋되지 않는다.

```bash
git status
git add <파일>
git commit -m "종류(영역): 작업 결과"
```

### 커밋에 잘못된 파일을 넣기 직전이다

아직 커밋하지 않았다면 스테이징에서만 뺀다.

```bash
git restore --staged <파일>
```

### `.gitignore`에 넣었는데도 계속 올라간다

`.gitignore`는 **이미 추적 중인 파일에는 아무 영향이 없다.**
한 번 커밋된 파일은 그 뒤로도 계속 따라온다. 추적만 해제한다.

```bash
git rm -r --cached <경로>
git commit -m "chore(repo): <경로> 추적 해제"
```

파일 자체는 디스크에 남는다.

### 다른 브랜치로 이동할 수 없다

현재 수정사항과 이동할 브랜치의 파일이 충돌할 수 있어 Git이 막는 상황이다.
가장 안전한 방법은 지금 작업을 마무리해 커밋하는 것이다.
정말 잠깐 보관해야 하면:

```bash
git stash push -m "작업 내용 설명"
git switch <다른 브랜치>
```

돌아온 뒤 복원한다.

```bash
git switch <원래 브랜치>
git stash pop
```

`stash`는 잊기 쉬우니 `git stash list`로 남은 작업을 확인한다.

### 커밋 메시지를 잘못 적었다

아직 푸시하지 않은 가장 최근 커밋만 고칠 수 있다.

```bash
git commit --amend -m "올바른 메시지"
```

이미 푸시했다면 임의로 이력을 바꾸지 말고 그대로 두거나 먼저 팀원에게 묻는다.

### 병합이 끝난 브랜치에 이어서 작업했다

PR이 병합된 뒤 그 브랜치에 새 작업을 얹으면 이미 `main`에 들어간 변경이
다시 올라와 헷갈린다. **후속 작업은 최신 `main`에서 새 브랜치를 딴다.**

### Pull Request에 다른 사람의 변경이 섞였다

Base가 `main`, Compare가 내 작업 브랜치인지 먼저 확인한다.
브랜치를 잘못 만들었거나 예상 못 한 커밋이 있으면 force push로 숨기지 말고
커밋 목록과 `git log --oneline --graph --decorate -10` 결과를 공유해 도움을 요청한다.

## 필수 용어

| 용어 | 뜻 |
|---|---|
| Repository(저장소) | 파일과 Git 변경 이력을 보관하는 프로젝트 공간 |
| Clone | 원격 저장소를 내 컴퓨터에 처음 복제하는 것 |
| Working tree | 지금 컴퓨터에서 직접 수정 중인 파일 상태 |
| Staging area | 다음 커밋에 포함하도록 고른 변경 목록 |
| Commit | 변경 내용과 작성자를 하나의 이력 단위로 저장한 것 |
| Commit hash | `22aa26d` 같은 커밋 고유 식별자. 코드의 공식 식별자다 |
| Branch | 다른 작업과 분리된 커밋 작업선 |
| `main` | 팀이 검토를 마친 기준 코드가 모이는 기본 브랜치 |
| HEAD | 지금 체크아웃해 보고 있는 커밋 또는 브랜치 위치 |
| Remote | GitHub처럼 로컬 밖에 있는 연결된 저장소 |
| `origin` | clone할 때 기본으로 붙는 원격 저장소 별칭 |
| Fetch | 원격 변경을 내려받되 현재 파일에는 합치지 않는 것 |
| Pull | 원격 변경을 내려받고 현재 브랜치에 합치는 것 |
| Push | 로컬 커밋을 원격 저장소로 올리는 것 |
| Merge | 두 브랜치의 변경 이력을 하나로 합치는 것 |
| Merge conflict | 같은 부분의 변경을 Git이 자동으로 합치지 못한 상태 |
| Pull Request(PR) | 브랜치 변경을 검토하고 `main`에 합쳐 달라는 GitHub 요청 |
| Review | PR의 코드·문서·검사 결과를 다른 팀원이 확인하는 과정 |
| Issue | 할 일, 버그, 요구사항과 논의를 추적하는 GitHub 항목 |
| Co-authored-by | 커밋 메시지에 공동 작성자를 기록하는 줄 |
| Stash | 아직 커밋하지 않은 변경을 임시로 치워 두는 기능 |
| Revert | 기존 커밋을 지우지 않고 반대 변경을 새 커밋으로 만드는 것 |
| Rebase | 커밋의 기반을 옮겨 이력을 다시 쓰는 기능. 공유 브랜치에서는 팀 합의 없이 쓰지 않는다 |

## 명령어 빠른 참고표

| 목적 | 명령 |
|---|---|
| 현재 상태 | `git status` |
| 현재 브랜치 | `git branch --show-current` |
| 변경 내용 | `git diff` |
| 커밋 예정 변경 | `git diff --staged` |
| 최근 이력 | `git log --oneline --graph --decorate -10` |
| 브랜치 목록 | `git branch -a` |
| 브랜치 이동 | `git switch <브랜치>` |
| 새 브랜치 생성·이동 | `git switch -c <브랜치>` |
| 파일 스테이징 | `git add <파일>` |
| 스테이징 취소 | `git restore --staged <파일>` |
| 커밋 | `git commit -m "메시지"` |
| 원격 정보 받기 | `git fetch origin` |
| 최신 main 받기 | `git pull --ff-only origin main` |
| 첫 브랜치 푸시 | `git push -u origin <브랜치>` |
| 이후 푸시 | `git push` |
| 원격 목록 확인 | `git remote -v` |
| 추적만 해제 | `git rm -r --cached <경로>` |
| 충돌 표시 검사 | `grep -rn "^<<<<<<<" .` |

## 도움을 요청할 때 함께 보낼 정보

오류 문구를 생략하지 말고 다음 결과와 함께 공유한다.

```bash
git status
git branch --show-current
git log --oneline --graph --decorate -10
git remote -v
```

비밀번호·토큰·호스트 주소·개인정보는 가린 뒤 공유한다. 오류가 난 직후에
강제 명령을 실행하지 않아야 다른 팀원이 상태를 보고 안전하게 복구할 수 있다.

## 작업 완료 체크리스트

- [ ] `main`이 아닌 내 작업 브랜치인가
- [ ] 브랜치 이름이 [naming.md](naming.md) 규칙을 따르는가 (사람 이름 없이)
- [ ] `git config user.name`이 내 이름인가
- [ ] `git status`에서 의도한 파일만 변경됐는가
- [ ] 새 파일 이름이 ASCII kebab-case 인가
- [ ] 비밀정보·호스트 주소·생성 파일이 포함되지 않았는가
- [ ] 충돌 표시(`<<<<<<<`)가 0건인가
- [ ] `git diff`와 `git diff --staged`를 확인했는가
- [ ] 저장소 검사와 해당 L1/L2를 통과했는가
- [ ] 커밋 메시지가 작업 결과를 설명하는가
- [ ] Base가 `main`인 Pull Request를 만들었는가
- [ ] 요구사항·변경·검사 결과·run·**미실행 검증**을 PR에 적었는가
- [ ] 작성자 외 팀원 1명의 검토 후 병합했는가
