"""병원 바닥 표시(시각 소품, 재범 9/24 "병원 데코"). Isaac 임포트는 늦게 한다.

물류 AMR 현장과 병원 복도에 실제로 있는 것 셋을 바닥에 칠한다.

- **유도선**: 조제실(적재) → 간호사실 파랑, 간호사실 → A 병동 초록, → B 병동 주황. 자리는
  `routes.hospital.yaml` 의 경로다 — 몸체 중심이 장애물에서 0.56 m 떨어지게 이미 계산된 선이라 바닥 위에 있다.
- **정차 칸**: 적재·도크 넷·간호사실·침상 열의 정차 자세에 몸체 크기 노란 테두리.
- **글자 판**: 칸마다 이름(`적재`, `도크 1`, `B1` …). 글자는 아틀라스 한 장(`sim/assets/decor/labels.png`).

제약(최적화 9/24 예산: rtf −0.02·기동 +3 s·VRAM +0.3 GB 이내)과 그 이유:

- **바닥에만 둔다.** RTX 라이다는 시각 메시도 본다. 스캔 높이(0.1–0.6 m)에 세운 소품은 이제 살아난 코스트맵
  장애물 층(#620)에 가짜 장애물로 찍힌다. 바닥에서 1.5 mm 안이면 스캔 평면(약 0.306 m)과 만날 수 없다.
- **두께 0 판을 들어 올린다.** 겹치는 표시끼리 깜빡이지 않게 선 1.0–1.2 mm, 칸 1.3 mm, 글자 1.4 mm.
- **물리 0.** 충돌·강체 API 가 없다. 한 번 세우고 매 틱 쓰지 않는다.
- **메시 둘, 재질 둘, 텍스처 한 장.** 색 띠 전부가 메시 하나(꼭짓점 색), 글자 판 전부가 메시 하나(아틀라스 UV).
  반투명·알파 없음.
- **조제실 워크셀 안에는 두지 않는다.** M0609 손 카메라 시야다(`PHARMACY_KEEP_OUT`).
- 글자 판 바탕은 **채도 높은 노랑**이다. 카메라 봉투 검출기는 "밝고 채도 낮은 덩어리" 를 찾는다 — 흰 판을
  깔면 봉투로 잡힐 수 있다.

Isaac 이 있어야 도는 부분(`build`)은 L3 미실행이다. 자리 계산은 순수 함수라 sim/tests 가 본다.
"""

import math
import re

#: 선·칸·글자를 바닥에서 들어 올리는 높이(m). 서로 다른 높이라 겹쳐도 깜빡이지 않는다.
LIFT_LINES = (0.0010, 0.0011, 0.0012)
LIFT_BAY = 0.0013
LIFT_LABEL = 0.0014
#: 선 폭(m). 병원 바닥 유도선 흔한 폭(5 cm).
LINE_WIDTH = 0.05
#: 모서리에서 선 폭이 부푸는 상한(미터 결합 배수). 예각에서 뾰족하게 튀지 않게 자른다.
MITER_LIMIT = 3.0
#: 정차 칸 테두리: 몸체 밖으로 띄우는 여유(m), 테두리 굵기(m).
BAY_MARGIN = 0.05
BAY_STROKE = 0.04
#: 글자 판 크기(m)와 칸 테두리에서 띄우는 틈(m). 아틀라스 칸 비율(4:1)과 같다.
LABEL_SIZE = (0.60, 0.15)
LABEL_GAP = 0.05

BLUE = (0.10, 0.35, 0.85)
GREEN = (0.10, 0.62, 0.30)
ORANGE = (0.95, 0.50, 0.08)
YELLOW = (0.98, 0.80, 0.10)

#: (이름, 경로 출발, 경로 도착, 색, 들어 올림). 경로는 routes.hospital.yaml 에서 읽는다.
GUIDE_LINES = (
    ("pharmacy", "load", "station_a", BLUE, LIFT_LINES[0]),
    ("ward_a", "station_a", "bed_a1", GREEN, LIFT_LINES[1]),
    ("ward_b", "station_a", "bed_b1", ORANGE, LIFT_LINES[2]),
)
#: 두 병동 선은 간호사실에서 한동안 같은 길로 나간다. 진행 방향 왼쪽(+)·오른쪽(−)으로 나란히 띄운다.
LINE_OFFSETS = {"pharmacy": 0.0, "ward_a": +0.06, "ward_b": -0.06}

