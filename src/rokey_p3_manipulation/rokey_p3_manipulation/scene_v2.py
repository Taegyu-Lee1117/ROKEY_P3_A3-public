"""조제실 장면 v2 의 재고·기하 읽기와 한 번의 보충 계획. ROS 도 Isaac 도 import 하지 않는다.

스테이지(Simu 9/18)가 `/m0609/shelf/inventory`(std_msgs/String JSON, reliable + transient_local)로 칸·수납·장애물을
알린다. 치수는 전부 거기서 읽는다(세준 실제 USD 로 옮기면 바뀐다). 이 모듈은 그 JSON 을 `Scene` 으로 바꾸고,
item 하나를 넣는 계획(레일 3축 + 팔 관절 단계)을 만든다.

잡기는 모두 **앞 접근**이다: 공구 +z = 월드 +y(선반 안쪽), 공구 +x = 월드 +x(손가락이 x 로 닫힌다).
- 위에서 잡은 모듈은 +y 구멍에 밀어 넣을 수 없다. 닫힌 손가락 폭(±0.053)이 구멍(±0.04)보다 넓어 앞면에 닿는다.
  앞에서 뒤쪽 절반을 잡으면 손가락이 구멍 밖에 남는다(Simu 권고).
- 원통은 윗부분을 앞에서 잡는다. 수납통에 중심이 테두리 아래로 들어가도 손가락은 테두리 위에 있다.
- 약통을 쥔 채 공구 자세를 바꾸지 않는다(잡은 뒤에는 약통이 link_6 에 붙는다).

순서(레일은 팔이 접힌 자세일 때만 움직인다):
  홈 → 레일(칸 앞) → 칸 앞 → 파지 → 들기 → 빼기 → 접힘(fold) → 레일(수납 앞) → 수납 앞 → 넣기 → 놓기 → 물러나기
  → (노드 복귀: 접힌 자세면 레일 홈 → 팔 홈)
"""

import json
import math
from collections import namedtuple

from rokey_p3_manipulation import clearance as C
from rokey_p3_manipulation import m0609_kinematics as kin
from rokey_p3_manipulation import pick_plan as P
from rokey_p3_manipulation import refill_sequence as seq

#: 공구 +z = 월드 +y, 공구 +x = 월드 +x(x 축 −90° 회전). xyzw.
FRONT = (-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5))

CellV2 = namedtuple('CellV2', ('cell_id', 'kind', 'item_id', 'present', 'access', 'center', 'size'))
Target = namedtuple('TargetV2', ('kind', 'point', 'axis', 'data'))
Scene = namedtuple('Scene', ('cells', 'targets', 'obstacles', 'items', 'rail_names', 'rail_limits', 'base_origin'))
#: 계획 매개변수. 거리 m, 각 rad. 기본값은 v2 첫판(Simu 9/18 임시 치수)에 맞춘 우리 선택값이다.
#: 레일 후보는 목표 기준 상대값 (뒤 back, 옆 side, 높이 차 dz) 다: 베이스 = 목표 − 공구 방향 × back + 옆 방향 × side,
#: 베이스 z = 목표 z − dz. 좌표를 하드코딩하지 않는다. 한계 밖이면 한계로 자른다.
Params = namedtuple('Params', (
    'approach',        # 칸·수납 앞에서 기다리는 거리(공구 방향 반대쪽으로)
    'lift',            # 파지 뒤 들어 올리는 높이
    'cylinder_grip',   # 원통: 윗면에서 이만큼 아래를 잡는다
    'module_grip',     # 모듈: 중심에서 이만큼 앞(−y)을 잡는다(뒤쪽 절반)
    'round_sink',      # 원형: 약통 중심이 테두리 아래로 이만큼 들어간 곳에서 놓는다
    'module_push',     # 모듈: 약통 중심이 앞면을 이만큼 넘은 곳에서 놓는다
    'hover',           # 수납 위·앞에서 테두리·앞면과 띄우는 여유
    'retreat',         # 놓은 뒤 공구 반대 방향으로 물러나는 거리
    'min_clearance',   # 팔·그리퍼 여유가 이보다 작으면 그 칸을 건너뛴다
    'canister_min',    # 잡은 약통의 여유 기준(수납에 들어가며 벽과 1 cm 안쪽이 정상이라 따로 둔다)
    'round_yaws',      # 원형 수납에 넣을 때 시험할 공구 yaw(월드 z 축, 0 = 공구가 +y). 세운 원통은 yaw 에 무관
    'rail_pick',       # 선반 칸 레일 후보 [(back, side, dz)]
    'rail_round',      # 원형 수납 레일 후보
    'rail_module',     # 모듈 구멍 레일 후보
))
#: cylinder_grip 0.02·round_sink 0.01: 손가락(공구 y 반폭 0.015)이 수납통 테두리보다 1.5 cm 위에 남는다
#: (9/18 계산: 0.03·0.02 면 손가락이 테두리에 닿았다). module_grip 0.04: 놓을 때 손가락 끝이 앞면 2 cm 밖이다.
DEFAULT_PARAMS = Params(approach=0.20, lift=0.03, cylinder_grip=0.02, module_grip=0.04, round_sink=0.01,
                        module_push=0.02, hover=0.04, retreat=0.12, min_clearance=0.01, canister_min=0.0,
                        round_yaws=(-math.pi / 4, -math.pi / 2),
                        rail_pick=((0.5, 0.0, -0.5), (0.8, -0.15, 0.1), (0.5, 0.15, -0.2), (0.7, 0.15, 0.3)),
                        rail_round=((0.8, -0.15, 0.0), (0.8, 0.15, 0.0)),
                        rail_module=((0.5, 0.15, -0.1), (0.4, 0.0, -0.5)))
