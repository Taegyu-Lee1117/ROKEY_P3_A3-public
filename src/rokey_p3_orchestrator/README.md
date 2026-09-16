# rokey_p3_orchestrator

요청 수락, 배차, 조제기 재고 로직, 주문 종료 상태, 메트릭 이벤트. **orchestration 담당**의 단독 영역이다.
공용 패키지 `rokey_p3_interfaces`, `rokey_p3_bringup`, `config/` 도 이 담당이 소유한다.

- 노드: `ros2 run rokey_p3_orchestrator orchestrator` (뼈대. 로그만 남긴다)
- 순수 로직: `terminal_states.py` — 시나리오 5절의 종료 상태 네 개. ROS 없이 테스트한다.
- 테스트: `colcon test --packages-select rokey_p3_orchestrator`

상태 머신(FSM/BT)은 ADR 로 정한 뒤 만든다. 이 패키지에 미리 만들지 않는다.
