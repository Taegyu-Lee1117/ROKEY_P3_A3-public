# rokey_p3_bringup

기동 조합. **orchestration 담당**이 소유한다.

- `ros2 launch rokey_p3_bringup skeleton.launch.py` — 뼈대 노드 넷을 `use_sim_time=true` 로 띄운다.
- 호스트별 실제 배치(마스터 2, 노트북)는 부하 측정 후 `config/` 와 배포 기록으로 정한다.
- 테스트는 launch 파일이 노드 넷을 나열하는지만 본다. 통신 확인(L2)은 다음 단계.
