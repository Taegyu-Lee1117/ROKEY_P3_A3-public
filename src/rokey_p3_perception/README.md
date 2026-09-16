# rokey_p3_perception

봉투 YOLO 검출, QR 판독, 사람 인식(기록만). **manipulation 담당이 소유**한다.
검출에서 파지 포즈까지 한 사람이 끝까지 가져가기 위해서다 — [Git 가이드 담당 표](../../docs/process/git-start-guide.md#담당-다섯-자리--내-폴더만-고친다).

- 노드: `ros2 run rokey_p3_perception pouch_detector` (뼈대)
- 순수 로직: `qr_payload.py` — QR 내용을 ID 로. 형식은 계약에서 확정한다.
- 내는 메시지(예정): `rokey_p3_interfaces/msg/PouchDetectionArray`, `TagRead`
- 학습 데이터(Replicator 합성) 생성 스크립트는 `sim/` 에 두고 simulation 담당이 맡는다.
