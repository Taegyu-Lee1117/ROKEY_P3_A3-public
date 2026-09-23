# AMR 그리퍼 USD 인계

- 상태: unreviewed
- 작성자: Codex (master01 관측 세션)
- 작성일: 2026-09-23
- 출처: master01 로컬 USD 두 파일 (아래 표)
- 검토 기한: 미정
- 관련 이슈: 미정
- 승격 위치: `gripper-only.usd` → [`sim/assets/amr_gripper/short_gripper.usd`](../../../sim/assets/amr_gripper/README.md) (2026-09-23, 데이터비전, 재범 전결). `combined-gripper.usd` 는 여기 남는다

| 파일 | 원본 경로 | SHA-256 | 확인된 내용 |
| --- | --- | --- | --- |
| `combined-gripper.usd` | `/home/rokey/test_amr/first_file/gripper.usd` | `225587076f1a68e0e6eb9217ae3626fa52fc3b1dba31f081cfd0b88eae13a103` | AMR과 그리퍼가 들어간 장면. Ridgeback+UR5, short gripper, RealSense D455를 Isaac Sim 5.1 서버의 payload로 참조함 |
| `gripper-only.usd`(승격됨, 위 링크) | `/home/rokey/hospital_custome/Collected_gripper/gripper.usd` | `4ad69ced306231d3a1ca75923bbbdd3b6daf90b0574c05aedef5b703bd29dea2` | 그리퍼와 D455 RGB·pseudo-depth·좌우 카메라가 수집된 USD. 루트 레이어의 외부 자산 의존성 없음 |

두 파일 모두 USD crate, 1 m 단위, Z-up, defaultPrim `/World`다. 원본은 위 경로에 보존했다.

단독본의 `AssemblerFixedJoint`는 `body0=/World/ridgeback_ur5/ur_arm_wrist_3_link`를 가리킨다. 현재 `pharmacy_stage.py`가 생성하는 AMR 경로는 `/World/Amr`이므로, 결합할 때 관절 대상 경로를 재설정해야 한다. `IsaacSurfaceGripper`도 포함돼 있으며 현재 스테이지의 가상 흡착 기능과 제어 방식은 별도 검토가 필요하다.

이 디렉터리는 원본 인계용이다. USD의 결합·카메라 발행·물리 동작은 이 커밋으로 검증되지 않았다.
