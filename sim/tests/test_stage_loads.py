"""L3 — 씬이 헤드리스로 열리고 물리 스텝이 도는지 확인한다.

시나리오 테스트의 최소 골격이다. 로봇과 작업 시나리오가 들어오면
이 파일을 본떠 시나리오별 파일을 추가한다 (파일당 시나리오 하나).

실행:
    ./python.sh <저장소>/sim/tests/test_stage_loads.py
    ./python.sh -m pytest <저장소>/sim/tests/
"""

import os
from pathlib import Path

# SimulationApp 은 다른 omni/pxr/isaacsim 모듈보다 먼저 만들어야 한다.
# Omniverse 는 런타임에 플러그인을 올리므로 툴킷이 뜨기 전에는 그 모듈들이 없다.
from isaacsim import SimulationApp

STEPS = 120  # 물리 스텝 수. 기본 60 Hz 기준 약 2초

simulation_app = SimulationApp({"headless": True})

import omni.usd  # noqa: E402  — SimulationApp 이후여야 한다


def share(pkg: str) -> Path:
    """source 된 워크스페이스에서 패키지의 share 디렉토리를 찾는다.

    Isaac 의 Python 에는 ament_index_python 이 없을 수 있어 표준 라이브러리만 쓴다.
    """
    for prefix in os.environ.get("AMENT_PREFIX_PATH", "").split(os.pathsep):
        candidate = Path(prefix) / "share" / pkg
        if candidate.is_dir():
            return candidate
    raise RuntimeError(
        f"{pkg} 의 share 를 찾지 못했다. "
        "colcon build 후 install/setup.bash 를 source 했는지 확인할 것."
    )


def test_stage_loads_and_steps():
    stage_path = share("rokey_p3_description") / "stages" / "my_first_scene.usd"
    assert stage_path.is_file(), f"씬이 없다: {stage_path}"

    context = omni.usd.get_context()
    opened, error = context.open_stage(str(stage_path))
    assert opened, f"씬을 열지 못했다: {error}"

    stage = context.get_stage()
    assert stage is not None, "스테이지가 비어 있다"

    prims = [p.GetPath().pathString for p in stage.Traverse()]
    assert prims, "스테이지에 prim 이 하나도 없다"

    for _ in range(STEPS):
        simulation_app.update()

    assert simulation_app.is_running(), f"{STEPS} 스텝 중 시뮬레이터가 죽었다"


if __name__ == "__main__":
    try:
        test_stage_loads_and_steps()
        print("PASS: 씬이 열리고 물리가 돌았다")
    finally:
        simulation_app.close()