#: 정차 칸과 그 글자. 글자는 아틀라스(`labels.json`)에 있어야 한다.
BAY_LABELS = {
    "load": "적재",
    "dock_1": "도크 1", "dock_2": "도크 2", "dock_3": "도크 3", "dock_4": "도크 4",
    "station_a": "간호사실",
    **{f"bed_a{i}": f"A{i}" for i in range(1, 5)},
    **{f"bed_b{i}": f"B{i}" for i in range(1, 7)},
}

#: 조제실 워크셀(M0609·선반·조제기)을 덮는 상자, 병원 좌표 (x0, y0, x1, y1). 약국 원점
#: `base_scene.HOSPITAL_ORIGIN_A` (0.25, 10.53) 에 layout_v2 의 선반(−1.15..−0.15, y 0.91)·레일 행정 2.8 m·
#: 투입구(0.9–1.15, 0.56–0.7)를 넉넉히 덮었다. 이 안에는 아무것도 두지 않는다.
PHARMACY_KEEP_OUT = (-2.0, 9.0, 3.5, 13.0)


_ROUTE_LINE = re.compile(r"^\s*-\s*\{from:\s*([A-Za-z0-9_]+),\s*to:\s*([A-Za-z0-9_]+),\s*waypoints:\s*\[(.*)\]\}\s*$")
_POINT = re.compile(r"\[\s*(-?[0-9.]+(?:e-?[0-9]+)?)\s*,\s*(-?[0-9.]+(?:e-?[0-9]+)?)\s*\]")


def parse_routes_text(text):
    """`routes.hospital.yaml`(생성물, 한 줄에 한 쌍) → [{from, to, waypoints}]. PyYAML 없이 읽는다.

    CI 의 Evidence 잡에는 PyYAML 이 없다(#669 런 35962201106, `import yaml` 에서 멈췄다). 파일은 생성기
    `hospital_nav.routes_yaml_text` 가 쓰는 모양 그대로라 그 모양만 읽는다. `routes:` 아래 다른 모양의 줄이 있으면
    ValueError — 조용히 건너뛰지 않는다.
    """
    out, inside = [], False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped == "routes:":
            inside = True
            continue
        if not inside:
            continue
        match = _ROUTE_LINE.match(line)
        if not match:
            raise ValueError(f"routes 줄을 못 읽었다: {line!r}")
        points = [[float(x), float(y)] for x, y in _POINT.findall(match.group(3))]
        out.append({"from": match.group(1), "to": match.group(2), "waypoints": points})
    return out


def full_route(routes, zones, start, end):
    """경로 파일의 중간 점 앞뒤로 출발·도착 자세를 붙인 (x, y) 목록. 길이 0 인 마디는 뺀다."""
    for route in routes:
        if route["from"] == start and route["to"] == end:
            points = [tuple(zones[start][:2])] + [tuple(p) for p in route["waypoints"]] + [tuple(zones[end][:2])]
            out = [points[0]]
            for point in points[1:]:
                if math.dist(point, out[-1]) > 1e-6:
                    out.append(point)
            return out
    raise KeyError(f"routes 에 {start} → {end} 가 없다")


def _normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    return -dy / length, dx / length          # 진행 방향 왼쪽


def offset_polyline(points, offset):
    """진행 방향 왼쪽으로 `offset` 만큼 옮긴 선. 모서리는 미터로 잇고 `MITER_LIMIT` 에서 자른다."""
    if offset == 0.0:
        return list(points)
    out = []
    for i, point in enumerate(points):
        normals = []
        if i > 0:
            normals.append(_normal(points[i - 1], point))
        if i + 1 < len(points):
            normals.append(_normal(point, points[i + 1]))
        nx = sum(n[0] for n in normals) / len(normals)
        ny = sum(n[1] for n in normals) / len(normals)
        length = math.hypot(nx, ny)
        if length < 1e-9:                     # 되돌아가는 모서리: 앞 마디 법선을 쓴다
            nx, ny, length = normals[0][0], normals[0][1], 1.0
        scale = min(MITER_LIMIT, 1.0 / length) / length
        out.append((point[0] + nx * scale * offset, point[1] + ny * scale * offset))
    return out