#: 레일 후보·yaw 는 9/18 오프라인 탐색(Simu c16920d 장면, 뒤 0.4-0.8 × 옆 ±0.15 × 높이 차 −0.5..0.3,
#: yaw 0·±45°·−90°)에서 여유가 큰 것을 몇 개만 골랐다. goal 마다 모두 시험하므로 후보가 늘면 계획 시간이 는다.


class SceneError(ValueError):
    """재고 JSON 이 모자라거나 틀렸다."""


def _vec(values, size, where):
    try:
        out = tuple(float(v) for v in values)
    except (TypeError, ValueError) as error:
        raise SceneError(f'{where}: 숫자 {size}개가 아니다') from error
    if len(out) != size:
        raise SceneError(f'{where}: 숫자 {size}개가 아니다({len(out)})')
    return out


def parse_inventory(text, rail_names=('rail_x', 'rail_y', 'rail_z'),
                    rail_limits=((-1.2, 1.2), (-0.10, 0.33), (0.0, 0.40)), base_origin=(0.0, 0.30, 0.60)):
    """재고 JSON 문자열 → Scene. JSON 에 `rail`·`items` 가 있으면 그것을 쓰고, 없으면 인자(노드 파라미터)를 쓴다."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise SceneError(f'JSON 이 아니다: {error}') from error
    if data.get('scene') != 'v2':
        raise SceneError(f"scene 이 v2 가 아니다({data.get('scene')!r})")
    rail = data.get('rail') or {}
    names = tuple(rail.get('names', rail_names))
    limits = tuple(_vec(pair, 2, 'rail.limits') for pair in rail.get('limits', rail_limits))
    origin = _vec(rail.get('origin', base_origin), 3, 'rail.origin')
    if len(names) != 3 or len(limits) != 3:
        raise SceneError('레일은 3축이다(rail_x, rail_y, rail_z)')
    items = {str(k): str(v) for k, v in (data.get('items') or {}).items()}
    cells = []
    for raw in data.get('cells', ()):
        where = f"cells[{raw.get('cell')}]"
        kind = str(raw.get('type', ''))
        size = raw.get('size') or {}
        if kind == 'cylinder':
            dims = (float(size['diameter']), float(size['diameter']), float(size['height']))
        else:
            dims = (float(size['x']), float(size['y']), float(size['z']))
        item = str(raw.get('item', ''))
        if item and item not in items:
            items[item] = kind
        cells.append(CellV2(str(raw['cell']), kind, item, bool(raw.get('present', False)), str(raw.get('access', '')),
                            _vec(raw['pose']['xyz'], 3, where), dims))
    targets = {}
    for name, raw in (data.get('targets') or {}).items():
        if name == 'round':
            targets['cylinder'] = Target('round', _vec(raw['center'], 3, 'targets.round.center'),
                                         _vec(raw['axis'], 3, 'targets.round.axis'), dict(raw))
        elif name == 'module':
            targets['module'] = Target('module', _vec(raw['entry_center'], 3, 'targets.module.entry_center'),
                                       _vec(raw['axis'], 3, 'targets.module.axis'), dict(raw))
    obstacles = tuple(C.Box(str(o['name']), _vec(o['center'], 3, o['name']), _vec(o['size'], 3, o['name']))
                      for o in data.get('obstacles', ()))
    if not cells or not targets:
        raise SceneError('칸이나 수납 위치가 없다')
    return Scene(tuple(cells), targets, obstacles, items, names, limits, origin)


def kind_of(scene, item_id):
    """item → 약통 종류. items 표에 없으면 None."""
    return scene.items.get(item_id)


def tool_quat(yaw):
    """앞 접근 자세를 월드 z 축으로 yaw 만큼 돌린 쿼터니언(xyzw). 공구 +z 는 수평이다."""
    return kin.quat_mul(kin.axis_angle((0.0, 0.0, 1.0), yaw), FRONT)


def tool_direction(yaw):
    """공구 +z(접근 방향)의 월드 벡터. yaw 0 이면 +y."""
    return kin.rotate(tool_quat(yaw), (0.0, 0.0, 1.0))


def _along(point, direction, distance):
    return tuple(p + d * distance for p, d in zip(point, direction, strict=True))


def pick_points(cell, params):
    """칸에서 잡기까지의 TCP 월드 점(앞 접근, yaw 0). (phase, 점) 목록과 잡는 점."""
    x, y, z = cell.center
    if cell.kind == 'cylinder':
        grip = (x, y, z + cell.size[2] / 2.0 - params.cylinder_grip)
    else:
        grip = (x, y - params.module_grip, z)
    front = (grip[0], grip[1] - params.approach, grip[2])
    lifted = (grip[0], grip[1], grip[2] + params.lift)
    out = (front[0], front[1], lifted[2])
    return [('shelf_front', front), ('grasp_pose', grip), ('lift', lifted), ('pull_out', out)], grip


def place_points(cell, target, grip, params, yaw=0.0):
    """수납까지의 TCP 월드 점. grip 은 잡은 점(약통 중심 → TCP 차를 그대로 쓴다). 모듈은 yaw 0 만 된다.

    반환: [(phase, 점)], 물러난 점. 원형은 수납 위로 와서 수직으로 넣고, 모듈은 구멍 앞에서 +y 로 민다.
    """
    offset = tuple(g - c for g, c in zip(grip, cell.center, strict=True))       # 약통 중심 → TCP
    direction = tool_direction(yaw)
    if target.kind == 'round':
        rim = target.point                               # 테두리 높이의 중심
        release = tuple(c + o for c, o in zip((rim[0], rim[1], rim[2] - params.round_sink), offset, strict=True))
        above = (release[0], release[1], rim[2] + cell.size[2] / 2.0 + offset[2] + params.hover)
        front = _along(above, direction, -params.approach)
        back = _along(above, direction, -params.retreat)
        return [('inlet_front', front), ('above_inlet', above), ('insert', release)], back
    entry = target.point                                 # 구멍 입구 중심(앞면)
    release = tuple(c + o for c, o in zip((entry[0], entry[1] + params.module_push, entry[2]), offset,
                                          strict=True))
    front = (release[0], entry[1] - cell.size[1] / 2.0 - params.hover + offset[1], release[2])
    back = (release[0], release[1] - params.retreat, release[2])
    return [('inlet_front', front), ('insert', release)], back


#: 레일 목표를 한계에서 이만큼 안쪽으로 둔다. 9/17: 한계에 둔 목표(rail_y 0.30)가 0.28 에서 멈춰 시한 초과가 났다
#: (layout.py limit_margin 과 같은 값).
RAIL_LIMIT_MARGIN = 0.02


def rail_for(point, candidate, yaw, scene):
    """목표 점·레일 후보(back, side, dz)·공구 yaw → 한계 안쪽(RAIL_LIMIT_MARGIN)의 (rail_x, rail_y, rail_z)."""
    back, side, dz = candidate
    direction = tool_direction(yaw)
    lateral = (direction[1], -direction[0], 0.0)          # 공구 방향의 오른쪽(수평)
    base = tuple(p - d * back + s * side for p, d, s in zip(point, direction, lateral, strict=True))
    wanted = (base[0] - scene.base_origin[0], base[1] - scene.base_origin[1], point[2] - dz - scene.base_origin[2])
    return tuple(min(max(v, lo + RAIL_LIMIT_MARGIN), hi - RAIL_LIMIT_MARGIN)
                 for v, (lo, hi) in zip(wanted, scene.rail_limits, strict=True))


def to_base(point, rail, scene):
    base = C.base_position(rail, scene.base_origin)
    return tuple(p - b for p, b in zip(point, base, strict=True))


#: 잡은 약통을 재지 않을 자기 수납의 장애물 이름 머리. 수납통 벽은 회전 조각의 축 정렬 bbox 라(Simu) 안쪽 원을
#: 파고든다. 약통이 들어가는 것은 치수(`fits`)로 따로 본다. 팔·그리퍼는 이 박스도 모두 잰다.
OWN_TARGET_PREFIXES = {'round': ('RoundBin',), 'module': ('DispenserFront',)}


def fits(cell, target, margin=0.0):
    """약통이 수납에 들어가는 치수인가. round: 지름 < 안지름, module: 단면(x, z) < 구멍 열림."""
    if target.kind == 'round':
        return cell.size[0] + 2 * margin < float(target.data['inner_diameter'])
    opening = target.data['opening']
    return cell.size[0] + 2 * margin < float(opening['x']) and cell.size[2] + 2 * margin < float(opening['z'])


def plan_leg(model, points, rail, scene, link_boxes, tcp_offset, seeds, params, carrying, fold, yaw=0.0,
             joint_step=0.03, own_target=None):
    """한 레일 위치에서 점 목록을 푼다. 관절 경로(접힌 자세 → 점들 → 접힌 자세)의 여유가 가장 큰 해(Selection).

    잡은 약통은 기준이 따로다(`canister_min`). 비교를 한 숫자로 하려고 약통 여유에 두 기준의 차를 더한다.
    """
    orientation = tool_quat(yaw)
    targets = [P.Target(phase, rail, kin.Pose(to_base(p, rail, scene), orientation)) for phase, p in points]

    def clearance_of(path):
        # 접힌 자세 → 점들 → 접힌 자세. 구간 끝에 접힌 자세로 돌아가 레일을 옮긴다.
        route = [tuple(fold)] + list(path) + [tuple(fold)]
        full = [route[0]]
        for a, b in zip(route, route[1:], strict=False):
            full += seq.interpolate(a, b, joint_step)
        samples = [('x', j, rail, carrying) for j in full]
        arm = [b for b in link_boxes if b.link != 'canister']
        hits = C.clearance_table(samples, arm, tcp_offset, scene.obstacles)
        if carrying:
            skip = OWN_TARGET_PREFIXES.get(own_target, ())
            boxes = [o for o in scene.obstacles if not o.name.startswith(skip)]
            hits += C.clearance_table(samples, [b for b in link_boxes if b.link == 'canister'], tcp_offset, boxes)
        shift = params.min_clearance - params.canister_min
        worst = min(hits, key=lambda h: h.distance + (shift if h.link == 'canister' else 0.0))
        value = worst.distance + (shift if worst.link == 'canister' else 0.0)
        return value, f'{worst.link}-{worst.box} {worst.distance:.3f} z {worst.point[2]:.2f}'

    return P.select(model, targets, seeds, clearance_of, params.min_clearance)


def plan_refill(model, scene, cell, link_boxes, tcp_offset, seeds, params, fold):
    """칸 하나 → (Step 목록, 설명, 최소 여유 m). 못 풀면 (None, 이유, None).

    fold 는 레일을 움직여도 되는 접힌 자세(보통 홈)다. 각 구간 끝에 fold 로 돌아와 레일을 옮긴다.
    레일 후보를 차례로 시험해 여유가 가장 큰 것을 쓴다.
    """
    target = scene.targets.get(cell.kind)
    if target is None:
        return None, f'{cell.kind} 수납 위치가 없다', None
    if not fits(cell, target):
        return None, f'{cell.cell_id}: 약통 치수 {cell.size} 가 {target.kind} 수납에 안 들어간다', None
    pick, grip = pick_points(cell, params)
    legs = []
    tried = 0
    best = None
    for candidate in params.rail_pick:
        rail = rail_for(grip, candidate, 0.0, scene)
        tried += 1
        selection = plan_leg(model, pick, rail, scene, link_boxes, tcp_offset, seeds, params, False, fold)
        if selection.candidate and (best is None or selection.candidate.clearance > best[1].clearance):
            best = (rail, selection.candidate, pick)
    if best is None:
        return None, f'{cell.cell_id}: 잡기 — 레일 후보 {tried}곳에서 풀리지 않거나 여유 부족', None
    legs.append(best)
    best = None
    tried = 0
    yaws = params.round_yaws if target.kind == 'round' else (0.0,)
    candidates = params.rail_round if target.kind == 'round' else params.rail_module
    for yaw in yaws:
        place, back = place_points(cell, target, grip, params, yaw)
        points = place + [('retreat', back)]
        for candidate in candidates:
            rail = rail_for(place[-1][1], candidate, yaw, scene)
            tried += 1
            selection = plan_leg(model, points, rail, scene, link_boxes, tcp_offset, seeds, params, True, fold, yaw,
                                 own_target=target.kind)
            if selection.candidate and (best is None or selection.candidate.clearance > best[1].clearance):
                best = (rail, selection.candidate, points)
    if best is None:
        return None, f'{cell.cell_id}: 넣기({target.kind}) — 후보 {tried}곳에서 풀리지 않거나 여유 부족', None
    legs.append(best)
    (pick_rail, pick_sol, pick_pts), (place_rail, place_sol, place_pts) = legs
    steps = [seq.Step('rail_to_shelf', None, None, pick_rail)]
    steps += [seq.Step(phase, joints, None) for (phase, _), joints in zip(pick_pts[:2], pick_sol.joints[:2],
                                                                          strict=True)]
    steps.append(seq.Step('grasp', None, seq.GRIP_CLOSE))
    steps += [seq.Step(phase, joints, None) for (phase, _), joints in zip(pick_pts[2:], pick_sol.joints[2:],
                                                                          strict=True)]
    steps.append(seq.Step('fold', tuple(fold), None))
    steps.append(seq.Step('rail_to_inlet', None, None, place_rail))
    place_named = place_pts[:-1]
    steps += [seq.Step(phase, joints, None) for (phase, _), joints in zip(place_named, place_sol.joints[:-1],
                                                                          strict=True)]
    steps.append(seq.Step('release', None, seq.GRIP_OPEN))
    steps.append(seq.Step('retreat', place_sol.joints[-1], None))
    steps.append(seq.Step('fold_back', tuple(fold), None))
    clearance = min(pick_sol.clearance, place_sol.clearance)
    return steps, f'여유 {clearance:.3f} m (잡기 {pick_sol.worst}, 넣기 {place_sol.worst})', clearance


def scene_signature(scene):
    """계획에 영향을 주는 장면 부분(장애물·수납·레일). 칸의 있음/없음은 들어가지 않는다(재배치는 같은 자리다)."""
    return repr((scene.obstacles, sorted((k, v.kind, v.point, v.axis, sorted(v.data.items(), key=str))
                                          for k, v in scene.targets.items()),
                 scene.rail_names, scene.rail_limits, scene.base_origin))


def cell_key(cell):
    """칸 계획이 달라지는 칸 값(종류·중심·크기)."""
    return (cell.kind, cell.center, cell.size)


PlanEntry = namedtuple('PlanEntry', ('steps', 'why', 'clearance', 'seconds'))


class PlanCache:
    """칸별 계획 캐시. 장면(장애물·수납·레일)이 바뀌면 전부 버리고, 칸의 종류·중심·크기가 바뀌면 그 칸만 다시 푼다.

    스레드 잠금은 부르는 쪽이 한다. 못 푼 칸(steps None)도 이유와 함께 넣어 두어 다시 풀지 않는다.
    """

    def __init__(self):
        self._signature = None
        self._plans = {}

    def refresh(self, scene):
        """장면이 바뀌었으면 비운다. 비웠으면 True."""
        signature = scene_signature(scene)
        if signature == self._signature:
            return False
        self._signature = signature
        self._plans = {}
        return True

    def get(self, scene, cell):
        entry = self._plans.get(cell.cell_id)
        if entry is None or entry[0] != cell_key(cell) or scene_signature(scene) != self._signature:
            return None
        return entry[1]

    def put(self, scene, cell, entry):
        if scene_signature(scene) == self._signature:
            self._plans[cell.cell_id] = (cell_key(cell), entry)

    def missing(self, scene):
        return [c for c in scene.cells if self.get(scene, c) is None]

    def entries(self):
        return {cid: entry for cid, (_, entry) in self._plans.items()}


#: v2 REFILL_DONE.detail 의 필드(작전 9/18 결정, 백엔드 #176 이 같은 이름으로 읽는다). 바꾸면 작전·백엔드에 먼저 알린다.
DETAIL_FIELDS = ('item', 'slot', 'kind', 'cell', 'target', 'seed', 'draw', 'clearance')


def refill_done_detail(item, slot, kind, cell, target, seed, draw, clearance, lot=''):
    """장면 v2 의 REFILL_DONE.detail: compact JSON 한 줄. 계약 2.6절: detail 은 판정에 쓰지 않는 메모다.

    slot 은 'a'·'b', target 은 'round'·'module', clearance 는 계획의 최소 여유(m, 소수 넷째 자리). lot 은 있을 때만.
    ROS 없이 import 된다(백엔드 왕복 테스트용).
    """
    detail = {'item': str(item), 'slot': str(slot), 'kind': str(kind), 'cell': str(cell), 'target': str(target),
              'seed': int(seed), 'draw': int(draw), 'clearance': round(float(clearance), 4)}
    if lot:
        detail['lot'] = str(lot)
    return json.dumps(detail, ensure_ascii=False, separators=(',', ':'))
