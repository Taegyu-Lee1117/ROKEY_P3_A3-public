# sim

Isaac Sim standalone 스크립트를 둔다. 씬을 열고, 물리 스텝을 돌리고,
ROS 2 브릿지를 켜는 코드가 여기 있다.

```text
sim/
└── standalone/     # ./python.sh 로 실행하는 스크립트
```

## 왜 `src/` 와 분리하는가

**런타임이 다르다.** 이 스크립트들은 시스템 Python 이 아니라 Isaac Sim 이 들고 있는
`python.sh` 로 실행된다. `isaacsim`, `omni` 모듈은 그 런타임 밖에서는 import 자체가
되지 않아서, `src/` 에 섞어 두면 나중에 `pytest` 가 수집하다 죽고 colcon 빌드도
불필요하게 얽힌다.

Isaac Sim 공식 저장소도 같은 이유로 standalone 예제를 별도 디렉토리에 둔다.

## 실행

```bash
# Isaac Sim 설치 경로에서
./python.sh ~/Dev/ROKEY_P3_A3/sim/standalone/<스크립트>.py
```

ROS 2 브릿지를 쓰는 스크립트는 **실행 전 터미널에서 ROS 2 를 source 해야 한다.**
스크립트 안에서는 확장을 켠다.

```python
from isaacsim.core.utils.extensions import enable_extension
enable_extension("isaacsim.ros2.bridge")
```

`~/.bashrc` 에 넣어 둔 `ROS_DOMAIN_ID` 와 `FASTRTPS_DEFAULT_PROFILES_FILE` 이
이 프로세스에도 그대로 적용된다. 즉 Isaac Sim 이 발행하는 토픽도
[유선 폐쇄망 설정](../docs/network/ros2-wired-network-setup.md)을 따른다 —
다른 PC 에서 토픽이 안 보이면 그 문서의 진단 순서를 먼저 밟는다.

## 씬 경로

씬은 [`assets/stages/`](../assets/README.md) 에 있다. 스크립트에서 열 때는
저장소 루트 기준 상대 경로로 잡아, 각자 클론 위치가 달라도 동작하게 한다.

```python
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
stage = REPO / "assets" / "stages" / "my_first_scene.usd"
```

`sim/outputs/` 는 실행 산출물 자리이며 추적하지 않는다.