def strip(points, width, lift):
    """선 → 띠 메시 (점들, 면 꼭짓점 수, 면 꼭짓점 번호). 위에서 보면 반시계(법선 +z)."""
    half = width / 2.0
    left = offset_polyline(points, +half)
    right = offset_polyline(points, -half)
    vertices = []
    for l_pt, r_pt in zip(left, right, strict=True):
        vertices += [(r_pt[0], r_pt[1], lift), (l_pt[0], l_pt[1], lift)]
    counts, indices = [], []
    for i in range(len(points) - 1):
        r0, l0, r1, l1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        counts.append(4)
        indices += [r0, r1, l1, l0]
    return vertices, counts, indices


def _body_axes(yaw):
    return (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))


def bay_ring(pose, body_length, body_width, lift=LIFT_BAY):
    """정차 자세 둘레 테두리(네 변을 한 고리로). 몸체 밖으로 `BAY_MARGIN` 띄운다."""
    x, y, yaw = pose
    forward, left = _body_axes(yaw)
    half_l = body_length / 2.0 + BAY_MARGIN
    half_w = body_width / 2.0 + BAY_MARGIN

    def at(a, b):
        return (x + forward[0] * a + left[0] * b, y + forward[1] * a + left[1] * b, lift)

    outer = [at(+half_l + BAY_STROKE, +half_w + BAY_STROKE), at(-half_l - BAY_STROKE, +half_w + BAY_STROKE),
             at(-half_l - BAY_STROKE, -half_w - BAY_STROKE), at(+half_l + BAY_STROKE, -half_w - BAY_STROKE)]
    inner = [at(+half_l, +half_w), at(-half_l, +half_w), at(-half_l, -half_w), at(+half_l, -half_w)]
    vertices = outer + inner
    counts, indices = [], []
    for k in range(4):
        o0, o1, i0, i1 = k, (k + 1) % 4, 4 + k, 4 + (k + 1) % 4
        counts.append(4)
        # 고리를 반시계로 돌므로 바깥 k → 바깥 k+1 → 안 k+1 → 안 k 가 위에서 보면 반시계다(법선 +z).
        # 반대로 돌면 법선이 아래를 봐 한쪽 면만 그리는 판이 통째로 안 보인다(시험이 잡았다).
        indices += [o0, o1, i1, i0]
    return vertices, counts, indices


def label_centres(pose, body_length, body_width):
    """글자 판을 둘 후보 자리(앞, 뒤, 왼쪽, 오른쪽 순). 테두리 밖으로 `LABEL_GAP` 띄운다."""
    x, y, yaw = pose
    forward, left = _body_axes(yaw)
    out_l = body_length / 2.0 + BAY_MARGIN + BAY_STROKE + LABEL_GAP + LABEL_SIZE[1] / 2.0
    out_w = body_width / 2.0 + BAY_MARGIN + BAY_STROKE + LABEL_GAP + LABEL_SIZE[1] / 2.0
    return [(x + forward[0] * out_l, y + forward[1] * out_l), (x - forward[0] * out_l, y - forward[1] * out_l),
            (x + left[0] * out_w, y + left[1] * out_w), (x - left[0] * out_w, y - left[1] * out_w)]


def label_quad(centre, lift=LIFT_LABEL):
    """글자 판 네 점. **월드 +y 가 글자 위쪽**이다 — floor_top 카메라가 남쪽에서 북쪽을 본다.
    점 순서는 st (0,0),(1,0),(1,1),(0,1) 이고 위에서 보면 반시계다."""
    cx, cy = centre
    hx, hy = LABEL_SIZE[0] / 2.0, LABEL_SIZE[1] / 2.0
    return [(cx - hx, cy - hy, lift), (cx + hx, cy - hy, lift), (cx + hx, cy + hy, lift), (cx - hx, cy + hy, lift)]


