# 워크스페이스 배치

## 마스터 PC 기준 위치

```text
~/Dev/cobot3_ws/
└── ROKEY_P3_A3/          ← 저장소. colcon 워크스페이스 루트이기도 하다
    ├── src/              ← ROS 2 패키지
    ├── sim/              ← Isaac Sim standalone 스크립트
    ├── docs/
    ├── inbox/
    ├── build/            ← 빌드 후 생김. 추적하지 않는다
    ├── install/
    └── log/
```

**저장소가 곧 워크스페이스다.** `cobot3_ws` 는 그냥 담아두는 상위 폴더이고,
colcon 이 보는 워크스페이스 루트는 `ROKEY_P3_A3` 다.

## 빌드는 반드시 저장소 루트에서

```bash
cd ~/Dev/cobot3_ws/ROKEY_P3_A3
colcon build --symlink-install
source install/setup.bash
```

`cobot3_ws` 에서 `colcon build` 를 하면 안 된다. colcon 은 현재 디렉토리 아래를
훑어 내려가며 패키지를 찾으므로 빌드 자체는 되지만, 결과가 달라진다.

| `ROKEY_P3_A3` 에서 | `cobot3_ws` 에서 |
| --- | --- |
| `ROKEY_P3_A3/install/` 에 설치 | `cobot3_ws/install/` 에 설치 |
| `.gitignore` 가 `build/ install/ log/` 를 걸러낸다 | 저장소 밖이라 무관하지만, 두 벌이 생긴다 |
| `source install/setup.bash` 한 줄 | 상위 경로를 기억해야 한다 |

둘 다 해 버리면 `install/` 이 두 군데 생기고, 어느 쪽을 source 했느냐에 따라
**고친 코드가 아니라 옛 코드가 도는** 상황이 나온다. 증상이 "분명히 고쳤는데 안 바뀐다" 라서
원인을 찾는 데 오래 걸린다.

이미 `cobot3_ws/` 에 `build/ install/ log/` 가 있다면 지운다.

```bash
cd ~/Dev/cobot3_ws
ls -d build install log 2>/dev/null && rm -rf build install log
```

## 왜 저장소를 워크스페이스로 쓰는가

ROS 2 에는 두 가지 관행이 있다.

| 방식 | 배치 | 특징 |
| --- | --- | --- |
| 워크스페이스에 여러 저장소 | `ws/src/<저장소>/<패키지>` | 여러 저장소를 한 번에 빌드. 큰 조직에서 흔하다 |
| **저장소가 곧 워크스페이스** | `<저장소>/src/<패키지>` | 클론 후 그 안에서 바로 빌드. 프로젝트 하나일 때 |

우리는 뒤쪽이다. 평가 기준의 「실행 재현성」이 *"제3자의 환경에서 README 순서만
따라 하면 재현"* 인데, 앞쪽 방식은 채점자가 워크스페이스를 먼저 만들고 `src/` 에
클론해야 한다는 전제를 깐다. 저장소가 자기 완결적이면 그 전제가 없다.

```bash
git clone <저장소 URL>
cd ROKEY_P3_A3
colcon build --symlink-install
source install/setup.bash
```

## 클론 위치는 사람마다 달라도 된다

`~/Dev/cobot3_ws/ROKEY_P3_A3` 는 마스터 PC 사정이고, 다른 PC 는 어디에 두어도 된다.
코드가 절대 경로를 쓰지 않기 때문이다.

- 런치 파일·노드 — `get_package_share_directory()`
- Isaac standalone 스크립트 — `AMENT_PREFIX_PATH` ([`sim/README.md`](../../sim/README.md))
- USD 씬 내부 참조 — 상대 경로 ([`rokey_p3_description/README.md`](../../src/rokey_p3_description/README.md))

경로를 하드코딩한 순간 그 PC 에서만 도는 코드가 된다. 리뷰에서 걸러낸다.

## colcon 이 훑지 않는 곳

저장소에는 ROS 패키지가 아닌 폴더가 섞여 있다. 빈 `COLCON_IGNORE` 파일이 있으면
colcon 이 그 아래를 건너뛴다.

| 위치 | 이유 |
| --- | --- |
| `inbox/COLCON_IGNORE` | 자료로 복사한 ROS 패키지가 빌드 대상이 되지 않게 |
| `docs/reference/COLCON_IGNORE` | 강사 배포 샘플 패키지도 마찬가지 |

`build/`, `install/`, `log/` 는 colcon 이 알아서 건너뛴다.
`sim/` 과 `docs/` 는 `package.xml` 이 없어서 그냥 지나간다.
