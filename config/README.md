# 배포 설정

여기는 여러 패키지를 묶는 배포 profile과 현장값 예시의 위치다.
노드별 기본 파라미터·launch 자산은 해당 ROS 패키지의 config와 share에 설치한다.
같은 값의 기준 파일을 루트와 패키지에 중복하지 않는다.

검증된 실행 profile은 아직 없다. [호스트 목록](../docs/setup/host-inventory.md) 확인과
pilot 후 확정한다. 개별 IP/interface/절대 경로·계정은 config/local/에 두고 커밋하지 않는다.
실행에 적용된 설정의 비밀 없는 snapshot과 SHA-256을 artifact로 보존한다.
설정 변경은 새 run이다. 주소 예시를 실제 구성으로 간주하지 않는다.
