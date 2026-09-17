# sim — Isaac Sim 실행 코드

Isaac Sim 전용 Python으로 실행할 코드와 GPU 현장에서 수행하는 검사를 둔다.
현재 포함된 실행 코드는 [씬 로드 smoke 검사](tests/README.md), [0단계 빈 월드 + `/clock`](#0단계-빈-월드--clock), [0.5단계 M0609 보충 스테이지](#05단계-m0609-보충-스테이지)다.
병원 씬·AMR·센서·벨트·조제기 스폰·`/sim/reset` 은 아직 이 디렉토리에 구현되지 않았다.

```text
sim/
├── tests/          # 씬 로드 smoke 검사(Isaac), minimal_clock·m0609_refill_stage 검사(일반 Python)
└── standalone/     # minimal_clock.py(0단계 /clock), m0609_refill_stage.py(0.5단계 M0609 보충)
```

## `src/`와의 경계

`src/`는 ROS 패키지, `sim/`은 Isaac 런타임 코드다.
Isaac 모듈은 초기화된 Kit 런타임이 필요하므로 일반 Python·colcon 검사와 실행 경로를 분리한다.
이것은 우리 저장소의 런타임 경계이며 ROS에서 자산을 찾는 방법이 하나뿐이라는 뜻은 아니다.

## 빌드 셸과 실행 셸 분리

[환경 설정](../docs/setup/README.md)과 [DDS 프로파일](../docs/setup/ros2-wired-network.md)을 먼저 확인한다.
Isaac Sim 5.1의 내부 Python 3.11과 Ubuntu 24.04 기본 Jazzy의 Python 3.12를 섞지 않는다.
단순한 USD 파일 로드는 ROS 환경을 source할 필요가 없다.

**외부 ROS 빌드 셸**에서 description 패키지를 빌드하고 설치 경로를 확인한다.

```bash
cd /absolute/path/to/ROKEY_P3_A3
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rokey_p3_description
source install/setup.bash
ros2 pkg prefix --share rokey_p3_description
```

**별도의 깨끗한 Isaac 셸**에서는 위에서 확인한 경로를 명시적으로 전달한다.
예시 경로는 현장 설치 경로로 바꾼다. 네이티브 ROS가 자동 source되는 `~/.bashrc`나 상속된
`PYTHONPATH`·`LD_LIBRARY_PATH`를 그대로 사용하지 않는다. `bash --norc`만으로 상속 환경이 지워지지는 않는다.

```bash
export P3_SCENE_PATH=/absolute/path/to/install/rokey_p3_description/share/rokey_p3_description/stages/my_first_scene.usd
/absolute/path/to/isaacsim/python.sh /absolute/path/to/ROKEY_P3_A3/sim/tests/test_stage_loads.py
```

검사는 `P3_SCENE_PATH`를 우선하고, 없으면 기존 `AMENT_PREFIX_PATH`의 설치본 탐색을 지원한다.
경로를 찾기 위해 native ROS 전체 환경을 Isaac 셸에 source하지 않는다.
입력 씬은 설치 산출물을 기준으로 하고 실제 경로·해시를 실행 기록에 남겨 오래된 설치본과 소스를 혼동하지 않는다.

## 0단계: 빈 월드 + `/clock`

`standalone/minimal_clock.py` 는 ground plane 하나만 있는 월드를 띄우고 ROS 2 브릿지로 `/clock` 만 낸다.
[계약 v1](../docs/architecture/delivery-contract-v1.md) 2.1절(`/clock`: `rosgraph_msgs/Clock`, R, 60 Hz 목표, 작성자 isaac 하나)과
4절(stamp 는 sim time, 리셋 barrier 밖에서 되감지 않음)만 다룬다. 로봇·센서·벨트·조제기·병원 씬·`/sim/reset` 은 없다(1단계 이후, simulation 레인).

상태: 스크립트는 main 에 있다(#83). **Isaac 에서 아직 한 번도 실행되지 않았다**(2026-09-17 기준).
아래 구성의 근거는 NVIDIA 소스·문서를 읽은 것이고, 마스터에서 본 것은 설치본 파일과 환경뿐이다([9/17 관측](#917-관측)).
`/clock` 발행·주기·QoS·단조성·종료 코드는 전부 미확인이다.

### 구성

- OmniGraph `/P3ClockGraph`: `OnPlaybackTick` → `IsaacReadSimulationTime` → `ROS2PublishClock`.
  노드 id 와 연결은 NVIDIA `IsaacSim` 저장소 태그 `v5.1.0` 의 `standalone_examples/api/isaacsim.ros2.bridge/clock.py` 와 같다.
- QoS: `qosProfile` 을 비운다. 5.1.0 `OgnROS2PublishClock.cpp` 는 빈 값이면 `rmw_qos_profile_default`(keep last, reliable, volatile)에 `queueSize`(10)를 깊이로 쓴다.
- 되감기: `IsaacReadSimulationTime.inputs:resetOnStop` 을 `False` 로 **명시**한다. 5.1 [ROS 2 Clock 안내](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/ros2_tutorials/tutorial_ros2_clock.html)와
  [노드 문서](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/py/source/extensions/isaacsim.core.nodes/docs/ogn/OgnIsaacReadSimulationTime.html)에 따르면 `False` 는 Stop/Play 에도 단조 증가다.
  기본값이 `False` 지만 C++ 상태 초기값이 `true` 라서 기본값에 기대지 않는다.
- 주기: 앱 업데이트 한 번에 `/clock` 한 번. 루프를 `--rate` 로 wall 기준 조절한다. 업데이트가 느리면 목표보다 낮게 나오고 따라잡으려 몰아 내지 않는다.
  업데이트 한 번에 sim time 은 `render_dt` 만큼 간다. 그래서 기대 실시간 비율은 `render_dt × rate` 이고 시작 로그의 `expected_rtf` 에 찍힌다.
- 종료: `SimulationApp` 은 생성 때 SIGINT 에 `close()` 없이 `sys.exit(0)` 하는 처리기를 건다(5.1.0 `simulation_app.py`). 스크립트가 그 처리기를 플래그로 바꿔 루프를 빠져나와 `simulation_app.close()` 를 부른다.
  앱이 뜨기 전(`SimulationApp` 생성 중)의 Ctrl+C 는 NVIDIA 처리기가 받는다.
- 루프 조건: 창이 있으면 `simulation_app.is_running()` 이 False 가 될 때 멈춘다. `--headless` 면 `is_running()` 이 False 여도 `is_exiting()` 이 False 인 동안 계속 돈다.
  수업 예제 `7_pick_place_color.py`(dev01 에서 읽기만 함) 주석이 "headless 에서 `is_running()` 이 바로 False 를 돌려주는 경우가 있다" 고 적고 `is_running() or args.headless` 로 피한다. NVIDIA 5.1.0 `standalone_examples/api/isaacsim.simulation_app/livestream.py`(headless)도 `kit._app.is_running() and not kit.is_exiting()` 로 돌고 스테이지 검사를 하지 않는다. 5.1.0 `is_running()` 은 스테이지가 없을 때도 False 다. 우리 환경에서 실제로 그런지는 미관측이다.
  headless 로 띄웠는데 곧바로 `stop reason=app_stopped` 가 나오면 이 조건이 아닌 다른 종료 경로다. 그 로그를 보고한다.

인자:

| 인자 | 기본값 | 무엇 |
| --- | --- | --- |
| `--headless` | 꺼짐 | 창 없이 |
| `--rate` | `60` | 초당 앱 업데이트 목표(wall). `/clock` 발행 수와 같다 |
| `--duration` | `0` | wall 초. 0 이면 SIGINT 까지 |
| `--physics-dt` | Isaac 기본 | 물리 스텝(sim 초). 실제 값은 시작 로그 |
| `--render-dt` | Isaac 기본 | 업데이트당 sim 초. 실제 값은 시작 로그 |
| `--stop-play-after` | `0` | wall 초 뒤 timeline Stop → Play 한 번. 되감기 관측용. 0 이면 안 함 |

로그 세 종류(각 한 줄):

```text
[minimal_clock] start isaac=... RMW_IMPLEMENTATION=... ROS_DOMAIN_ID=... ROS_DISTRO=... FASTRTPS_DEFAULT_PROFILES_FILE=... ld_internal_jazzy=... ld_opt_ros=... physics_dt=... render_dt=... rate_hz=... expected_rtf=... topic=/clock qos=reliable/volatile/keep_last depth=10 reset_on_stop=False
[minimal_clock] stop_play sim_time_before=... sim_time_after=...
[minimal_clock] stop reason=sigint|duration|app_stopped updates=... wall_s=... loop_hz=... sim_s=... rtf=... sim_time=...
```

`FASTRTPS_DEFAULT_PROFILES_FILE` 은 Isaac 프로세스에 넘어온 값일 뿐 내부 Fast DDS 가 그 파일을 읽었다는 뜻이 아니다(3b 에서 확인).
`ld_internal_jazzy`·`ld_opt_ros` 는 `LD_LIBRARY_PATH` 에 Isaac 내부 Jazzy 라이브러리 경로와 `/opt/ros/` 가 있는지다. 어느 라이브러리가 실제로 로드됐는지는 아니다.
`loop_hz` 는 wall 초당 업데이트(= `/clock` 발행) 수로 계약의 60 Hz 목표와 비교한다. `rtf` 는 같은 구간의 sim 초 / wall 초다.
`ROS_DISTRO` 는 브릿지 확장이 켜진 뒤 읽는다. 비어 있으면 확장이 Ubuntu 버전으로 정해 넣는다(5.1.0 `extension.py`).

### 내부 Jazzy 라이브러리 방식과 시스템 ROS

근거(확인일 2026-09-17):
- 5.1 [ROS 설치 안내](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/install_ros.html): Isaac 을 띄우는 터미널에서는 **Isaac 내부 라이브러리만** source 하거나
  **Python 3.11 로 빌드한** ROS 2 만 source 한다. Ubuntu 24.04 의 시스템 Jazzy(Python 3.12)는 source 하지 않는다.
  ROS 를 source 하지 않으면 Ubuntu 24.04 에서 내부 Jazzy 라이브러리를 자동으로 쓴다. 명시하려면 `ROS_DISTRO=jazzy`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`,
  `LD_LIBRARY_PATH` 에 `<isaacsim>/exts/isaacsim.ros2.bridge/jazzy/lib` 를 더한다.
- 5.1.0 브릿지 `extension.py` 는 시작할 때 별도 프로세스로 `jazzy/lib` 를 로드해 보고, 실패하면 위 환경변수 안내를 찍고 확장을 끈다.

그래서 **경우 A(내부 Jazzy, 상속 환경 없음)가 기본**이다. 경우 B(시스템 Jazzy 를 source 한 셸)는 문서상 지원 경로가 아니다.
master02 의 `~/.bashrc` 는 `ROS_DOMAIN_ID=115`, `ROS_DISTRO=jazzy`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, `FASTRTPS_DEFAULT_PROFILES_FILE=$HOME/.ros/fastdds_whitelist.xml` 을 export 하고
`/opt/ros` 는 자동 source 하지 않는다(마클 관측 2026-09-17, 로그인 셸 `LD_LIBRARY_PATH` 에 `/opt/ros` 항목 0).
A 가 실패했을 때 원인을 가르려고만 B 를 돌린다. B 가 되더라도 기본 절차로 삼지 않고 결과를 PR 에 적는다.

### 9/17 관측

출처: **마클1** = master01 관측 세션, **마클2** = master02 관측 세션. 작전 세션이 전달한 보고를 옮긴 것이고 이 문서 작성자가 직접 본 것은 없다.
시각은 보고에 적힌 그대로다(시간대 표기 없음). 이 스크립트는 아래 어느 관측에서도 실행되지 않았다.

master02 (`IsaacSim07`, 마클2, Isaac 미기동 상태의 파일·환경 읽기):
- `~/isaacsim/VERSION` 은 `5.1.0-rc.19+release.26219.9c81211b.gl`.
- `~/isaacsim/exts` 에 `isaacsim.ros2.bridge`·`isaacsim.ros2.sim_control`·`isaacsim.ros2.tf_viewer`·`isaacsim.ros2.urdf` 가 있다. `isaacsim.ros2.bridge` 아래 `humble`·`jazzy` 가 있고 `jazzy` 아래 `lib`·`rclpy` 가 있다.
- `standalone_examples/api/isaacsim.ros2.bridge/clock.py` 가 이 스크립트와 같은 그래프 패턴(`OnPlaybackTick` → `ROS2PublishClock`, `IsaacReadSimulationTime` → `timeStamp`)이다. 예제의 `topicName` 은 `sim_time` 이다.
- 설치본 `docs/ogn/OgnIsaacReadSimulationTime.rst` 가 `resetOnStop` 을 기본 False, "False means time increases monotonically" 로 적는다.
- `~/.bashrc` 는 `/opt/ros` 를 자동 source 하지 않고 `ROS_DOMAIN_ID=115`·`RMW_IMPLEMENTATION=rmw_fastrtps_cpp`·`FASTRTPS_DEFAULT_PROFILES_FILE`(whitelist)을 export 한다.

master01 (`IsaacSim14`, 마클1):
- `~/.bashrc` 124-147행이 `LD_LIBRARY_PATH` 에 `~/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib` 를 더한다.
- 14:29: GUI 로 뜬 Isaac kit 프로세스(`apps/isaacsim.exp.full.kit`)의 environ 에 `ROS_DOMAIN_ID=115`·`rmw_fastrtps_cpp`·whitelist 프로파일이 있었다. 그런데 그 프로세스의 **UDP 소켓이 0개**였다(DDS 참여자 없음). 같은 기계에서도 `/clock` 이 보이지 않았다.
- 14:11: 같은 기계 터미널에서 `/clock` echo 가 보였다. 그때 도메인은 116 이었다고 한다(재범 전언, 마클 관측 아님).
- 14:33:23: master02 의 토픽 목록에 `/clock` 이 한 번 보였다가 사라졌다. 누가 냈는지는 미확인.

두 PC 사이:
- 14:30-14:35 에 도메인 115·유선·whitelist 로 talker/echo 가 양방향으로 확인됐다.

판단(관측 아님): "Isaac 의 `/clock` 이 다른 PC 에서 안 보인다" 의 1차 점검 대상은 네트워크가 아니라 Isaac 프로세스 쪽이다. master01 14:29 의 UDP 소켓 0개가 그 근거다.
그 kit 에서 bridge 확장이 켜져 있었는지, Play 상태였는지, 그래프가 있었는지는 보고에 없어 미확인이다.

### Isaac 이 ROS 2 에 참여하고 있는지 보는 법

앞 단계가 아니면 뒤 단계는 볼 필요가 없다. 위에서부터 순서대로 보고, 결과를 단계 번호와 함께 적는다.

1. **Play 상태인가.** `OnPlaybackTick` 은 타임라인이 재생 중일 때만 돈다. GUI 는 재생 버튼 상태를 본다. 이 스크립트는 시작 뒤 스스로 Play 한다.
2. **bridge 확장이 켜져 있는가.** GUI 는 Window → Extensions 에서 `isaacsim.ros2.bridge` 가 enabled 인지 본다. 로그에 `ROS2 Bridge startup failed` 가 있으면 여기서 멈춘 것이다.
3. **그래프가 지금 씬에 있는가.** GUI 에서 만든 Action Graph 는 씬을 저장하지 않고 다시 열면 없다. Stage 창에서 그래프 prim 과 `ROS2PublishClock` 노드를 찾는다.
   파일로 확인할 때 `.usda` 는 텍스트 검색이 되고 `.usd` 는 `strings <씬>.usd | grep -c ROS2PublishClock` 로 흔적만 본다(보조, 0 이 아니라고 그래프가 연결됐다는 뜻은 아니다).
4. **DDS 참여자가 있는가.** kit(또는 `python.sh` 의 자식 python) PID 로 UDP 소켓을 센다. **0 이면 참여자가 없다**. 이 경우 도메인·네트워크를 볼 단계가 아니다.

   ```bash
   pgrep -af 'isaacsim.exp.full.kit|minimal_clock.py'      # kit 또는 python PID 를 고른다
   ss -uanp | grep "pid=<PID>,"
   ```

5. **그 프로세스의 환경이 맞는가.**

   ```bash
   tr ' ' '
' < /proc/<PID>/environ | grep -E 'ROS_DOMAIN_ID|RMW|FASTRTPS'
   ```

6. **같은 기계에서 보이는가.** 같은 도메인·프로파일의 ROS 셸에서 `ros2 topic info /clock -v`(발행자 수, QoS).
7. **다른 PC 에서 보이는가.** 6 이 되는데 7 이 안 될 때만 [유선망 설정](../docs/setup/ros2-wired-network.md)의 네트워크 점검으로 넘어간다.

주의: 데스크톱 아이콘·런처·다른 사용자 세션으로 GUI 를 띄우면 `~/.bashrc` 를 읽는 셸을 거치지 않아 `ROS_DOMAIN_ID`·`FASTRTPS_DEFAULT_PROFILES_FILE` 이 상속되지 않을 수 있다.
그래서 셸에 값이 있다는 것으로 판단하지 않고 5 의 `/proc/<PID>/environ` 을 본다. 환경이 맞아도 4 가 0 일 수 있다(master01 14:29).

### 도메인과 `/clock` 작성자

`ROS_DOMAIN_ID=115` 는 통합 도메인으로 쓰자는 **제안이고 아직 결정되지 않았다**. 계약 4절대로 한 도메인에서 `/clock` 작성자는 하나다.
115 에서 이 스크립트를 띄우기 전에 `ros2 topic info /clock -v` 로 발행자 수를 본다. **발행자가 이미 있으면 115 에서 띄우지 않는다.** 다른 도메인에서 띄우고, 붙일 스텁 스택(`stub_loop.launch.py`)도 같은 도메인으로 띄운다.
같은 기계에 다른 사람의 Isaac 이 돌 수 있다(9/17 master02 관측). 그 프로세스를 끄지 않는다.

### master02 절차 (마클)

계약 1절의 isaac 호스트는 master01 이지만 이 절차는 관측 가능한 master02 기준이다. master01 절차는 세준 확인 뒤에 적는다.
관측만 한다. 코드·설정을 고치지 않는다. 명령마다 출력 원문과 exit code 를 남긴다.
같은 기계에 다른 사람의 Isaac 프로세스가 돌 수 있다(2026-09-17 관측: `m0617_pick_place_fsm.py`, `/clock` 미발행). 끄지 않는다.

**0. 준비** — 경로 두 개는 현장 값으로 바꾼다(마클 확인 필요: 저장소 클론 위치와 `rokey_p3_bringup` 이 설치된 워크스페이스).

```bash
export P3_REPO=/absolute/path/to/ROKEY_P3_A3      # 이 브랜치를 체크아웃한 클론
export P3_WS_INSTALL=/absolute/path/to/install     # rokey_p3_bringup 이 든 colcon install
git -C "$P3_REPO" rev-parse HEAD
git -C "$P3_REPO" status --porcelain
cat ~/isaacsim/VERSION
ls ~/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib | head
ls ~/isaacsim/standalone_examples/api/isaacsim.ros2.bridge/
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv
```

**1. `/clock` 작성자가 아직 없는지** — ROS 셸(시스템 Jazzy)에서.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=115 RMW_IMPLEMENTATION=rmw_fastrtps_cpp
ros2 topic info /clock -v
```

발행자가 이미 있으면 멈추고 그 출력을 보고한다. 작성자는 하나여야 한다([도메인과 `/clock` 작성자](#도메인과-clock-작성자)).

**2A. Isaac 띄우기 — 경우 A(내부 Jazzy)**: 새 터미널. `env -i` 로 상속 환경을 버리고 필요한 값만 넘긴다.
domain·RMW·DDS 프로파일 세 값은 `~/.bashrc` 에 있어도 `env -i` 가 지우므로 **명시해 넘긴다**([일정](../docs/planning/schedule.md) "교육장에서 최우선" 4번: Isaac 프로세스에 DDS 프로파일 전달).
`FASTRTPS_DEFAULT_PROFILES_FILE` 은 [유선망 설정](../docs/setup/ros2-wired-network.md)의 whitelist 파일이다(master02 에 있음, 마클 관측: UDPv4 전용, `useBuiltinTransports` false, 127.0.0.1 과 10.10.0.1-10.10.0.4).
우리 ROS 스택은 이 파일로 UDP 만 쓴다. Isaac 쪽이 이 파일을 안 읽으면 기본 전송(공유 메모리 + 모든 인터페이스 UDP)이 되어 경로가 어긋날 수 있다(가설, 미관측). 읽는지는 3b 에서 본다.

```bash
cd "$P3_REPO"
env -i HOME="$HOME" USER="$USER" TERM="$TERM" PATH=/usr/local/bin:/usr/bin:/bin \
  ROS_DISTRO=jazzy RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID=115 \
  FASTRTPS_DEFAULT_PROFILES_FILE="$HOME/.ros/fastdds_whitelist.xml" \
  LD_LIBRARY_PATH="$HOME/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib" \
  ~/isaacsim/python.sh sim/standalone/minimal_clock.py --headless 2>&1 | tee -i /tmp/p3-minimal-clock-A.log
```

`[minimal_clock] start` 줄이 나오고 `FASTRTPS_DEFAULT_PROFILES_FILE=/home/rokey/.ros/fastdds_whitelist.xml ld_internal_jazzy=True ld_opt_ros=False` 인지 본다.
`error` 줄이나 `ROS2 Bridge startup failed` 가 나오면 그 앞뒤 로그를 보고하고 2B 로 간다.

**2B. 비교용 — 경우 B(시스템 Jazzy 를 source 한 셸)**: 2A 가 실패했을 때만. 5.1 문서상 지원 경로가 아니다.

```bash
cd "$P3_REPO"
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=115 RMW_IMPLEMENTATION=rmw_fastrtps_cpp
~/isaacsim/python.sh sim/standalone/minimal_clock.py --headless 2>&1 | tee -i /tmp/p3-minimal-clock-B.log
```

**3. 발행 확인** — 1 의 ROS 셸에서, Isaac 이 도는 동안.

```bash
ros2 topic info /clock -v                 # 기대: Publisher count 1, Reliability RELIABLE, Durability VOLATILE
timeout -s INT 15 ros2 topic hz /clock    # wall 기준 평균 Hz. 목표 60
ros2 topic echo /clock --once; sleep 2; ros2 topic echo /clock --once   # 두 번째 sec/nanosec 가 더 크다
```

1 의 ROS 셸은 `~/.bashrc` 로 whitelist 프로파일을 이미 쓴다. `printenv FASTRTPS_DEFAULT_PROFILES_FILE` 출력도 함께 남긴다.

**3b. Isaac 의 Fast DDS 가 whitelist 프로파일을 읽는지** — 마클 확인 필요. Isaac 이 도는 동안. 한 가지 결과만으로 판정하지 않고 셋을 모두 적는다.

```bash
pgrep -af 'sim/standalone/minimal_clock.py'; PID=$(pgrep -f 'sim/standalone/minimal_clock.py' | tail -n 1); echo "$PID"
tr '\0' '\n' < /proc/$PID/environ | grep -E '^(FASTRTPS_DEFAULT_PROFILES_FILE|ROS_DOMAIN_ID|RMW_IMPLEMENTATION)='   # (a) 변수 전달
ls -l /proc/$PID/fd 2>/dev/null | grep -c /dev/shm        # (b) 공유 메모리 파일 수. 프로파일이 읽혔으면 0 이어야 한다(useBuiltinTransports false)
ss -uanp 2>/dev/null | grep "pid=$PID," | awk '{print $4}' | sort | uniq -c   # (c) UDP 소켓 주소. 0.0.0.0 과 특정 IP 중 무엇에 묶였는지
```

`python.sh` 셸과 그 자식 python 이 둘 다 잡힐 수 있다. `PID` 는 `pgrep -af` 목록에서 python 실행 파일 쪽이어야 한다. 셸이 골라졌으면 그 PID 로 바꿔 다시 본다.
비교: 3b 를 끝낸 뒤 Isaac 을 Ctrl+C 로 내리고, 2A 명령에서 `FASTRTPS_DEFAULT_PROFILES_FILE=...` 줄만 뺀 채 다시 띄워 (b)·(c) 를 한 번 더 본다. 두 결과가 같으면 내부 Fast DDS 가 변수를 안 읽는다는 쪽이다.
구독 쪽 비교(같은 기계라 둘 다 보일 수 있어 판정력은 약하다): whitelist 가 있는 셸과 없는 셸에서 각각 `ros2 topic hz /clock` 이 도는지.

```bash
env -u FASTRTPS_DEFAULT_PROFILES_FILE bash -c 'source /opt/ros/jazzy/setup.bash; ros2 daemon stop; timeout -s INT 10 ros2 topic hz /clock'
bash -c 'source /opt/ros/jazzy/setup.bash; ros2 daemon stop; timeout -s INT 10 ros2 topic hz /clock'
```

**4. Stop/Play 에 되감기지 않는지** — Isaac 을 Ctrl+C 로 내리고 옵션을 붙여 다시 띄운다(2A 또는 성공한 경우의 명령 끝에 `--stop-play-after 10`).
Isaac 로그의 `stop_play` 줄에서 `sim_time_after >= sim_time_before` 인지, 그 사이 ROS 셸에서 아래 출력의 `sec` 가 줄지 않는지 본다.

```bash
timeout -s INT 20 ros2 topic echo /clock --field clock.sec | uniq
```

**5. 스텁 한 바퀴를 Isaac `/clock` 으로** — Isaac 을 띄운 채 새 ROS 셸에서. 이 run 은 smoke 다.
[protocol](../experiments/protocols/pharmacy-lap-pilot-v1.json) 상 기동 직후 epoch 1 트립은 시행이 아니므로 evidence 시행으로 세지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
source "$P3_WS_INSTALL/setup.bash"
export ROS_DOMAIN_ID=115 RMW_IMPLEMENTATION=rmw_fastrtps_cpp
ros2 launch rokey_p3_bringup stub_loop.launch.py publish_clock:=false pharmacy_only:=true run_host:=master02
```

다른 ROS 셸에서 `ros2 topic info /clock -v` 가 여전히 발행자 1 인지 본다(`stub_sim` 이 내면 2).
`order_generator` 로그의 `Deliver` 결과가 나오면 launch 터미널에서 **Ctrl+C**(SIGINT)로 내린다([배포 runbook 중지](../docs/runbooks/deployment.md#중지)).
run 디렉토리는 `log_dir` 을 안 줬으면 `$ROS_HOME/rokey_p3/runs`(`ROS_HOME` 이 없으면 `~/.ros`) 아래 `<UTC>-master02-<hex>` 다.

```bash
RUN=$(ls -d "${ROS_HOME:-$HOME/.ros}"/rokey_p3/runs/*-master02-* | tail -n 1); echo "$RUN"
ls "$RUN"                                   # orders.jsonl, meta.json 이 있어야 run 이 닫힌 것
cat "$RUN/orders.jsonl"                     # 기대: HOLD_RETURN, reason pharmacy_only
python3 "$P3_REPO/tools/aggregate_runs.py" --run "$RUN" --protocol "$P3_REPO/experiments/protocols/pharmacy-lap-pilot-v1.json"
```

**6. 종료** — Isaac 터미널에서 Ctrl+C. `tmux` 면 `tmux send-keys -t <세션> C-c`. `kill -TERM`·`kill-session`·`docker stop` 은 쓰지 않는다.

```bash
echo "exit=${PIPESTATUS[0]}"    # tee -i 파이프의 첫 명령(Isaac) exit code. 기대 0
```

`[minimal_clock] stop reason=sigint ... loop_hz=... rtf=...` 줄과 exit code 를 보고한다.

**보고할 것**: 0 의 출력, 2A(와 2B) 로그 원문, 3·4·5 의 출력, 6 의 exit code. 관측과 판단을 나눠 적는다.

### 1단계 후보 메모

simulation 레인(세준)의 몫이다. 여기서는 구현하지 않고 후보만 적는다. 어느 것도 확인·결정되지 않았다.

- 조제실 최소 구성: 직선 벨트 1구간 + 봉투 + 끝 정지 센서.
- `/sim/reset`: 타임라인 Stop 없이 상태만 되돌리거나, Stop 을 쓰면 `resetOnStop` False 로 `/clock` 이 되감기지 않게 한다(계약 4절). 어느 쪽이 되는지는 미확인.
- `isaacsim.ros2.sim_control` 확장: master02 `~/isaacsim/exts` 에 있다(마클2 관측). ROS 2 로 시뮬레이션을 제어하는 확장으로 보이며 동작은 미확인.
- 수업 자산 `~/cobot3_ws/isaacpjt/M0609/`: dev01(재범 노트북)에서 작전 세션이 본 경로다. 292 MB, `Collected_m0609_gripper/m0609_gripper.usd` 와 `rmpflow/` 설정이 있다. master02 개발 클론의 미추적 `isaacpjt/M0609/` 는 마클2 관측이고 내용이 같은지는 미확인.
  저장소에 넣지 않는다. 스크립트는 경로를 인자로 받고, 실행 기록에 쓴 파일의 sha256 을 남기는 방식을 권한다.

## 0.5단계: M0609 보충 스테이지

`standalone/m0609_refill_stage.py` 는 빈 월드에 M0609 + 그리퍼 USD 와 상자 셋(선반 고정, 약통 강체, 위가 열린 조제기 슬롯 고정)을 놓는다.
M0609 가 선반의 약통을 집어 슬롯에 넣는 장면을 본다. 컨베이어·조제기 스폰·`/sim/reset`·AMR 은 없다(simulation·navigation 레인).

상태: **Isaac 에서 한 번도 실행되지 않았다**(2026-09-17 기준). 아래 사실은 파일을 읽은 것이고, 동작·도달 범위·파지·주기는 전부 미확인이다.

### 모드

| 모드 | 무엇 | ROS |
| --- | --- | --- |
| `--mode selfdemo` | Lula IK 로 TCP 를 선반 위 → 잡기 → 들기 → 슬롯 위 → 삽입 → 놓기 → 후퇴로 한 번 움직인다. 각 자세에 도달한 관절값을 `teach` 줄로 찍는다 | `/clock` 만 |
| `--mode ros`(기본) | 계약 v1 2.1절 M0609 항목의 이름·타입·QoS 로 브릿지. `rokey_p3_manipulation` 의 `m0609_arm` 이 이 씬을 그대로 움직인다 | 아래 표 |

`--mode ros` 토픽(계약 2.1절 "amr_1 팔과 같다", QoS 는 `arm_node.py` 의 상수와 같게 두었다):

| 토픽 | 방향 | 타입 | QoS | 주기 |
| --- | --- | --- | --- | --- |
| `/clock` | 발행 | `rosgraph_msgs/Clock` | R | 업데이트마다([0단계](#0단계-빈-월드--clock)와 같은 그래프) |
| `/m0609/joint_states` | 발행 | `sensor_msgs/JointState` 팔 6개, `position`·`velocity`, stamp 는 sim time | S(best effort, depth 5) | wall 30 Hz |
| `/m0609/gripper/holding` | 발행 | `std_msgs/Bool` | H(reliable, depth 1) | wall 10 Hz |
| `/m0609/arm/joint_command` | 구독 | `sensor_msgs/JointState` `position` | R(reliable, depth 10) | 받는 대로 |
| `/m0609/gripper/command` | 구독 | `std_msgs/Bool`, true = 닫기 | R | 받는 대로 |

- `joint_command` 에 팔 관절이 아닌 이름이 하나라도 섞이면 그 메시지를 통째로 버리고 로그에 이유를 남긴다(계약 2.1절). 일부 관절만 온 명령은 받는다.
- `holding` 은 단순 판정이다: 그리퍼가 닫힘 명령 상태이고, TCP(`--grip-link` + `--tcp-offset`)와 약통 중심 거리가 `--hold-distance` 보다 작으면 true.
- `--attach`: 닫힘 상태에서 위 거리 조건을 만족하면 `--grip-link` 와 약통 사이에 `PhysicsFixedJoint` 를 만들고, 열면 지운다. 물리 마찰 파지가 안 될 때의 폴백이다([일정](../docs/planning/schedule.md) "파지가 안 되면 Surface Gripper 고정" 과 같은 취지). 어느 쪽인지 시작 줄 `grasp=physics|attach` 에 찍는다.
- 팔 관절 드라이브는 USD 값을 `--drive`(기본 1e8, 1e4, 1e8)로 덮는다. 바꾸기 전후 값을 관절마다 찍는다. `--keep-usd-drives` 면 덮지 않는다.
- `/clock`·SIGINT 처리·시작 환경 줄은 `minimal_clock.py` 를 가져다 쓴다. `resetOnStop` False, 종료 줄에 `loop_hz`·`rtf`.
- 배치가 앞뒤가 안 맞으면(약통이 선반 위에 없음, 슬롯 칸이 약통보다 좁음, 선반·슬롯 겹침) Isaac 을 띄우기 전에 `error layout:` 줄과 exit 2 로 끝난다.

### 자산 — 저장소에 넣지 않는다

수업 자산 `~/cobot3_ws/isaacpjt/M0609/` 을 쓴다. 저장소에 커밋하지 않고 `--robot-usd` 등 절대 경로 인자로 준다. 시작 줄에 `--robot-usd` 파일의 sha256 을 찍는다(참조하는 `SubUSDs/` 는 해시에 안 들어간다).

dev01(재범 노트북)의 사본을 읽은 사실(2026-09-17, Simu 가 `usd-core` 로 파일만 열었다. Isaac 실행 아님):
- `Collected_m0609_gripper/m0609_gripper.usd` 는 바이너리 usdc, defaultPrim `/World`, `metersPerUnit` 1.0, upAxis Z.
- 로봇 `/World/m0609`(원점, 회전 없음). articulation root 는 `/World/m0609/root_joint`(body0 없는 fixed joint).
- 팔 관절 `/World/m0609/joints/joint_1` 부터 `joint_6`, 전부 revolute. 한계(USD, 도) `joint_3` ±150, 나머지 ±360. 드라이브 강성 11 에서 1135 로 낮다.
- 그리퍼 `onrobot_rg2ft`: 드라이브는 `finger_joint`(0 에서 67.6 도) 하나. 나머지 revolute 5개(`right_inner_finger_joint`, `left_inner_knuckle_joint`, `left_outer_knuckle_joint`, `left_inner_finger_joint`, `right_inner_knuckle_joint`)는 드라이브 없이 `physxMimicJoint:*` 속성만 있다.
  `link_6` 에 `onrobot_rg2ft/quick_changer` 가 fixed joint 로 붙는다. 파일을 열 때 `onrobot_rg2ft/world/visuals` 참조 하나가 풀리지 않는다는 경고가 났다.
- `rmpflow/m0609_description.yaml` cspace 는 `joint_1` 부터 `joint_6`, root `base_link`. URDF 는 `doosan-robot2/urdf/m0609_isaac_sim.urdf`(링크 `base_link`, `link_1` 부터 `link_6`, `tool0`).
- 수업 예제 `7_pick_place_color.py`(실행 안 함)가 쓰는 값: TCP 는 `link_6` 로컬 z 0.19671 m, 도구 자세 쿼터니언 (0, 1, 0, 0), 그리퍼 `finger_joint`·`right_inner_knuckle_joint` 열기 0.0 닫기 0.8 rad, 팔 드라이브 1e8·1e4·1e8. 이 스크립트 기본값은 여기서 왔다.
- 같은 예제 주석: headless 에서 `simulation_app.is_running()` 이 바로 False 가 되는 경우가 있다. 그래서 이 스크립트는 `--headless` 면 그 값으로 루프를 끝내지 않는다.

master02 에 같은 파일이 있는지, 내용이 같은지는 **미확인**(마클2 가 확인).
9/17 master01 Isaac 씬의 매니퓰레이터 prim 이 `/World/manipulator/m0617/…` 였다는 관측이 있다([manipulation README](../src/rokey_p3_manipulation/README.md#m0609_arm)). M0609 와 M0617 중 무엇으로 갈지는 정하지 않았다. 이 스크립트는 M0609 수업 자산 기준이다.

### 배치 기본값 — 임시

선반 중심 (0.35, 0.25, 0.05) 크기 0.16×0.16×0.10, 약통 중심 (0.35, 0.25, 0.14) 크기 0.04×0.04×0.08 질량 0.05 kg, 슬롯 바깥 상자 중심 (0.35, -0.25, 0.05) 크기 0.10×0.10×0.10 벽 0.01. 단위 m, 월드 프레임, 로봇 베이스는 원점.
수업 예제의 집기 영역(x 0.30 에서 0.38)과 놓기 발판(y ±0.20) 근처로 잡았을 뿐 **도달 범위·충돌은 확인하지 않았다**. `--shelf-xyz`, `--canister-xyz`, `--slot-xyz`, `--*-size` 로 바꾼다.
계약상 선반·슬롯 위치는 `zones.yaml` 의 `pharmacy` 프레임이다(계약 2.1절). 이 스테이지 좌표는 그것과 아직 연결하지 않았다.

### master02 절차 (마클2)

관측만 한다. 명령마다 출력 원문과 exit code 를 남긴다. 셸 환경은 0단계 경우 A 와 같다(`env -i` + 내부 Jazzy + whitelist).
띄우기 전에 [도메인과 `/clock` 작성자](#도메인과-clock-작성자) 규칙대로 `/clock` 발행자가 없는지 본다. 같은 기계에 다른 사람의 Isaac 이 돌 수 있다. 끄지 않는다.

**0. 자산과 경로** — 경로는 현장 값으로 바꾼다(마클 확인 필요).

```bash
export P3_REPO=/absolute/path/to/ROKEY_P3_A3          # 이 브랜치를 체크아웃한 클론
export P3_WS_INSTALL=/absolute/path/to/install         # rokey_p3_manipulation 이 든 colcon install
export M0609=/absolute/path/to/isaacpjt/M0609          # 수업 자산
git -C "$P3_REPO" rev-parse HEAD
ls -la "$M0609/Collected_m0609_gripper" "$M0609/rmpflow" "$M0609/doosan-robot2/urdf"
sha256sum "$M0609/Collected_m0609_gripper/m0609_gripper.usd" "$M0609/rmpflow/m0609_description.yaml" "$M0609/doosan-robot2/urdf/m0609_isaac_sim.urdf"
```

**1. selfdemo — ROS 없이 장면이 성립하는지 먼저.** 물리 파지로 한 번, 안 되면 `--attach` 로 한 번.

```bash
cd "$P3_REPO"
env -i HOME="$HOME" USER="$USER" TERM="$TERM" PATH=/usr/local/bin:/usr/bin:/bin \
  ROS_DISTRO=jazzy RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID=115 \
  FASTRTPS_DEFAULT_PROFILES_FILE="$HOME/.ros/fastdds_whitelist.xml" \
  LD_LIBRARY_PATH="$HOME/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib" \
  ~/isaacsim/python.sh sim/standalone/m0609_refill_stage.py --headless --mode selfdemo \
    --robot-usd "$M0609/Collected_m0609_gripper/m0609_gripper.usd" \
    --urdf "$M0609/doosan-robot2/urdf/m0609_isaac_sim.urdf" \
    --robot-description "$M0609/rmpflow/m0609_description.yaml" \
    --duration 120 2>&1 | tee -i /tmp/p3-m0609-selfdemo.log
echo "exit=${PIPESTATUS[0]}"
```

로그에서 볼 줄(순서대로):
- `[m0609_stage] dof count=… names=[…]` 와 `dof index=… name=… lower=… upper=… initial=…` — **USD 조인트 이름·개수·한계(rad)·초기값의 답이다.** 그대로 보고한다.
- `ee_candidate path=…` — end-effector·그리퍼 prim 경로 후보.
- `drive joint=… before=… after=…`, `start mode=selfdemo grasp=physics …`, `layout …`
- `selfdemo phase=…`, `selfdemo reached phase=… tcp_error_m=… holding=… joints=[…]`, `selfdemo ik_failed …`(있으면)
- `teach home_joint_positions=[…]`, `teach shelf_approach_joints=[…]` 등 5줄
- `selfdemo result canister_in_slot=True|False …`, `stop reason=duration … rtf=…`

`canister_in_slot=False` 이거나 `grasp` 뒤 `holding=False` 면 같은 명령 끝에 `--attach` 를 붙여 한 번 더 돌리고 두 로그를 같이 보고한다.
화면으로 보려면 `--headless` 를 빼고 GUI 가 있는 세션에서 돌리거나, 원격이면 아래 [원격으로 보기](#원격으로-보기-livestream)의 `--livestream` 을 쓴다.

**2. ros 모드 기동과 토픽 확인**

```bash
cd "$P3_REPO"
env -i HOME="$HOME" USER="$USER" TERM="$TERM" PATH=/usr/local/bin:/usr/bin:/bin \
  ROS_DISTRO=jazzy RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID=115 \
  FASTRTPS_DEFAULT_PROFILES_FILE="$HOME/.ros/fastdds_whitelist.xml" \
  LD_LIBRARY_PATH="$HOME/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib" \
  ~/isaacsim/python.sh sim/standalone/m0609_refill_stage.py --headless --mode ros \
    --robot-usd "$M0609/Collected_m0609_gripper/m0609_gripper.usd" 2>&1 | tee -i /tmp/p3-m0609-ros.log
```

`rclpy`·`sensor_msgs` import 에서 죽으면 그 로그를 보고한다. 수업 예제 주석은 이때 `PYTHONPATH=$HOME/isaacsim/exts/isaacsim.ros2.bridge/jazzy/rclpy` 와 `unset AMENT_PREFIX_PATH` 를 권한다(미확인). `env -i` 줄에 `PYTHONPATH=…` 를 더해 한 번 더 돌리고 둘 다 보고한다.

다른 셸(시스템 Jazzy, 도메인 115, whitelist):

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic info /m0609/joint_states -v          # 발행자 1, BEST_EFFORT
ros2 topic info /m0609/gripper/holding -v       # 발행자 1, RELIABLE
timeout -s INT 10 ros2 topic hz /m0609/joint_states
ros2 topic echo /m0609/joint_states --once
ros2 topic pub -w 1 --once /m0609/arm/joint_command sensor_msgs/msg/JointState \
  "{name: [joint_1], position: [0.3]}"
sleep 3; ros2 topic echo /m0609/joint_states --once --field position   # joint_1 이 0.3 근처인지
ros2 topic pub -w 1 --once /m0609/gripper/command std_msgs/msg/Bool "{data: true}"
ros2 topic pub -w 1 --once /m0609/arm/joint_command sensor_msgs/msg/JointState \
  "{name: [joint_1, shoulder_pan_joint], position: [0.0, 0.0]}"          # Isaac 로그에 joint_command dropped 가 떠야 한다
```

**3. waypoint 7개 티칭** — `m0609_arm` 파라미터 `home_joint_positions`, `shelf_approach_joints`, `shelf_grasp_joints`, `slot_a_approach_joints`, `slot_a_insert_joints`, `slot_b_approach_joints`, `slot_b_insert_joints`(각 6개, rad).
- 1차 후보: 1 의 `teach` 줄. slot b 는 `--slot-xyz` 를 b 자리로 바꾸고 `--slot-letter b` 로 selfdemo 를 한 번 더 돌린다.
- 손으로 맞출 때: ros 모드로 띄운 채 관절 명령을 보내고 실제 값을 읽는다. GUI 가 있으면 슬롯·선반 자세를 눈으로 보며 값을 고친다.

  ```bash
  ros2 topic pub -w 1 --once /m0609/arm/joint_command sensor_msgs/msg/JointState \
    "{name: [joint_1, joint_2, joint_3, joint_4, joint_5, joint_6], position: [0.0, 0.0, 1.57, 0.0, 1.57, 0.0]}"
  sleep 3; ros2 topic echo /m0609/joint_states --once --field position
  ```

  GUI 에서 관절을 직접 끌어 움직여도 이 스크립트는 명령이 오지 않는 동안 드라이브 목표를 바꾸지 않으므로 마지막 목표로 되돌아갈 수 있다(판단, 미관측). 그래서 명령을 보내고 읽는 방식을 기본으로 한다.
- 읽은 값은 파라미터 파일로 남긴다(저장소 밖, 실행 기록에 경로와 sha256).

  ```yaml
  m0609_arm:
    ros__parameters:
      use_sim_time: true
      home_joint_positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      shelf_approach_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      shelf_grasp_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      slot_a_approach_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      slot_a_insert_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      slot_b_approach_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
      slot_b_insert_joints: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
  ```

**4. `m0609_arm` 으로 `Refill` 한 번** — 2 의 Isaac 을 띄운 채 새 ROS 셸 둘.

```bash
source /opt/ros/jazzy/setup.bash && source "$P3_WS_INSTALL/setup.bash"
ros2 run rokey_p3_manipulation m0609_arm --ros-args --params-file /absolute/path/to/m0609_waypoints.yaml
```

```bash
source /opt/ros/jazzy/setup.bash && source "$P3_WS_INSTALL/setup.bash"
ros2 action send_goal --feedback /m0609/refill rokey_p3_interfaces/action/Refill "{item_id: 'demo', slot: 0}"
```

기대: feedback `phase` 가 `to_shelf`, `grasp`, `lift`, `to_slot`, `insert`, `retreat` 순서, 결과 `success: true`, `lot_id: lot-demo-01`. Isaac 로그의 `gripper close`/`gripper open`(와 `--attach` 면 `attach`/`release`).
실패 사유는 `m0609_arm` 로그에 있다([manipulation README](../src/rokey_p3_manipulation/README.md#m0609_arm) "실패"). 물리 파지로 `holding` 이 true 가 안 되면 2 를 `--attach` 로 다시 띄운다.
종료는 `m0609_arm` 과 Isaac 모두 각 터미널에서 Ctrl+C(SIGINT). 종료 줄과 `echo "exit=${PIPESTATUS[0]}"` 를 보고한다.

**보고할 것**: 0 출력, 1 로그(물리·attach), 2 로그와 토픽 출력, 3 에서 쓴 값, 4 의 feedback·결과·양쪽 로그. 관측과 판단을 나눠 적는다.

### 원격으로 보기: livestream

기본은 꺼짐이다. 켜면 수업 예제 `7_pick_place_color.py` 의 `LIVESTREAM=1` 과 같게 한다: `SimulationApp` 을 headless 로 띄우되 `hide_ui` False, 창 크기 `--stream-width`×`--stream-height`(기본 1920×1080), 그 뒤 `--livestream-extension`(기본 `omni.kit.livestream.webrtc`)을 켠다.
`--livestream` 은 `--headless` 를 겸한다. 시작 줄 `livestream enabled=… extension=… size=…` 에 찍힌다.

```bash
# 절차 1 또는 2 의 명령에서 --headless 를 --livestream 으로 바꾼다
~/isaacsim/python.sh sim/standalone/m0609_refill_stage.py --livestream --mode selfdemo …
```

접속 — **전부 마클 확인 필요**(9/17 기준 우리 환경에서 스트림을 본 기록 없음):
- 확장 이름: 수업 예제는 `omni.kit.livestream.webrtc`, NVIDIA 5.1.0 `standalone_examples/api/isaacsim.simulation_app/livestream.py` 는 `omni.services.livestream.nvcf` 를 켠다. master02 에 무엇이 있는지 `ls ~/isaacsim/exts ~/isaacsim/extscache | grep -i livestream` 로 보고, 기본값이 없으면 `--livestream-extension` 으로 바꾼다.
- 클라이언트: 5.1 [livestream 클라이언트 안내](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/manual_livestream_clients.html)의 Isaac Sim WebRTC Streaming Client. 같은 네트워크에서 master02 IP 로 붙는다(같은 기계면 127.0.0.1).
- 포트: 같은 안내가 UDP 47998, TCP 49100 을 연다고 적는다. 방화벽·유선망 whitelist 와 겹치는지 확인한다: `ss -lunp | grep 47998; ss -ltnp | grep 49100`(Isaac 을 띄운 뒤).
- 제한(같은 안내): 인스턴스 하나에 클라이언트 하나, 스트리밍 방식도 하나. 같은 기계에 다른 사람의 Isaac 이 스트리밍 중이면 포트가 겹칠 수 있다(판단, 미관측).
- 수업 예제 주석: SSH 세션에서 창 없이 띄우면 GLFW 초기화로 죽으므로 원격에서는 스트리밍이 필수다. 이 주석은 관측하지 않았다.

### 확인할 가정

| 가정 | 확인 방법 |
| --- | --- |
| master02 에 같은 자산이 있고 내용이 같다 | 0 의 `sha256sum` 을 dev01 값과 비교(dev01 값은 PR 에 적는다) |
| USD defaultPrim 을 `/World` 에 참조하면 로봇이 `/World/m0609` 에 온다 | 1 로그에 `robot_prim` 오류가 없고 `dof count` 줄이 나온다 |
| articulation dof 이름에 `joint_1` 부터 `joint_6` 과 `finger_joint` 가 있다 | 1 의 `dof` 줄. 없으면 `error … are not articulation dofs` |
| mimic 관절이 `finger_joint` 를 따라간다(그리퍼가 열리고 닫힌다) | GUI 로 보거나 1 의 `dof` 줄에 나머지 그리퍼 관절이 dof 로 잡히는지 |
| 드라이브를 1e8 로 올리면 팔이 명령 자세를 따라간다 | 1 의 `tcp_error_m`, 2 의 `joint_1` 0.3 확인 |
| 기본 배치가 도달 범위 안이다 | 1 에 `ik_failed` 가 없고 `tcp_error_m` 이 작다 |
| 물리 파지로 약통이 들린다 / 안 되면 `--attach` 로 된다 | 1 의 `holding`, `canister_in_slot` 을 두 모드로 |
| 실행 중 만든 `PhysicsFixedJoint` 를 PhysX 가 반영한다 | `--attach` 로 들기 단계에서 `holding=True` 가 유지된다 |
| 내부 rclpy 에 `sensor_msgs`·`std_msgs` 가 있다 | 2 기동 로그에 import 오류가 없다 |
| `/m0609/*` QoS 가 `m0609_arm` 과 맞는다 | 2 의 `topic info -v`, 4 에서 `m0609_arm` 이 joint_states 를 받는다 |
| headless 에서 루프가 바로 끝나지 않는다 | 1 의 `stop reason=duration`(바로 `app_stopped` 로 끝나지 않는다) |
| `--livestream` 확장·포트·클라이언트 접속 | 위 "원격으로 보기" 의 명령과 접속 결과 |

## 향후 ROS Bridge 실행기

센서·로봇 토픽을 더할 때도 위 내부 Jazzy 라이브러리 방식 또는 Python 3.11로 빌드한 custom package 방식 중 하나를 쓴다.
Isaac 프로세스에 domain·RMW·DDS 파일 경로를 전달하고 실제 읽힌 설정을 확인한다.
`~/.bashrc`에 값이 있다는 사실만으로 GUI·서비스·컨테이너의 환경 적용을 보장할 수 없다.

`sim/outputs/`는 추적하지 않는 로컬 산출물 자리다.
공유할 실측은 [evidence](../evidence/README.md)의 원본 보존·manifest·리뷰 흐름을 따른다.

공식 자료 확인일: **2026-09-15**(씬 로드), **2026-09-17**(0단계 `/clock`). 마스터에서의 실행 검증은 아직 없다.
