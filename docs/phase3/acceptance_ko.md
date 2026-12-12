# 3차 최종 인수 기록

27번 커밋 `417051c1a236284c2e56e081b01470ce27640da0`을 새 checkout에서 검증했다. [기계 기록](../../research/phase3/results/acceptance-pre28.json)은 인수 코드의 실제 hash와 검사 SHA·자원·종료 상태를 보존한다. 해당 driver는28번에 내용 그대로 포함한다. 이 기록의 전체 경과는 **232.443초**, 전체 자식 포함50ms 표본 RSS 최고 **546,029,568바이트(약521MiB)**다. 상한은전체6시간·8GiB이며자동연장하지않았다.

| 검사 | 실제 결과 |
| --- | --- |
| Git/기준선 | 새 clone --no-hardlinks, 정확 SHA detached checkout, 원래62커밋이 조상. 기존163파일·원래53manifest 보존 |
| 기존1/2차 | 동결된2차 acceptance runner를 별도 새 checkout에서 재사용. 기존회귀·1차6단계·2차18단계 full 및관측·설치·sanitizer검증 통과 |
| 전체옵션 Release | 39/39 CTest 통과. 원래35개와새4개검사 포함 |
| 3차 smoke | 17단계 평가, 약3.247초. 전체full실행완료와구분. solver미해결을실패/UNSAT로오인하지않음 |
| 3차 full | 17단계 평가·필수수행완료, 약75.708초.2000정확사례·8038400블록 포함.기록한17단계의결정적관측 hash 모두일치 |
| 단계검증/추적 | phase3-verify 통과. 기록한과거소스hash를해당깨끗한26커밋원본과대조.이번실행의실제소스/등록/binaryhash를새checkout과대조 |
| SMT자료 무결성 | 생성된24개압축SMT를독립복원해바이트수·SHA-256검사. [추가검사기록](../../research/phase3/results/archives-pre28.json). 외부UNSAT proof검증과다름 |
| 제품전용 | Python3 탐색을명시적으로차단하고모든연구옵션OFF로구성·빌드. 설치prefix이동후외부CMake/C consumer통과 |
| 설치격리 | 연구ON/제품전용설치모두공개interlock.h만설치. il_test/phase2/phase3실행파일·private헤더없음. 원래consumer심볼검사통과 |
| Phase3단독 | BUILD_TESTING/1차/2차/benchmark OFF·PHASE3 ON의새구성·private oracle빌드 통과 |
| ASan/UBSan | 새Debug전체옵션빌드38/38 CTest 통과 |
| sanitizer범위 | 연구감독worker의주소공간상한과ASan shadow가충돌하는pipeline smoke/failure-path 1개는Release에서검사. 기존C oracle검사와3개순수Python증거검사는sanitizer구성에서도수행 |
| 로컬LSan | 알려진ptrace제약을probe로직접확인. 누수검사통과로세지않고detect_leaks=0의ASan/UBSan결과만보고 |
| 체크아웃상태 | 시작/종료모두clean.이전빌드·raw표본·checkpoint복사없이수행 |

SMT archive에변형을넣으면거부하는대조도수행했다. CMake의phase3-verify는저장증거와함께해당빌드에존재하는smoke/full archive도검사한다. 해당실행이없으면not_run으로표시하며검사를수행했다고계수하지않는다.

## 완료·미해결·미진입

필수15단계와두조건부gate평가는완료했다. 등록원시사례를누락하거나경계/cost를변조한자료,잘못된순차갱신·XOR/carry/Boolean곱,부분실행의전체완료표시를검출했다.3변수Boolean다항식모든쌍의131072개연산과별도지원전수/행렬거듭제곱을확인했다.

연구마감기록의solver24질의는4 SAT(선형완화2,고정양성대조2),20 timeout이다. 실제실행을마쳤어도질문20개는미해결이다. 재현실행의시간제한결과와SAT assignment는변할수있으므로결정적관측동일성에서분리하고각실행원본에보존한다. 외부UNSAT증명검사나전체28R안전성증명은제공하지않았다.

새단항식배제후보와지원접합모순이없어독립공격/28R확증은not_run_gate_unmet이다. 필수28R워드·비트질의·차수·제한공간·적분모델검사를공격미실행과분리했다. 기존2R확장서브키/CCA결과는보존한기준선이며새마스터키성과가아니다.

## 재실행 및최종SHA

```sh
python research/phase3/acceptance.py --source . --commit "$(git rev-parse HEAD)" --cmake "$(command -v cmake)" --work build-acceptance/run-01 --output build-acceptance/acceptance-01.json
```

work는존재하지않는build*하위경로여야한다. 이명령은동결된기존acceptance와새3차전체검증을실제로실행하며제한초과/누락을완료로바꾸지않는다. 추가SMT파일검사는다음과같다.

```sh
python research/phase3/verify_archives.py --work build-acceptance/run-01/checkout/build-release/phase3-full
```

28번발행후동일한driver로최종SHA를다시새checkout에서검증한다. 자기SHA를문서에쓰기위한추가마감커밋은만들지않는다.최종원격SHA·그SHA의실제검증·CI결과는인계응답에서확인한다.

기존portable-c11/phase-two-research를유지했고phase-three-structure는Linux/Python3.12에서전체Release회귀와작은모델/DP/ANF·무결성·smoke/verify를수행한다.매push에6시간캠페인을실행하지않는다. 기존Linux GCC/Clang·macOS·Windows제품CI와3차solver실행환경을구분하며취소/대기중실행을success로세지않는다.