def overlaps(poly_a, poly_b):
    """볼록 다각형 둘이 겹치는가(분리축 정리). 닿기만 한 것은 겹침이 아니다."""
    for poly in (poly_a, poly_b):
        for i in range(len(poly)):
            ax, ay = poly[i][:2]
            bx, by = poly[(i + 1) % len(poly)][:2]
            nx, ny = -(by - ay), bx - ax
            a_proj = [nx * q[0] + ny * q[1] for q in poly_a]
            b_proj = [nx * q[0] + ny * q[1] for q in poly_b]
            if max(a_proj) <= min(b_proj) + 1e-9 or max(b_proj) <= min(a_proj) + 1e-9:
                return False
    return True


def in_keep_out(x, y, box=PHARMACY_KEEP_OUT):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def on_free_floor(grid, points):
    """모든 점이 지도의 빈 칸 위인가. 가구 밑에 깔린 표시는 안 보이고, 벽 속이면 틀린 것이다."""
    return all(not grid.is_blocked(p[0], p[1]) for p in points)


def plan(routes, zones, grid, body_length, body_width, atlas):
    """세울 것 전부. 순수 함수다.

    반환 {"strips": [(이름, 점들, 면 수, 번호, 색)], "labels": [(구역, 글자, 네 점, 아틀라스 uv)],
    "skipped": [(무엇, 까닭)], "merged": [(구역, 이긴 구역)]}. 빠진 것은 조용히 버리지 않고 까닭을 남긴다.

    **겹치는 정차 칸은 먼저 선 칸이 이긴다**(`BAY_LABELS` 순서). 같은 높이 판이 겹치면 깜빡이고, 두 테두리가
    엇갈려 그려지면 어느 칸인지 읽히지 않는다. 적재↔도크 1, A2↔A4, B3↔B6 이 그렇다 — 같이 서는 일이 없는
    다른 침상·자리라 테두리 하나로 충분하다. 진 칸도 **글자는 남긴다**(`merged` 는 경고가 아니라 설계다).
    """
    strips, labels, skipped, merged = [], [], [], []
    rings = []          # (구역, 바깥 네 점)
    placed_labels = []
    for name, start, end, color, lift in GUIDE_LINES:
        try:
            route = full_route(routes, zones, start, end)
        except KeyError as error:
            skipped.append((f"line:{name}", str(error)))
            continue
        line = offset_polyline(route, LINE_OFFSETS[name])
        points, counts, indices = strip(line, LINE_WIDTH, lift)
        if any(in_keep_out(p[0], p[1]) for p in points):
            skipped.append((f"line:{name}", "조제실 워크셀 안을 지난다"))
            continue
        strips.append((name, points, counts, indices, color))
    for zone, text in BAY_LABELS.items():
        if zone not in zones:
            skipped.append((f"bay:{zone}", "zones 에 없다"))
            continue
        x, y, _z, yaw = zones[zone]
        points, counts, indices = bay_ring((x, y, yaw), body_length, body_width)
        if any(in_keep_out(p[0], p[1]) for p in points):
            skipped.append((f"bay:{zone}", "조제실 워크셀 안이다"))
            continue
        outer = points[:4]
        winner = next((other for other, ring in rings if overlaps(outer, ring)), None)
        if winner is None:
            strips.append((f"bay_{zone}", points, counts, indices, YELLOW))
            rings.append((zone, outer))
        else:
            merged.append((zone, winner))
        uv = atlas.get(text)
        if uv is None:
            skipped.append((f"label:{zone}", f"아틀라스에 '{text}' 가 없다"))
            continue
        for centre in label_centres((x, y, yaw), body_length, body_width):
            quad = label_quad(centre)
            if (on_free_floor(grid, quad) and not any(in_keep_out(p[0], p[1]) for p in quad)
                    and not any(overlaps(quad, other) for other in placed_labels)):
                labels.append((zone, text, quad, uv))
                placed_labels.append(quad)
                break
        else:
            skipped.append((f"label:{zone}", "칸 네 옆이 다 막혔거나 다른 글자와 겹친다"))
    return {"strips": strips, "labels": labels, "skipped": skipped, "merged": merged}


