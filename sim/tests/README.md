# sim/tests — L3 시스템 테스트

Isaac Sim 을 **헤드리스**로 띄워 시나리오가 실제로 도는지 확인한다.
V-Model 의 시스템 테스트 계층이다 — [개발 프로세스](../../docs/process/development-process.md) 참고.

## CI 에서 돌지 않는다

GPU 가 필요하고 그 GPU 는 폐쇄망 안의 공용 실습 PC 에 있다.
**각자 로컬에서 돌리고 결과를 PR 본문에 적는다.**

## 실행

워크스페이스를 먼저 빌드하고 source 해야 씬을 찾을 수 있다.

```bash
cd ~/Dev/cobot3_ws/ROKEY_P3_A3
colcon build --packages-select rokey_p3_description
source install/setup.bash

# Isaac Sim 설치 경로에서
./python.sh ~/Dev/cobot3_ws/ROKEY_P3_A3/sim/tests/test_stage_loads.py
```

`pytest` 로 돌리려면 Isaac 의 Python 에 pytest 가 있어야 한다.

```bash
./python.sh -m pytest ~/Dev/cobot3_ws/ROKEY_P3_A3/sim/tests/
```

## 주의: import 순서

`SimulationApp` 을 만들기 **전에** `omni` / `pxr` / `isaacsim` 하위 모듈을 import 하면 안 된다.
Omniverse 는 런타임에 플러그인을 올리기 때문에, 툴킷이 뜨기 전에는 그 모듈들이 존재하지 않는다.

```python
from isaacsim import SimulationApp
simulation_app = SimulationApp({"headless": True})

# 나머지 import 는 전부 이 아래
from isaacsim.core.api import World
```

`pytest` 는 수집 단계에서 모듈 최상단을 실행하므로, 이 파일들은 최상단에서 앱을 띄운다.
그래서 한 파일에 하나의 시나리오만 둔다.

## 테스트를 추가할 때

1. [`docs/policy/metrics.md`](../../docs/policy/metrics.md) 에 **합격선을 먼저 적는다.**
2. 판정은 숫자로 한다 — "잘 동작함" 이 아니라 "20회 중 19회, 평균 4.1 s".
3. 실패한 경우도 기록한다. 평가 기준이 「한계를 분석했다」 까지 요구한다.
