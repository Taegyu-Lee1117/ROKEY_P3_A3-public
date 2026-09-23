# rokey_p3_perception

봉투 검출, QR 판독, 사람 인식(기록만). **manipulation 담당이 소유**한다.
검출에서 파지 포즈까지 한 사람이 끝까지 가져가기 위해서다 — [Git 가이드 담당 표](../../docs/process/git-start-guide.md#담당-다섯-자리--내-폴더만-고친다).

- 노드: `ros2 run rokey_p3_perception pouch_detector` (master02)
  - 받는 것: `/<robot>/hand_camera/image_raw`, `/<robot>/hand_camera/camera_info`, `/events`
  - 내는 것: `/<robot>/hand_camera/tag_reads` (`TagRead`), `/<robot>/hand_camera/pouches`
    (`PouchDetectionArray`, 검출 0건이어도 빈 배열), `/events` 의 `POUCH_DETECTED`
  - 파라미터: `detector` (`yolo` 또는 `color` 폴백), `yolo_weights`, `yolo_confidence`, `yolo_allowed_classes`, `yolo_fallback_to_color`,
    `qr_min_size_px`, `pouch_width_m`, `pouch_distance_m`, `color_saturation_max`,
    `color_value_min`, `min_area_px`, `pouch_from_qr`
- 순수 로직: `qr_payload.py` — QR 내용 → (종류, ID). 접두는 `pt-` 환자, `st-` 스테이션, `ord-` 봉투, `cn-` 약통, `md-` 모듈(사각 알약통). 약통·모듈은 `cn-0000`·`md-0000` 형식만 받는다.
  봉투는 QR 내용 전체가 주문 ID 이고 환자·스테이션은 접두 뒤가 ID 다 (계약 7절).
- 순수 로직: `pouch_geometry.py` — 픽셀·깊이 → optical 프레임 위치와 z 축 회전. REP 103.
- 순수 로직: `plane_projection.py`(#271) — 픽셀 광선과 지지 평면(벨트 상판·상판 칸 바닥·보관함 바닥)의 교차.
  입력(내부 파라미터·평면 자세 quaternion xyzw·허용 영역·최소 입사각)은 전부 호출자가 넘기고 기본값이 없다. 거부 이유를 코드로 돌려준다.
  **노드에 아직 연결하지 않았다.** 지금 검출기의 깊이는 여전히 `pouch_width_m`·`pouch_distance_m` 이다.
- 내는 메시지: `rokey_p3_interfaces/msg/PouchDetectionArray`, `TagRead`

## 마스터에서 확인할 것

- 봉투까지의 거리: `pouch_width_m`(봉투 실제 폭) 또는 `pouch_distance_m`(고정 거리) 중 하나는
  있어야 `pose` 가 나온다. 둘 다 0 이면 `pose` 를 0 으로 내고 팔이 그 검출을 쓰지 않는다.
- 손 카메라 해상도와 QR 판독 거리, `qr_min_size_px` 의 실제 값.
- `color` 폴백의 HSV 시작값은 "밝고 채도 낮은 면"이다. 봉투 자산 색에 맞춘다.

`ultralytics` 는 `detector: yolo` 일 때만 import 한다. 없으면 경고를 내고 `color` 로 돈다.
`yolo_allowed_classes` 는 봉투로 받을 class **이름** 목록이다. ID 는 모델 `names` 에서 찾는다.
목록이 비었거나 모델에 없는 이름이 하나라도 있으면 그 모델을 쓰지 않는다(fail-closed, 오류 로그 후 `color` 폴백).
허용 class 밖의 상자는 버린다. 순수 로직은 `yolo_classes.py` 에 있다.
기동 시 실제로 쓴 검출기를 한 줄로 남긴다: `effective_detector=color (requested=yolo, reason=…, pouch_from_qr=…)`.
`yolo_fallback_to_color: false` 면 YOLO 를 못 쓸 때 color 로 넘어가지 않고 봉투 상자를 내지 않는다(오류 로그 1회).
YOLO 단독 성능을 재는 run 은 이 값과 `pouch_from_qr` 를 false 로 띄운다. 그래야 color·QR 폴백 검출이 섞이지 않는다.
학습 데이터(Replicator 합성) 생성 스크립트는 `sim/` 에 두고 simulation 담당이 맡는다.