def merge(parts):
    """[(점들, 면 수, 번호)] → 한 메시. 번호를 이어 붙인다."""
    vertices, counts, indices = [], [], []
    for points, part_counts, part_indices in parts:
        base = len(vertices)
        vertices += list(points)
        counts += list(part_counts)
        indices += [base + i for i in part_indices]
    return vertices, counts, indices


def build(stage, root, decor, atlas_image, log=print):
    """색 띠 메시 하나(꼭짓점 색) + 글자 판 메시 하나(아틀라스). 물리 API 없음. 반환 (띠 수, 글자 수)."""
    from pxr import Gf, Sdf, UsdGeom, UsdShade, Vt

    UsdGeom.Xform.Define(stage, root)

    # 색 띠: 면마다 색을 하나씩(uniform) 준다. 재질은 displayColor 를 읽는 PreviewSurface 하나.
    parts, face_colors = [], []
    for _name, points, counts, indices, color in decor["strips"]:
        parts.append((points, counts, indices))
        face_colors += [color] * len(counts)
    if parts:
        vertices, counts, indices = merge(parts)
        mesh = UsdGeom.Mesh.Define(stage, f"{root}/FloorStrips")
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in vertices]))
        mesh.CreateFaceVertexCountsAttr(counts)
        mesh.CreateFaceVertexIndicesAttr(indices)
        mesh.CreateNormalsAttr(Vt.Vec3fArray([Gf.Vec3f(0.0, 0.0, 1.0)] * len(vertices)))
        mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateDoubleSidedAttr(False)
        colors = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("displayColor", Sdf.ValueTypeNames.Color3fArray,
                                                          UsdGeom.Tokens.uniform)
        colors.Set(Vt.Vec3fArray([Gf.Vec3f(*c) for c in face_colors]))
        material = UsdShade.Material.Define(stage, f"{root}/Looks/Strips")
        shader = UsdShade.Shader.Define(stage, f"{root}/Looks/Strips/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.6)
        reader = UsdShade.Shader.Define(stage, f"{root}/Looks/Strips/Color")
        reader.CreateIdAttr("UsdPrimvarReader_float3")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("displayColor")
        reader.CreateOutput("result", Sdf.ValueTypeNames.Float3)
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(
            reader.ConnectableAPI(), "result")
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)

    # 글자 판: 판마다 네 점, st 는 아틀라스 칸. 재질 하나, 텍스처 한 장.
    if decor["labels"]:
        vertices, counts, indices, st = [], [], [], []
        for _zone, _text, quad, (u0, v0, u1, v1) in decor["labels"]:
            base = len(vertices)
            vertices += quad
            counts.append(4)
            indices += [base, base + 1, base + 2, base + 3]
            st += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        mesh = UsdGeom.Mesh.Define(stage, f"{root}/FloorLabels")
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in vertices]))
        mesh.CreateFaceVertexCountsAttr(counts)
        mesh.CreateFaceVertexIndicesAttr(indices)
        mesh.CreateNormalsAttr(Vt.Vec3fArray([Gf.Vec3f(0.0, 0.0, 1.0)] * len(vertices)))
        mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateDoubleSidedAttr(False)
        primvar = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray,
                                                           UsdGeom.Tokens.vertex)
        primvar.Set(Vt.Vec2fArray([Gf.Vec2f(*uv) for uv in st]))
        material = UsdShade.Material.Define(stage, f"{root}/Looks/Labels")
        shader = UsdShade.Shader.Define(stage, f"{root}/Looks/Labels/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.6)
        reader = UsdShade.Shader.Define(stage, f"{root}/Looks/Labels/St")
        reader.CreateIdAttr("UsdPrimvarReader_float2")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
        texture = UsdShade.Shader.Define(stage, f"{root}/Looks/Labels/Atlas")
        texture.CreateIdAttr("UsdUVTexture")
        texture.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(str(atlas_image))
        texture.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(), "result")
        texture.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(
            texture.ConnectableAPI(), "rgb")
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)

    for what, why in decor["skipped"]:
        log(f"WARN hospital_decor skipped {what}: {why}")
    log(f"hospital_decor strips={len(decor['strips'])} labels={len(decor['labels'])} "
        f"skipped={len(decor['skipped'])} merged={[f'{a}<{b}' for a, b in decor.get('merged', [])]} "
        f"meshes=2 materials=2 atlas={atlas_image} "
        f"lift_mm={LIFT_LINES[0] * 1000:.1f}-{LIFT_LABEL * 1000:.1f} visual_only=true")
    return len(decor["strips"]), len(decor["labels"])


