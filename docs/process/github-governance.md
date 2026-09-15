# GitHub 적용 상태와 팀 검토

기반 PR은 검사 파일과 규약을 추가한다. GitHub 설정·팀 권한·호스트 권한은 파일 추가만으로 바뀌지 않는다.

## 조회한 상태
2026-09-15 API 조회 기준:
- main의 기존 branch protection은 enabled=false.
- active ruleset protect-main이 존재하지만 ref_name include가 비어 있어 main 적용을 확정할 수 없다.
- 해당 ruleset의 required_approving_review_count는 0, required status checks 항목은 없다.
- 실제 병합 제한은 UI에서 main 적용 대상과 계정 플랜/권한을 확인해야 한다.

따라서 '리뷰·harness가 강제로 적용되었다'고 주장하지 않는다.
조회 이후 설정이 바뀔 수 있으므로 아래 절차로 다시 확인한다.

## 첫 적용 체크
1. 팀원이 실제 사용하는 GitHub handle과 담당/리뷰 대체자를 확인한다.
2. main에 적용되는 ruleset 대상으로 기본 브랜치를 명시한다.
3. PR 필요, 작성자 외 승인 1명, 새 변경 후 오래된 승인 해제, 대화 해결을 선택한다.
4. 이번 workflow가 한 번 성공하면 Repository and evidence checks를 required check로 선택한다.
5. 코드 변경의 ROS CI도 확인한다. 경로 필터로 생략되는 workflow를 무조건 required로 두면
   문서 PR이 pending에 머물 수 있으므로 조건부 build와 항상 끝나는 gate로 바꾸는 별도 PR을 검토한다.
6. force push/삭제 방지와 bypass 범위를 확인한다. 실제 설정은 팀 합의와 권한에 맞춰 적용한다.
7. 검사기·schema·정책·agent 규칙 자체의 변경도 사람의 리뷰 대상이다.

CODEOWNERS는 확인된 handle과 실제 리뷰 담당이 정해진 뒤 넣는다.
가짜 팀 계정이나 모든 영역을 한 사람에게 임의 배정하지 않는다.
GitHub 설정은 아직 적용하지 않았다. 팀장이 UI 에서 적용한다.

공식 근거:
[GitHub 보호 브랜치](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches),
[필수 검사 문제 해결](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks).
