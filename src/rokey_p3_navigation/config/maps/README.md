# 맵

`map_server` 가 읽는 occupancy map 이 여기 들어간다. 기본 이름은 `hospital.yaml` 과 `hospital.pgm` 이고
`nav2.launch.py` 의 `map` 인자로 다른 경로를 줄 수 있다.

**아직 없다.** 9/17 마스터(master01)에서 Isaac occupancy map 생성기로 씬에서 뽑는다
([일정 9/17](../../../../docs/planning/schedule.md), [시나리오 단계 2](../../../../docs/planning/scenario.md#단계-2-자율-이송-조제실--병동)).

뽑을 때 확인할 것:

- yaml 의 `origin` 을 Isaac world 원점·축에 맞춘다. `map` 은 유일한 world 프레임이고
  원점·축이 Isaac world 와 같아야 한다([계약 3절](../../../../docs/architecture/delivery-contract-v1.md#3-프레임과-단위)).
  이 값이 어긋나면 `zones.yaml` 의 좌표가 전부 어긋난다.
- `resolution` 은 costmap 설정(`nav2_params.yaml` 의 0.05 m)과 맞춘다.
- 조제실 앞 적재 위치, 대기 도크, 복도, 병동이 한 장에 들어가야 한다.
