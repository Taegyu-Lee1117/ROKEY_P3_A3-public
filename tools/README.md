# 저장소 검사 도구

Python 3.10 이상, 표준 라이브러리만 사용한다. 저장소 루트에서 실행한다.

```bash
python3 tools/check_repository.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tools/evidence.py validate
python3 tools/evidence.py validate --base origin/main
```

`validate`는 `experiments/protocols/*.json`, `evidence/runs/*.json`의 구조와 상호 참조를
검사한다. `--base`는 기준 커밋에 있던 모든 run, frozen protocol, `evidence/reviews/*.md`와
`evidence/deployments/*.md`
(`README.md` 제외)의 수정·삭제도 거부한다. 이미 사용한 protocol의 내용을 고치지 말고 새 ID로
추가한다. run의 정정은 새 ID와 `supersedes`로 연결하며 원본을 보존한다.
Acceptance protocol은 기준 커밋에서 이미 frozen이어야 한다. Protocol freeze와 acceptance
결과 제출은 서로 다른 PR로 진행한다. `--base` 없는 로컬 검사는 이 순서를 확인할 수 없다.

로컬에 확보한 원본 파일의 무결성은 별도로 확인한다.

```bash
python3 tools/evidence.py verify-artifacts \
  evidence/runs/<run-id>.json --artifact-root /path/to/local-artifact-cache
```

상대 artifact URI `sha256/<digest>/stdout.log`는 artifact root 아래 같은 경로에서 찾는다.
외부 URI `s3://bucket/runs/<digest>/stdout.log`는 root 아래
`bucket/runs/<digest>/stdout.log`에서 찾는다. `gs://`, `https://`도 같은 규칙이다.
모든 파일이 존재하고 크기와 SHA-256이 일치해야 성공한다. 다운로드나 네트워크 요청은 하지 않는다.
서로 다른 저장소의 같은 authority/path가 충돌하지 않도록 별도 캐시 루트를 사용한다.

URI는 SHA-256 전체를 경로 한 구간에 포함해야 한다. `latest`처럼 덮어쓰기 쉬운 이름만 있는
키, 쿼리 문자열, 서명 URL, 계정·암호, fragment, percent escape, 상대 경로 탈출을 거부한다.
객체 저장소의 실제 불변성·접근권한·보존 정책은 운영에서 따로 설정한다.

통과 의미는 **형식·참조·기록 보존 조건 충족**이다. 측정 진실성, 전체 시행의 누락 여부,
환경에 대한 허위 선언, 사람의 승인 여부, 통계적 유의성은 이 도구로 입증되지 않는다.
GitHub hosted CI는 GPU나 마스터 PC에 접속하지 않으며 artifact 원본도 자동으로 내려받지 않는다.
