# 2차 연구 인수 기록

25번 커밋 `a40901d5ba36c9baf693c840ae365cc931e782e0`을 `git clone --no-hardlinks --no-checkout`으로 새 디렉터리에 복제하고 해당 SHA로 detached checkout한 뒤 검사했다. 이전 build·원시 표본·중간 checkpoint를 복사하지 않았다. 인수 시작과 종료 모두 작업 트리가 깨끗했다. [기계 기록](../../research/phase2/results/acceptance-pre26.json)의 실행 전체 경과는 **197.179초**다.

| 검사 | 실제 판정 |
| --- | --- |
| 이력·기준선 | 기존33커밋의 기준 SHA가 조상임을 확인. 동결53파일 모두 동일 |
| Release 회귀 | 34/34 통과. 기존23검사와 당시2차11검사 포함 |
| 1차 full | 6단계 complete. 정확 결과·선정 후보·표본수·검증 cohort 모두 기존 기준선과 일치 |
| 2차 smoke | 18단계 평가, 전체21.514초. 자원 상한 충족. 해당 실행 solver 미해결0 |
| 2차 full | 전체68.537초, 표본 RSS 최고462,196,736바이트. 모든 등록 관측·원시계수 hash·부호 상관·PC 출력·복구·CCA·분류가25번에 기록한 결과와 일치 |
| 정확 모델·질의 | SAT witness 재실행, 압축 SMT 복원/원문 hash 검사. full 본12질의 미해결0. UNSAT 외부 proof 검증은 미실행 |
| 제품 전용 설치 | 연구 옵션 모두 OFF로 별도 빌드. 설치 경로 이동 후 외부 CMake consumer 성공, 공개 헤더와 제품 심볼 격리 통과 |
| 연구 단독 빌드 | BUILD_TESTING/1차연구/benchmark OFF, PHASE2 ON 빌드 성공 |
| ASan/UBSan | 새 Debug 빌드33/33 통과. benchmark 옵션 OFF라 Release보다1검사 적음 |
| 로컬 LeakSanitizer | ptrace 환경 제한을 직접 확인. 로컬 누수 검사 통과로 세지 않고 detect_leaks=0으로 ASan/UBSan만 수행 |

26번에는 저장된 단계 원본 hash·관측 hash·요약 주장의 일치와 계수 변조 거부를 검사하는 테스트를 추가했다. 현재 변경의 Release 검사 **35/35**가 통과했다. `--stages`로 일부 단계만 실행했을 때 전체 필수 연구를 완료했다고 표시하던 상태도 수정하고 실제 부분 실행에서 false임을 확인했다. 이 수정은 암호 수식·생성된 표본·관측값을 바꾸지 않는다.

발행된 [인수 실행 코드](../../research/phase2/acceptance.py)는 위 검사에 더해, 기록한 과거 소스 hash를 해당 Git 커밋의 원본과 대조하고 현재 full의 재귀 hash도 새 체크아웃 파일과 대조한다. 발행된 26번 연구 마감 SHA는 `9e2f297d5fa160e72fdc17d2d73774ba65c54f16`이다. 위 표는 25번 사전 인수의 기록이며 이후 문서 정비에서 전체 캠페인을 다시 실행한 결과로 바꾸지 않는다. 사전 인수의 driver hash와 발행된 driver는 이 추적성 검사 추가로 다를 수 있다. 위 표의 관측을 최종 SHA에서 이미 실행한 것처럼 기록하지 않는다.

## 완료와 미실행 범위

필수15단계와 진입한2R boomerang 검증은 실행 완료다. 28R 연결 후보가 없어 `full_round`, `independent_full_round`는 모두 `not_run_gate_unmet`이다. 차분·선형 추가 복제와 적분 추가 키/기저 검증도 진입 조건을 만족하지 못했다. 이를 실험 성공이나 전라운드 음성 결과로 계수하지 않았다. 일부2R 확장 서브키 복구·CCA 재현은 시험 키/표본에서 확인한 주장이며 마스터키 복구나28R 안전성 증명이 아니다.

기록의 원본 파일 hash와 관측 hash를 모두 검사한다. 관측 재현 비교는 명시한 지역 시간·경로·solver 직렬화·provenance 필드만 제외한다. 원본 단계·압축 SMT·재귀 소스·바이너리 hash는 별도로 보존한다. 전체 자료의 연결은 [full 요약](../../research/phase2/results/full-summary.json)에서 확인한다.

## 재실행

보고서의 의존성과 CMake 환경을 준비한 뒤 저장소 루트에서 실행한다. 아래 SHA는 검사할 실제 전체40자리 값으로 바꾼다. `--work`는 존재하지 않는 build* 하위 경로여야 한다. 이 명령은 새 clone 안에서 Release·1/2차 full·smoke·설치·sanitizer를 실제로 실행한다.

```sh
python research/phase2/acceptance.py --source . --commit 0123456789abcdef0123456789abcdef01234567 --cmake /absolute/path/to/cmake --work build-acceptance/run-01 --output build-acceptance/acceptance-01.json
```

smoke에는120초, full에는4시간·8GiB·solver60초/질의·최대64질의의 기존 상한을 적용한다. ASan의 거대한 shadow 가상 주소 공간은 감독 pipeline의3GiB RLIMIT_AS와 충돌하므로 sanitizer는 CTest 경로에서 실행하고, 연구 감독 pipeline에는 Release 오라클을 쓴다. 로컬 ptrace 예외는 정해진 LSan 진단 문자열에만 적용하며 임의 sanitizer 오류를 무시하지 않는다.

## 원격 CI 범위

`phase-two-research`는 Linux/Python3.12에서 고정 의존성, 전체 CTest와120초 상한 smoke를 수행하고 실행 자료를 artifact로 보존한다. 기존 `portable-c11`은 Linux GCC/Clang의 Release·ASan/UBSan/LSan, macOS, Windows MSVC의 기존 제품 회귀를 유지한다. macOS/Windows의2차 solver 실험까지 실행했다고 주장하지 않는다.

25번의2차 전용 workflow는 성공했고 Linux GCC/Clang 제품·sanitizer job도 성공했다. 26번 발행 전 관측 시점의 macOS/Windows job은 진행 중이었다. 최종26번의 [portable CI](https://github.com/Koreapanda4444/Interlock-128/actions/runs/46721438677)와 [2차 CI](https://github.com/Koreapanda4444/Interlock-128/actions/runs/46721438577)는 성공했다. 중간 커밋의 cancelled·queued·in_progress 스냅샷은 당시 기록으로 유지한다. workflow/ref별 최신 실행을 유지하는 추가 수정이 중간 실행을 취소할 수 있다.
