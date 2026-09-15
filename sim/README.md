# sim — Isaac Sim 실행 코드

Isaac Sim 전용 Python으로 실행할 코드와 GPU 현장에서 수행하는 검사를 둔다.
현재 포함된 실행 코드는 [씬 로드 smoke 검사](tests/README.md)다.
ROS Bridge·물리 제어·시나리오 실행기는 아직 이 디렉토리에 구현되지 않았다.

```text
sim/
├── tests/          # 현재: 씬 로드 smoke 검사
└── standalone/     # 향후: 시뮬레이터 실행 스크립트; 필요할 때 생성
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

## 향후 ROS Bridge 실행기

Bridge를 추가할 때는 [NVIDIA 5.1 ROS 설치 안내](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/install_ros.html)의
내부 Jazzy 라이브러리 방식 또는 Python 3.11로 빌드한 custom package 방식을 선택한다.
Isaac 프로세스에 domain·RMW·DDS 파일 경로를 전달하고 실제 읽힌 설정을 확인한다.
`~/.bashrc`에 값이 있다는 사실만으로 GUI·서비스·컨테이너의 환경 적용을 보장할 수 없다.

`SimulationApp`을 만든 뒤 필요한 확장을 켜는 코드는 다음과 같은 순서를 따른다.
이 예시만으로 Bridge 통신이나 물리 스텝이 검증되는 것은 아니다.

```python
from isaacsim import SimulationApp
simulation_app = SimulationApp({"headless": True})

from isaacsim.core.utils.extensions import enable_extension
enable_extension("isaacsim.ros2.bridge")
# 실행기에서 정상 초기화·통신 확인과 종료 처리를 구현한다.
simulation_app.close()
```

`sim/outputs/`는 추적하지 않는 로컬 산출물 자리다.
공유할 실측은 [evidence](../evidence/README.md)의 원본 보존·manifest·리뷰 흐름을 따른다.

공식 자료 확인일: **2026-09-15**. 이 PR에서 Isaac/GPU 실행 검증은 하지 않았다.