# ---- 도크 충전 스테이션 표시(재범 채택 9/24) -------------------------------------------------------------------
#
# 도크 넷(A1–A4)에 "충전 스테이션" 을 보인다. 둘이다.
# - **표지판**: 정차 자리 뒤(차체 −x 쪽) 보조 테이블 위에 기둥 하나와 0.5 m 판(⚡ + A1…A4). 판은 차체가 보는 쪽을
#   향한다. 도크 뒤에는 벽이 없다 — 보조 테이블(윗면 0.366 m, y 4.76–5.18)과 컨베이어 끝이 있고 벽은 그 너머
#   (y ≥ 6.46)다(앵커 `outlets`, 지도). 그래서 벽이 아니라 테이블 위에 세운다.
# - **바닥 ⚡**: 정차 칸 가운데. floor_top 뷰에서는 표지판이 옆으로 누워 안 보이므로.
# 바닥에만 둔다는 원칙(머리말)의 예외는 기둥·판뿐이다. 기둥은 보조 테이블 바로 위(0.37 m 부터)라 라이다에 찍혀도
# 이미 장애물인 테이블 자리 안이고, 판은 0.85 m 위라 스캔 띠(0.1–0.6 m) 밖이다. 물리 없음.
# 메시 하나·재질 하나·텍스처 한 장(`sim/assets/decor/charging.png`, 6 칸).

#: (도크 zone, 표지 글자). 앵커 `outlets` 의 A1–A4 와 같은 x 다.
CHARGING_DOCKS = (("dock_1", "A1"), ("dock_2", "A2"), ("dock_3", "A3"), ("dock_4", "A4"))
#: 아틀라스 칸 순서(`make_charging_atlas.py`). 표지 넷, 바닥 ⚡, 기둥 단색.
CHARGING_CELLS = ("A1", "A2", "A3", "A4", "floor", "post")
#: 표지판 한 변(m), 중심 높이(m), 정차 중심에서 뒤로 떨어진 거리(m, 보조 테이블 위 y 4.80).
SIGN_SIZE = 0.50
SIGN_CENTRE_Z = 1.10
SIGN_BACK = 0.63
#: 기둥 폭(m)과 밑(m, 보조 테이블 윗면 0.366 바로 위). 기둥은 판 면에서 뒤로 `POST_BEHIND` 물러 둔다(깜빡임 방지).
POST_WIDTH = 0.05
POST_BOTTOM = 0.37
POST_BEHIND = 0.005
#: 바닥 ⚡ 한 변(m)과 들어 올림(칸 1.3 mm·글자 1.4 mm 사이).
FLOOR_MARK_SIZE = 0.40
LIFT_MARK = 0.00135


def _vertical_quad(centre, normal_xy, width, bottom, top):
    """세운 판 네 점. 앞(법선 쪽)에서 보면 반시계 — 왼아래, 오른아래, 오른위, 왼위(st (0,0)…(0,1))."""
    nx, ny = normal_xy
    rx, ry = -ny, nx                         # 오른쪽 = 위(+z) × 법선
    cx, cy = centre
    half = width / 2.0
    return [(cx - rx * half, cy - ry * half, bottom), (cx + rx * half, cy + ry * half, bottom),
            (cx + rx * half, cy + ry * half, top), (cx - rx * half, cy - ry * half, top)]


