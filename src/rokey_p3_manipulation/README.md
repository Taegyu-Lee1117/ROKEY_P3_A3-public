# rokey_p3_manipulation

M0609 캐니스터 보충, UR5 의 벨트 끝 픽과 침상·스테이션 플레이스. **manipulation 담당**의 단독 영역이다.
같은 담당이 `rokey_p3_perception` 도 소유한다.

- 노드: `ros2 run rokey_p3_manipulation arm` (뼈대)
- 순수 로직: `pick_permission.py` — 벨트 정지, 봉투 정지, AMR 도킹 완료 셋이 모두 참일 때만 픽.
- 받는 액션(예정): `rokey_p3_interfaces/action/PickPouch`, `Refill`
