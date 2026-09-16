# 저장소 하네스 테스트

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

GPU·ROS·네트워크·제3자 Python 패키지가 필요 없다. 실패 기록 덮어쓰기/삭제, freeze 변조,
pilot/acceptance 혼합, NaN/Infinity, 누락값 은폐, 분모·단위·clock 오류, 임의 필드,
경로 탈출·symlink, 서명 URI, artifact hash/크기 불일치를 거부하는지 검사한다.

`fixtures/evidence/`의 2000년 날짜·합성 버전·숫자는 **검사기 테스트 전용**이다.
실제 실행이나 측정이 아니며 `evidence/runs/`에 복사하지 않는다. 실제 프로토콜 작성에는
[proposed template](../experiments/templates/pilot-smoke-v1.json)을 사용한다.

`test_interface_contract.py`는 `src/rokey_p3_interfaces/`의 파일이
[계약 10절](../docs/architecture/delivery-contract-v1.md#10-인터페이스-v11-변경-목록)의 v1.1 목록과 같은지,
CMakeLists 목록이 빠짐없는지, 주석이 ASCII 인지 글자로만 확인한다. ROS 빌드는 하지 않는다.

ROS 패키지 테스트는 각 `src/<package>/test/`, Isaac Sim 통합 테스트는 `sim/tests/`에 둔다.
이 디렉터리는 `COLCON_IGNORE`로 colcon 패키지 탐색에서 제외한다.