def charging_plan(zones, uv):
    """[(이름, 네 점, (u0, v0, u1, v1))] 과 [(무엇, 까닭)]. 순수 함수다."""
    items, skipped = [], []
    for zone, text in CHARGING_DOCKS:
        if zone not in zones:
            skipped.append((f"charging:{zone}", "zones 에 없다"))
            continue
        x, y, _z, yaw = zones[zone]
        forward = (math.cos(yaw), math.sin(yaw))
        sign_xy = (x - forward[0] * SIGN_BACK, y - forward[1] * SIGN_BACK)
        post_xy = (sign_xy[0] - forward[0] * POST_BEHIND, sign_xy[1] - forward[1] * POST_BEHIND)
        if in_keep_out(*sign_xy) or in_keep_out(x, y):
            skipped.append((f"charging:{zone}", "조제실 워크셀 안이다"))
            continue
        half = SIGN_SIZE / 2.0
        items.append((f"sign_{zone}", _vertical_quad(sign_xy, forward, SIGN_SIZE, SIGN_CENTRE_Z - half,
                                                     SIGN_CENTRE_Z + half), tuple(uv[text])))
        items.append((f"post_{zone}", _vertical_quad(post_xy, forward, POST_WIDTH, POST_BOTTOM,
                                                     SIGN_CENTRE_Z - half), tuple(uv["post"])))
        m = FLOOR_MARK_SIZE / 2.0
        items.append((f"floor_{zone}", [(x - m, y - m, LIFT_MARK), (x + m, y - m, LIFT_MARK),
                                        (x + m, y + m, LIFT_MARK), (x - m, y + m, LIFT_MARK)],
                      tuple(uv["floor"])))
    return items, skipped


def build_charging(stage, root, items, skipped, image, log=print):
    """충전 표시 메시 하나(아틀라스). 물리 API 없음. 반환은 세운 판 수."""
    from pxr import Gf, Sdf, UsdGeom, UsdShade, Vt

    UsdGeom.Xform.Define(stage, root)
    if items:
        vertices, counts, indices, st, normals = [], [], [], [], []
        for _name, quad, (u0, v0, u1, v1) in items:
            base = len(vertices)
            vertices += quad
            counts.append(4)
            indices += [base, base + 1, base + 2, base + 3]
            st += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            a, b, c = quad[0], quad[1], quad[2]
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            length = math.sqrt(sum(v * v for v in n)) or 1.0
            normals += [tuple(v / length for v in n)] * 4
        mesh = UsdGeom.Mesh.Define(stage, f"{root}/ChargingMarks")
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in vertices]))
        mesh.CreateFaceVertexCountsAttr(counts)
        mesh.CreateFaceVertexIndicesAttr(indices)
        mesh.CreateNormalsAttr(Vt.Vec3fArray([Gf.Vec3f(*n) for n in normals]))
        mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateDoubleSidedAttr(False)
        primvar = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray,
                                                           UsdGeom.Tokens.vertex)
        primvar.Set(Vt.Vec2fArray([Gf.Vec2f(*uv) for uv in st]))
        material = UsdShade.Material.Define(stage, f"{root}/Looks/Charging")
        shader = UsdShade.Shader.Define(stage, f"{root}/Looks/Charging/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.6)
        reader = UsdShade.Shader.Define(stage, f"{root}/Looks/Charging/St")
        reader.CreateIdAttr("UsdPrimvarReader_float2")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
        texture = UsdShade.Shader.Define(stage, f"{root}/Looks/Charging/Atlas")
        texture.CreateIdAttr("UsdUVTexture")
        texture.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(str(image))
        texture.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(), "result")
        texture.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(
            texture.ConnectableAPI(), "rgb")
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
    for what, why in skipped:
        log(f"WARN hospital_decor skipped {what}: {why}")
    log(f"hospital_decor charging quads={len(items)} docks={[z for z, _t in CHARGING_DOCKS]} "
        f"sign={SIGN_SIZE} m @ z {SIGN_CENTRE_Z} back {SIGN_BACK} m atlas={image} visual_only=true")
    return len(items)
