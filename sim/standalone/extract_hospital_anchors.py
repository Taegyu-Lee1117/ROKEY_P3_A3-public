#!/usr/bin/env python3
"""병원 씬(hospital_navigationv1)에서 주행·전달에 쓰는 앵커(병상·협탁·간호데스크·문·컨베이어 출구)를 뽑는다.

    python3 sim/standalone/extract_hospital_anchors.py --usd <원격 접두를 로컬로 바꾼 씬 사본> \
        > sim/scenes/hospital_navigationv1.anchors.json

Isaac 을 띄우지 않는다(pxr 만 쓴다 — usd-core 또는 Isaac 의 python). 자산은 원격 URL 을 그대로 두면 풀리지 않으므로
공개 자산 서버의 레이어를 로컬에 받아 접두를 바꾼 사본을 준다(`localize_isaac_assets.py`).

**어느 프림이 PDF 의 어느 표시인가는 아래 표가 정한다**(재범 P3_Map.pdf, 9/22 — A1–A4 도크, B 간호스테이션,
C1·C2 병실, D1–D10 병상). 이름으로 추측하지 않는다. 표에 적은 프림이 없거나 비활성이면 실패한다.
"""
import argparse
import hashlib
import json
import math
import sys

#: PDF 표시 → 프림. 병상 D5–D10 은 defaultPrim(/World) **밖** 루트에 있다 — reference 로 불러오면 빠진다.
BEDS = {
    "D1": "/World/Environment/hospital/SM_HospitalBed_02d4_01",
    "D2": "/World/Environment/hospital/SM_HospitalBed_02d4",
    "D3": "/World/Environment/hospital/SM_HospitalBed_02d4_03",
    "D4": "/World/Environment/hospital/SM_HospitalBed_02d4_02",
    "D5": "/SM_HospitalBed_02d4_05",
    "D6": "/SM_HospitalBed_02d4_07",
    "D7": "/SM_HospitalBed_02d4_06",
    "D8": "/SM_HospitalBed_02d4_03",
    "D9": "/SM_HospitalBed_02d4_02",
    "D10": "/SM_HospitalBed_02d4_04",
}
#: 병상 옆 협탁(보관함 후보). D3 에는 협탁이 없다 — None 으로 두고 소비자가 결정한다.
TABLES = {
    "D1": "/World/Environment/hospital/SM_BedSideTable_01b3_01",
    "D2": "/World/Environment/hospital/SM_BedSideTable_01b3",
    "D3": None,
    "D4": "/World/Environment/hospital/SM_BedSideTable_01b3_02",
    "D5": "/World/Environment/hospital/SM_BedSideTable_01b2_01",
    "D6": "/World/Environment/hospital/SM_BedSideTable_01b2",
    "D7": "/World/Environment/hospital/SM_BedSideTable_01b2_02",
    "D8": "/World/Environment/hospital/SM_BedSideTable_01b_132",
    "D9": "/World/Environment/hospital/SM_BedSideTable_01b_133",
    "D10": "/World/Environment/hospital/SM_BedSideTable_01b_134",
}
#: B = 간호스테이션 데스크(두 조각을 합친 bbox).
DESK = ("/World/Environment/hospital/SM_ReceptionDesk_01a_46",
        "/World/Environment/hospital/SM_ReceptionDesk_01a2_52")
#: 병실 문(바닥 문턱 프림 = 통과 폭). C1 은 문이 둘, C2 는 하나.
DOORS = {
    "C1_north": "/World/Environment/hospital/Geo_M_DoorFloor11",
    "C1_south": "/World/Environment/hospital/Geo_M_DoorFloor22",
    "C2": "/World/Environment/hospital/Geo_M_DoorFloor23",
}
#: 컨베이어 창구 1–4(#476: 1번 창구 = 트랙 02 … 4번 창구 = 모두 꺼짐 → 끝 트랙 10) 와 그 앞 받침(작은 탁자).
#: PDF A1–A4 는 이 네 창구 앞이다.
OUTLETS = {
    "A1": ("/World/Conveyor/ConveyorTrack_02", "/World/Environment/hospital/SM_SideTable_02a_76"),
    "A2": ("/World/Conveyor/ConveyorTrack_04", "/World/Environment/hospital/SM_SideTable_02a_75"),
    "A3": ("/World/Conveyor/ConveyorTrack_09", "/World/Environment/hospital/SM_SideTable_02a_74"),
    "A4": ("/World/Conveyor/ConveyorTrack_10", "/World/Environment/hospital/SM_SideTable_02a_73"),
}
#: 씬에 박혀 있는 합본 로봇(주행 스테이지는 이것을 끄고 자기 AMR 합본을 만든다).
EMBEDDED_ROBOT = "/World/ridgeback_ur5"


def _r(v):
    return round(float(v), 4)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--usd", required=True)
    p.add_argument("--source-name", default="sim/scenes/hospital_navigationv1.usda",
                   help="JSON 에 적을 원본 이름. sha256 은 --source-sha-of 파일로 잰다")
    p.add_argument("--source-sha-of", default=None, help="sha256 을 잴 원본(접두를 바꾸기 전 파일). 기본은 --usd")
    args = p.parse_args(argv)
    from pxr import Usd, UsdGeom

    stage = Usd.Stage.Open(args.usd)
    if stage is None:
        sys.exit(f"cannot open {args.usd}")
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    xc = UsdGeom.XformCache(Usd.TimeCode.Default())
    default_prim = stage.GetDefaultPrim().GetPath().pathString
    problems = []

    def box(path):
        prim = stage.GetPrimAtPath(path)
        if not prim or not prim.IsActive():
            problems.append(f"missing or inactive: {path}")
            return None
        r = cache.ComputeWorldBound(prim).ComputeAlignedRange()
        if r.IsEmpty():
            problems.append(f"empty bbox: {path}")
            return None
        lo, hi = r.GetMin(), r.GetMax()
        m = xc.GetLocalToWorldTransform(prim)
        yaw = math.degrees(math.atan2(m[0][1], m[0][0]))
        return {"prim": path, "min": [_r(v) for v in lo], "max": [_r(v) for v in hi],
                "center": [_r((lo[i] + hi[i]) / 2) for i in range(3)], "yaw_deg": _r(yaw),
                "outside_default_prim": not (path == default_prim or path.startswith(default_prim + "/"))}

    beds = {k: box(v) for k, v in BEDS.items()}
    tables = {k: (box(v) if v else None) for k, v in TABLES.items()}
    desk_parts = [box(v) for v in DESK]
    doors = {k: box(v) for k, v in DOORS.items()}
    outlets = {k: {"track": box(t), "shelf": box(s)} for k, (t, s) in OUTLETS.items()}
    robot = box(EMBEDDED_ROBOT)
    if problems:
        sys.exit("\n".join(problems))
    lo = [min(b["min"][i] for b in desk_parts) for i in range(3)]
    hi = [max(b["max"][i] for b in desk_parts) for i in range(3)]
    desk = {"prims": list(DESK), "min": lo, "max": hi, "center": [_r((lo[i] + hi[i]) / 2) for i in range(3)]}
    with open(args.source_sha_of or args.usd, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    doc = {
        "schema_version": 1,
        "source": {"usd": args.source_name, "sha256": sha, "default_prim": default_prim,
                   "note": "bbox 는 렌더 기하의 world 축 정렬 상자다. 단위 m, map = USD world(계약 3절)."},
        "beds": beds, "bedside_tables": tables, "nursing_desk": desk, "doors": doors,
        "outlets": outlets, "embedded_robot": robot,
    }
    json.dump(doc, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
