# rokey_p3_navigation

occupancy map, AMCL, Nav2, 복도 keepout 마스크, 적재 위치·도크 도킹, 대기 열 이동. **navigation 담당**의 단독 영역이다.
사람 인식 노드는 `rokey_p3_perception` 에 작은 PR 로 넣고 manipulation 담당이 리뷰한다.

- 노드: `ros2 run rokey_p3_navigation fleet` (뼈대)
- 순수 로직: `zones.py` — 구역 ID 후보 규칙.
- 받는 액션(예정): `rokey_p3_interfaces/action/GoToZone`
