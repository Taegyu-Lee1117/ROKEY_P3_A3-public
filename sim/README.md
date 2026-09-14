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

먼저 워크스페이스를 빌드하고 source 한다. 씬이
[`rokey_p3_description`](../src/rokey_p3_description/README.md) 패키지의 share 에
설치되어 있어야 스크립트가 찾을 수 있다.

```bash
cd ~/Dev/ROKEY_P3_A3
colcon build --packages-select rokey_p3_description
source install/setup.bash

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

## 씬 경로를 찾는 법

ROS 2 노드라면 `get_package_share_directory()` 를 쓰면 된다.
하지만 이 스크립트들은 Isaac Sim 의 Python 으로 도는데, 그 인터프리터에는
`ament_index_python` 이 없을 수 있다. 대신 `source` 가 설정해 둔
`AMENT_PREFIX_PATH` 를 직접 읽는다 — 표준 라이브러리만 쓰므로 어느 런타임에서도 동작한다.

```python
import os
from pathlib import Path

def share(pkg: str) -> Path:
    """source 된 워크스페이스에서 패키지의 share 디렉토리를 찾는다."""
    for prefix in os.environ.get("AMENT_PREFIX_PATH", "").split(os.pathsep):
        candidate = Path(prefix) / "share" / pkg
        if candidate.is_dir():
            return candidate
    raise RuntimeError(
        f"{pkg} 의 share 를 찾지 못했다. "
        "colcon build 후 install/setup.bash 를 source 했는지 확인할 것."
    )

stage = share("rokey_p3_description") / "stages" / "my_first_scene.usd"
```

소스 트리의 경로(`src/rokey_p3_description/stages/...`)를 직접 쓰지 않는다.
그 경로는 각자 클론 위치에 따라 다르고, 설치본과 어긋나면 고친 씬이 아니라
옛 씬이 열린다.

`sim/outputs/` 는 실행 산출물 자리이며 추적하지 않는다.
