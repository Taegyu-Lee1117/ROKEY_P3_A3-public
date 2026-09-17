# 마스터 배포·진단·롤백

마스터에 개발 브랜치를 그대로 덮어씌우지 않는다.
사람이 승인한 후보 SHA와 마지막 정상 SHA 조합을 따로 보존한다.
`master01` 시뮬레이터와 `master02` runtime 배치는 제안이다. 자원 [pilot](../README.md#용어) 뒤에 확정한다.

## 배포 전
1. 이슈에 실험 슬롯과 담당을 예약한다. 두 마스터를 한 배포 세트로 잠근다.
2. [기록 틀](../templates/deployment.md)에 host별 SHA·config·환경·롤백 조합을 쓴다.
3. 작업 중인 실험이 없고 정지 상태인지 확인한다. 원본 수집과 보존 공간을 확인한다.
4. 승인 PR·검사 결과·frozen protocol을 확인한다. 후보의 의존성·자산은 버전을 고정한다.
5. release별 독립 디렉토리에서 빌드한다. 외부 ROS 실행 셸은 install 하나만 source한다. Isaac 셸은 별도 환경을 쓴다.
   기존 build/install을 재사용해 이전 artifact가 섞이지 않게 한다.

제품 코드가 깨끗한지 확인하는 예:
```bash
git rev-parse HEAD
git status --porcelain
git diff --exit-code
```
커밋 SHA만으로는 부족하다. 실행된 install·설정·씬·모델의 식별도 남긴다.
빌드 산출물이 Git에 안 올라간다고 해서 작업 트리가 더러워진 것은 아니다. 커밋하지 않은 제품 코드 변경은 허용하지 않는다.

## 후보 실행
1. [셋업](../setup/README.md)의 별도 Isaac/ROS 환경을 확인한다.
2. 배포 기록의 host별 명령으로 기동하고 단일 clock/frame, QoS, heartbeat를 확인한다.
3. reset 완료 barrier 뒤 smoke → 계약 실패 경로 → 시나리오 L3 순서로 확인한다.
4. 운영 합격 조건은 frozen protocol을 따른다. 실패하면 로그를 보존하고 출발을 중단한다.
5. 결과 run과 누락을 대조한 뒤 담당자가 슬롯을 반환한다.

`event_logger` 는 `run_host` 를 자기가 도는 수집 마스터 이름(`master01` 또는 `master02`)으로 주고 띄운다.
비우면 hostname 이 run ID 에 들어가서 [evidence run ID 규칙](../../schemas/README.md)(`...-master01-...` 또는 `...-master02-...`)에 안 맞는다.

```bash
ros2 run rokey_p3_orchestrator event_logger --ros-args -p use_sim_time:=true -p run_host:=master02
```

`stub_loop.launch.py` 로 띄우면 같은 값을 launch 인자 `run_host:=master02` 로 준다.

### 중지

`ros2 launch` 는 **SIGINT** 로 내린다. `event_logger` 는 멈출 때 run 을 닫으면서 `orders.jsonl`·`meta.json` 을 쓴다.
이 두 파일이 없는 run 에는 판정이 없으므로 evidence 로 쓰지 않는다.

1. 터미널에서 띄웠으면 그 터미널에서 Ctrl+C.
2. tmux 안에서 띄웠으면 `tmux send-keys -t <세션> C-c`. `tmux kill-session` 으로 닫지 않는다.
3. docker 로 띄웠으면 launch 가 컨테이너의 PID 1 이 되게 `exec ros2 launch …` 로 시작하고, `docker kill -s INT <컨테이너>` 로 내린다. `docker stop` 은 쓰지 않는다.
4. 멈춘 뒤 run 디렉토리에 `orders.jsonl`·`meta.json` 이 있는지 본다. 없으면 그 run 을 evidence 로 쓰지 않고 [진단 packet](../templates/diagnostic.md)에 적는다.

```bash
docker run -d --name p3-stub <마운트·네트워크 옵션> ros:jazzy-ros-base-noble bash -c \
  "source /opt/ros/jazzy/setup.bash && source install/setup.bash && exec ros2 launch rokey_p3_bringup stub_loop.launch.py run_host:=master02"
docker kill -s INT p3-stub
```

왜 SIGINT 인가:
- `ros2 launch` 는 SIGTERM 을 받으면 자식 노드에 신호를 넘기지 않고 끝난다. 원인은 #65 에서 jazzy launch 소스를 읽고 판단했다. 셸에서 launch 에 `kill -TERM` 을 보내면 launch 만 끝나고 노드가 고아로 남는다(아래 확인).
- `docker stop` 은 SIGTERM 을 보내고 10 s 뒤 SIGKILL 이다. 그래서 `event_logger` 가 run 을 닫지 못한다.
- tmux 창을 닫으면(`kill-window`) SIGHUP 이 간다. 정비 세션 실측(`main` `7ac85b7`, docker)에서 `event_logger` 는 20 s 넘게 멈춘 채 남았고 두 파일이 없었다. `/events` 에 메시지가 하나 오자 그제야 run 을 닫았다(#73 본문).
  #65 가 건 SIGHUP 처리기는 `spin` 이 메시지를 기다리는 동안 돌지 않기 때문이다. 고치는 변경은 #73 이고, 그 변경을 실제 신호로 확인한 기록은 아직 없다. 그래서 규칙은 `send-keys C-c` 다.

확인(기록 세션, `dev01` docker, `main` `7ac85b7`, launch 를 PID 1 로 둔 컨테이너 둘):
- `docker kill -s INT`: exit 0, `orders.jsonl`·`meta.json` 이 생김.
- `docker stop`: 10 s 뒤 exit 137, 두 파일 없음.
- 셸에서 launch 에 `kill -TERM`(#74 커밋 `2b81b75` 컨테이너, orchestrator 패키지는 `main` 과 같음): launch exit 143. 5 s 뒤에도 노드 7개가 살아 있었고 파일은 `cabinet.jsonl`·`events.jsonl`·`order_status.jsonl` 셋뿐. 남은 노드에 SIGINT 를 보내자 두 파일이 생김.
- tmux 는 기록 세션 미실행(위 정비 세션 실측이 출처).

마스터 observer는 현장 코드를 수정하지 않는다.
문제 발생 시 [진단 packet](../templates/diagnostic.md)을 클라우드에 보낸다.
긴급 정지와 승인된 롤백은 가능하다. 새 실행 기록을 남긴다.

## 관측 세션으로 돌리는 절차

9/17 에 `master02` 의 관측 세션(마클2)이 스텁 루프를 돌린 방식을 절차로 옮겼다.
기록 세션은 마스터에서 이 절차를 직접 돌리지 않았다. 명령은 `main` 코드와 위 "중지" 절 기준이다.
Isaac M0609 보충 장면을 띄우는 절차는 따로 둔다: [master02 M0609 보충 장면 띄우기](master02-m0609-refill-stage.md).
스텁 없는 조제실 한 바퀴(Isaac 조제실 스테이지 + `isaac_adapter`)는 [master02 스텁 없는 조제실 한 바퀴](master02-pharmacy-stack.md).

### 1. 후보 커밋을 따로 받는다

```bash
git worktree add ../candidate/<sha> <sha>
cd ../candidate/<sha>
source /opt/ros/jazzy/setup.bash
colcon build
```

- 후보마다 디렉토리를 새로 만들어 이전 `build`·`install` 과 섞지 않는다(배포 전 5).
- 실행 셸은 이 디렉토리의 `install/setup.bash` 하나만 source 한다.
- `master02` 의 개발 clone(`/home/rokey/Dev/cobot3_ws/ROKEY_P3_A3`)은 개인 작업 사본이다. 9/17 에 HEAD 가 `5107d7e` 였고 추적 안 된 파일이 있었다. 배포에 쓰지 않는다.

### 2. tmux 안에서 띄우고 C-c 로 내린다

```bash
tmux new-session -d -s p3
tmux send-keys -t p3 "source install/setup.bash && ros2 launch rokey_p3_bringup stub_loop.launch.py run_host:=master02" Enter
# 끝낼 때
tmux send-keys -t p3 C-c
```

- 창을 닫거나(`kill-window`) 세션을 죽이지 않는다. 이유는 위 "중지" 절.
- 멈춘 뒤 고아 노드가 없는지 본다. 아무것도 안 나와야 한다.

```bash
pgrep -af rokey_p3
```

- 남은 노드가 있으면 번호로 하나씩 죽이지 말고, 그 노드가 뜬 tmux 세션이나 컨테이너 이름으로 내린다. 9/17 에 PID 목록으로 kill 하다 `systemd --user` 가 섞여 사용자 세션이 통째로 끝난 일이 있었다([세션 운영](../process/agent-workflow.md#917-부터의-세션-운영)).

### 3. run 파일 다섯 개를 확인한다

run 디렉토리는 기본 `$HOME/.ros/rokey_p3/runs/<run-id>/` 다(`log_dir` 로 바꿨으면 그 경로).

```bash
ls $HOME/.ros/rokey_p3/runs/<run-id>/
```

`events.jsonl`, `order_status.jsonl`, `cabinet.jsonl`, `orders.jsonl`, `meta.json` 다섯 개가 있어야 한다.
뒤의 둘이 없으면 run 이 닫히지 않은 것이라 evidence 로 쓰지 않는다.

### 4. 집계기를 돌린다

```bash
python3 tools/aggregate_runs.py --run $HOME/.ros/rokey_p3/runs/<run-id> --protocol experiments/protocols/pharmacy-lap-pilot-v1.json
```

출력 `status` 의 뜻과 9/17 실제 run 결과는 [도구 README](../../tools/README.md#run-디렉토리-집계).
스텁 조합의 시간 값은 성능이 아니다. evidence run manifest 는 사람이 이 출력을 보고 따로 쓴다.

## 롤백
- 기동 실패, heartbeat/clock/인터락 이상, 회귀·protocol의 중단 조건이면 후보 실행을 멈춘다.
- 원본을 보존한 뒤 양쪽 프로세스를 정지하고 이전 승인 SHA·설정 조합으로 재기동한다.
- reset barrier와 smoke 확인 후 새 run을 기록한다.
- 이전 상태 확인도 실패하면 동작을 재개하지 않고 packet을 전달한다.

자동 deploy 스크립트·self-hosted runner는 아직 없다.
계정/명령 권한 설치는 [역할 가이드](../process/agent-workflow.md)의 현장 적용 항목이다.
