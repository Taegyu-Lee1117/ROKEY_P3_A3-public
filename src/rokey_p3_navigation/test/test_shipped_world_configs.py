"""저장소에 든 월드 설정 파일을 **주행의 로더로 직접** 읽는다. ROS 없이 돈다.

`zones.emptyworld.yaml`·`routes.emptyworld.yaml` 은 시뮬의 `layout.py` 에서 자동 생성된다.
`sim/tests/` 가 지키는 것은 "파일이 layout.py 와 같은가" 다. **파일을 우리 로더가 받아들이는가는
아무도 안 본다.** 두 벌로 갈라진 자리다(#435): 예컨대 `sim/tests/test_full_loop_layout.py` 는
zone ID 규칙을 `zones.py` 의 정규식과 "같은 뜻" 으로 다시 적어 두었다.

어긋나면 증상은 조용하다. fleet 은 뜰 때 zones 를 못 읽으면 `zones=없음` 으로 뜨고
**모든 GoToZone 을 거부**한다(한 바퀴가 ② 에서 끊긴다). routes 를 못 읽으면 경유점 없이
곧장 가서 고정물을 스친다. 둘 다 L3 에 가서야 보인다.

그래서 값이 아니라 **우리 쪽 계약**만 본다. 좌표가 맞는지는 시뮬 시험이 본다.
"""

import pathlib

import pytest

from rokey_p3_navigation.routes import RoutesError, load_routes, waypoints
from rokey_p3_navigation.topology import is_terminal
from rokey_p3_navigation.zones import ZonesError, load_zones

CONFIG = pathlib.Path(__file__).resolve().parents[2] / 'rokey_p3_description' / 'config'

#: (zones 파일, routes 파일). routes 가 없는 월드는 `None` — 그때는 곧장 간다.
WORLDS = (
    pytest.param('zones.yaml', None, id='simworld'),
    pytest.param('zones.emptyworld.yaml', 'routes.emptyworld.yaml', id='emptyworld'),
)


def _zones(name):
    path = CONFIG / name
    if not path.is_file():
        pytest.skip(f'{path} 가 없다')
    try:
        return load_zones(path)
    except (OSError, ZonesError) as exc:
        pytest.fail(f'{name} 을 주행 로더가 못 읽는다 — fleet 이 모든 GoToZone 을 거부한다: {exc}')


@pytest.mark.parametrize(('zones_name', 'routes_name'), WORLDS)
def test_the_shipped_zones_load(zones_name, routes_name):
    zones = _zones(zones_name)
    assert zones.zones, f'{zones_name} 에 zone 이 하나도 없다'


def test_emptyworld_tolerances_are_positive():
    """공차 0 이면 fleet 이 arrived 를 영원히 내지 않는다. 로더는 WARN 만 내고 통과시킨다.

    **심월드 `zones.yaml` 은 여기서 빼 둔다.** 그 파일은 아직 전부 0 인 자리표이고(좌표 미측정),
    그 상태를 보는 것은 `readiness` 노드의 일이다. 한 바퀴를 실제로 도는 것은 빈월드 쪽이다.
    """
    for zone in _zones('zones.emptyworld.yaml').zones.values():
        assert zone.tol_xy > 0.0, f'{zone.zone_id} 의 tol_xy 가 0 이다'
        assert zone.tol_yaw > 0.0, f'{zone.zone_id} 의 tol_yaw 가 0 이다'


def test_emptyworld_has_the_dock_zone():
    # `dock_origin_tf` 가 이 zone 하나로 map -> odom 을 낸다. 없으면 TF 가 아예 안 나온다.
    assert 'dock_1' in _zones('zones.emptyworld.yaml').zones


@pytest.mark.parametrize(('zones_name', 'routes_name'), WORLDS)
def test_the_shipped_routes_load_against_the_same_zones(zones_name, routes_name):
    if routes_name is None:
        pytest.skip(f'{zones_name} 에는 routes 파일이 없다 — 곧장 간다')
    zones = _zones(zones_name)
    path = CONFIG / routes_name
    if not path.is_file():
        pytest.skip(f'{path} 가 없다')
    try:
        routes = load_routes(path, zones)
    except (OSError, RoutesError) as exc:
        pytest.fail(f'{routes_name} 을 주행 로더가 못 읽는다 — 경유점 없이 곧장 간다: {exc}')
    assert routes.pairs, f'{routes_name} 에 쌍이 하나도 없다'


def test_emptyworld_route_ends_are_terminal_zones():
    # fleet 은 경유 전용 zone(door_xN·cp_x)을 목표로 받지 않는다(#285). 경로의 양 끝은 종단이어야 한다.
    zones = _zones('zones.emptyworld.yaml')
    path = CONFIG / 'routes.emptyworld.yaml'
    if not path.is_file():
        pytest.skip(f'{path} 가 없다')
    for source, target in load_routes(path, zones).pairs:
        assert is_terminal(source), f'{source} 는 경유 전용이라 목표가 될 수 없다'
        assert is_terminal(target), f'{target} 는 경유 전용이라 목표가 될 수 없다'


def test_emptyworld_has_a_route_out_of_the_dock():
    # 리셋 뒤 fleet 의 `_here` 는 도크다. 그 쌍이 없으면 첫 이동이 곧장 직선이 된다.
    zones = _zones('zones.emptyworld.yaml')
    path = CONFIG / 'routes.emptyworld.yaml'
    if not path.is_file():
        pytest.skip(f'{path} 가 없다')
    routes = load_routes(path, zones)
    assert ('dock_1', 'load') in routes.pairs, 'dock_1 → load 쌍이 없다'
    # 빈 목록은 "곧장 가도 된다고 따져 봤다" 는 뜻이다. 그것까지 막지는 않는다.
    assert waypoints(routes, 'dock_1', 'load') is not None
