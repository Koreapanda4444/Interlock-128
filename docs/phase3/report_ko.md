# Interlock-128 3차 구조 암호분석 보고서

3차에서는 암호 수식을 유지하면서 **1~28라운드의 차분·선형 지원 경계, 정·역 대수적 차수 상계, 등록 부분공간의 정확 ANF**를 계산했다. 28R의 검증된 워드 완화 비용 하한은 차분 **40**, 선형 **FS 활성 14**다. 이 숫자는 전체 차분 확률이나 전체 선형 hull의 상관·보안 비트가 아니다.

등록한 2,000개의 제한 공간을 모두 전수 계산했으며 총 8,038,400블록을 사용했다. 28R의 16변수 공간에서는 좌표 차수 15~16을 관측했다. 등록한 단항식 질의와 양방향 접합에서는 새 공격 후보를 확보하지 못했다. **필수 형식·전수 연구 실행은 완료됐지만 solver 질문 20개는 미해결이며, 실제 28R 공격 확증은 미진입이다.**

## 기준선과 변경 범위

시작 기준은 `4c91a20b08b91ed2c21720be68926469f0435db6`이며 기존 62개 커밋을 보존했다. [3차 동결 목록](../../research/phase3/baseline_manifest.json)의 기존 163개 파일과 기존 53파일 manifest를 유지했다. 제품 코어·헤더·규범 사양·KAT·독립 Python·1/2차 연구 코드·등록·결과는 바뀌지 않았다. 새 CMake 옵션과 연구·검증 연결, 영/한 README 안내를 추가했다.

3차의 정확 모델·배치 오라클·원자 저장·기본 provenance는 기존 도구를 재사용한다. 새로 작성한 부분은 지원 전이, 분석 해석, 증거 검사다. 도구 설치나 도구 기능 자체를 암호학적 성과로 계수하지 않았다. 제품 공개 API는 전체 28R만 제공하며 자유 일정·축소 라운드·중간 상태 인터페이스를 추가하지 않았다.

다음 네 상태를 구별한다.

| 항목 | 실제 상태 |
| --- | --- |
| 명세·등록 | 28개 작업, 필수/조건부 범위·변수·예산·표본·경계 비용 고정 |
| 구현 | 전파·ANF·증거 검사와 private target 구현. 39개 Release 검사 통과 |
| 연구 실행 | full 17단계 평가. 필수 15단계 완료, 조건부 적분/공격 확증 2단계는 미진입 |
| 질문·주장 검증 | 워드 경계와 유한 계산을 독립 검증. 20개 solver 질문 미해결, 외부 UNSAT proof 검사는 미실행 |

새 체크아웃의 기존 1/2차·sanitizer·최종 CI 인수는 [별도 기록](acceptance_ko.md)에서 판정한다. 커밋 수는 안전성의 증거가 아니다.

## 등록과 키 모델

[등록 자료](../../research/phase3/registration/protocol.json)는 seed `20261204`, `Interlock-128/phase3/v1.0` NUL 도메인, label NUL 뒤 LE32(seed, experiment, rounds, key, sample)을 사용한다. 키 label은 나머지 필드를 0으로 둔다. 탐색 키 0~7, 새 키 8~23, 복제 24~31을 구분하며 1/2차 표본을 새로운 독립 증거로 재계수하지 않는다.

등록 revision 2는 첫 측정 전에 고정 평문 0/1의 정확 모델 SAT 양성 대조를 추가했다. 기존 미고정 최적화 timeout은 유지했다. revision 3은 첫 differential-linear 검사 전에 16입력 S-box와 기존 3차의 4변수 실제 공간에 대한 정확 AC/Walsh 관계 검사를 고정했다. 이전 등록본을 별도로 보존했고 실행 범위를 사후 축소하지 않았다.

결정적 지원·차수 상계는 모든 동일 자유 서브키 일정에 적용되므로 실제 SHAKE 일정도 포함한다. 자유 일정 SAT의 실제 키 실현, 서브키 정보이론적 독립, 마스터키 회복을 가정하지 않았다. 실제 키·기저의 유한 결과, 독립 균등 서브키 확률 모델, 관련 마스터키 모델은 서로 다른 주장이다.

## 전라운드 차분 구조

FS는 키 XOR·PRESENT S-box 순열·rank32인 L32의 합성이므로 가역이다. FM의 가역성은 가정하지 않았다. 입력차분이 0이면 함수 출력차분 0, FS의 비영 입력은 비영 출력, FM의 비영 입력은 0/비영을 모두 허용한다. XOR 양쪽 비영의 상쇄와 비상쇄를 모두 허용하며 순차 `a,c,b,d` 갱신과 최종 재배열을 보존했다. 각 shear가 가역이므로 비영 블록차분은 중간에도 0으로 붕괴하지 않는다.

비용은 활성 FS/FM 첫 S-layer에 최소 1니블을 계수하고 FM 두 번째 층은 0으로 둔다. 15개 비영 지원 상태 전이를 독립적인 2비트 워드 값 전수 관계와 대조했다. min-plus DP의 전체 Bellman 거리와 완화 최적 경로를 저장했으며 별도 행렬 거듭제곱으로 1~28R를 모두 확인했다.

| 라운드 | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 | 20 | 24 | 28 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 차분 하한 | 1 | 2 | 3 | 4 | 8 | 10 | 16 | 22 | 28 | 34 | 40 |
| 선형 FS 하한 | 0 | 1 | 1 | 2 | 3 | 4 | 6 | 8 | 10 | 12 | 14 |

모든 라운드 값과 비용 정의는 [경계 보고](bounds_ko.md)와 [기계 결과](../../research/phase3/results/consolidation.json)에 있다. 완화 최적 경로는 실제 128비트 plaintext/key witness가 아니다. 실제 최소 비용은 더 클 수 있다. 같은 수식의 임의 연속 구간에도 지원 경계는 적용되지만 이를 별도 연구 성과로 중복 계수하지 않았다.

비트 모델은 S-box의 정확 DDT 비영 관계와 L32를 사용하고 FM의 공유 y·동일 key·두 모듈러 덧셈·AND를 원래 값으로 계산한다. S-box 전후 값 일관성을 잊는 투영은 실제 관계의 상위집합이다. 로컬 함의 방향과 carry/AND 항등식을 도출하고 작은 공간 전수로 대조했다.

2/3/4/6/8/12/16/20/24/28R에서 `cost < word_bound+1`을 각각 시도했다. solver 제한은 사전 등록한 2초이며 모델 생성·직렬화까지 포함하는 질의 프로세스에는 90초 상한을 적용했다. 이 실행의 차분 10질의는 모두 timeout으로 **추가 하한을 확보하지 못했다**. timeout을 UNSAT나 공격 부재로 바꾸지 않았다.

저라운드 미고정 정확 최적화 1/2R도 2초 내 해결하지 못했다. 별도 고정 양성 대조는 SAT이며 실제 C·독립 Python·독립 Boolean 회로의 S 입력 계수로 재실행했다. 활성 비용은 1R=1, 2R=16이다. 후자는 최솟값 주장이 아니다.

2/3/4R의 등록 16입력 공간에서는 출력차분별 정확 계수와 경로 weight를 비교했다. 별도의 4비트 S(S(x) XOR k) 전수 대조에서 고정키 확률과 Markov 부품곱의 불일치를 확인했다. 중간 키를 독립 균등하게 평균한 경우에는 DDT 행렬곱과 일치했다. 이 전제를 실제 FM/SHAKE 일정에 옮기지 않았다. DDT 최대 4/16과 활성 수를 곱해 고정키 전체 차분 확률을 주장하지 않는다.

## 선형 전파와 hull

XOR 갱신의 정규화 Walsh 관계는 `b!=d이면0`, `b=d이면 C_F(a XOR c,d)`다. source/target을 실제 순서에 맞게 매핑했다. FS 가역성 조건은 FM에 적용하지 않았다. L 전치·역전치와 회전 마스크 방향을 기저 전체에서 확인했다. 선형 워드 DP는 차분 DP와 별개이며, FS 활성 니블만 비용으로 계수하고 FM 내부 비용은 0으로 완화했다.

비트 모델은 FS LAT와 fan-out 마스크 XOR를 보존하고 FM은 명시적 불투명 관계로 완화했다. 2/3R의 SAT assignment는 모든 제약을 재평가하고 정수 마스크로 독립 확인했다. FM의 실제 Walsh 값·부호를 확보하지 않은 완화 경로다. 나머지 8질의는 timeout이었다. 따라서 28R의 FS 하한은 14로 유지했다.

고정키에도 Walsh 행렬 합성은 모든 중간 마스크에 대한 합으로 정확하다. 한 FS 함수의 계수는 키 부호와 8개 S-box 계수의 곱이며, 비영 S-box LAT의 절댓값은 최대 1/2다. FM 계수는 정의상 절댓값 1 이하다. 따라서 **명시한 shear 단위 Walsh 확장의 단일 항**은 `2^(-활성FS니블수)` 이하이고 28R에서는 `2^-14` 이하다. 전체 hull에는 많은 항이 더해지거나 상쇄되므로 이 값을 전체 암호 상관·보안 비트로 쓰지 않는다.

6비트 합성 회로의 전체 Walsh 행렬 합성과 부호 상쇄를 전수 검증했다. 실제 4변수 공간에서도 AC와 제곱 Walsh 합의 유한 항등식을 확인했다. 이는 전체 128변수 상관이나 split 중간값 독립의 증명이 아니다. 독립키 평균 제곱 상관 정리의 전제를 실제 SHAKE 일정에서 입증하지 못했으므로 ELP 안전성 경계를 제시하지 않았다.

## 대수 차수와 정확 ANF

S-box ANF의 차수 2/3/3/3과 Boolean carry 다항식을 독립 진리표 변환으로 확인했다. 차수 상계는 XOR의 최댓값, 곱의 차수 합과 변수 지원 합집합 크기의 최솟값을 사용한다. 키 비트는 고정 상수다. 전체 가역 라운드 출력 좌표의 균형성에서 일반 상계 127을 적용하며 FM 중간값에 이를 잘못 적용하지 않았다.

정/역 최대 상계는 2R에서 127에 닿았고, 정방향 모든 좌표의 상계는 4R부터 127이다. 실제 차수 포화나 충분한 라운드 수를 증명한 결과가 아니다.

| 활성 변수 d | 구조·키·기저 | prefix당 사례 | 28R에서 본 좌표 차수 범위 |
| ---: | --- | ---: | --- |
| 4 | 8구조 × 4키 × 2기저 | 64 | 0~4 |
| 8 | 8구조 × 4키 × 2기저 | 64 | 6~8 |
| 12 | 8구조 × 4키 × 2기저 | 64 | 10~12 |
| 16 | 4구조 × 2키 × 1기저 | 8 | 15~16 |

prefix는 1/2/3/4/5/6/8/12/16/28R이다. 합계 2,000사례의 전체 `2^d` 값을 열거해 128개 좌표 ANF, 차수, 최고차 항과 계수, XOR 합을 계산했다. 모든 역 Möbius가 원래 진리표와 일치했고 d4/d8의 모든 계수를 별도 부분집합 parity로 대조했다. 각 사례의 최고차 항 일부와 모든 full-cube 계수도 독립 계산했다. 4,000블록은 독립 Python prefix와 직접 대조했다.

한 제한 공간의 차수는 같은 키 전체 함수 차수의 하한을 준다. 모든 키·기저의 정확 차수가 아니다. 전체 128변수 ANF를 전개하지 않았다. 자세한 상계·지원 벡터와 압축된 사례별 witness는 [대수 보고](algebraic_ko.md), [정확 사례 결과](../../research/phase3/results/subspaces.json)에 있다.

## 단항식·적분과 양방향 후보

실제 단항식을 포함하는 downward-closed 지원을 maximal antichain으로 표현했다. XOR 상쇄를 무시하고 Boolean 곱의 변수 OR를 사용하며 큰 집합은 더 넓은 지원으로 완화한다. 로컬 포함성은 수학적으로 도출했고, S-box 출력 단항식 곱 16종, 작은 carry/copy 회로와 잘못된 XOR·곱 변형을 검사했다. 별도로 3변수 Boolean 다항식 모든 쌍의 XOR/AND 131,072연산을 전수 검증했다.

이는 완전한 bit-based division-property 최적화가 아니라 명시적인 지원 과대근사다. 단순 degree 상계로는 배제할 수 없는 변수 조합을 배제하는 합성 대조도 제공한다. 경로가 가능하다는 결과가 실제 계수 1을 뜻하지 않는다.

등록 36질의는 4/5/6/8/12/28R × d8/d12/d16의 워드/분산 각 1구조, 출력 bit0이다. 216개의 정확 제한 공간 결과와 모순이 없었으며 새 full-cube 항 배제 후보는 0개다. 모든 128좌표나 모든 구조에서 적분이 없다는 결론은 아니다.

4/6/8/12R의 차분·선형 각 4지원쌍, 총 32개 양방향 접합은 모두 완화 모델에서 양립했다. 이는 실제 경로나 비영 hull의 존재 증명이 아니다. 모든 필요한 지원 경로를 배제하지 않은 상태에서 한 trail 부재로 zero-correlation을 주장하지 않았다. 새로운 boomerang split/switch 근거도 확보하지 못했다.

후보 확증은 실제 제외 관계와 공격자·데이터 모델을 먼저 확보해야 한다. 이번에는 후보가 없어 A/B·추가 복제·28R 공격 확증을 `not_run_gate_unmet`으로 남겼다. 이를 실험 성공이나 전라운드 음성 결과로 세지 않았다.

## 키 일정과 28R 설정 평가

[키 모델 검토](key_models_ko.md)는 실제 SHAKE에 입력되는 전체 마스터키, MITM 분할, 대수 시스템 크기와 관련키 가정을 분석한다. 독립 master 분할·새 대수 단순화·유용한 실제 관련 master 관계를 도출하지 못해 후속 공격 실험은 미실행이다. 3,584비트 자유 일정과 최대 2^256개 실제 일정의 집합을 동일시하지 않았다.

28R은 라운드에 따른 지원 비용 증가라는 구조적 근거를 갖지만, 현재 경계는 FM 내부를 많이 완화하며 전체 differential/hull·실제 키 공격 강도를 정당화하지 못한다. `28-현재 공격 최대2`를 안전 라운드 수로 해석하지 않는다. 일부 확장키 복구는 마스터키 복구가 아니다. 공격별 적용 범위와 공백은 [보안 여유 평가](margins_ko.md)에 정리했다.

## 재현과 실제 자원

별도 Python3.12 환경에 기존 2차 pin을 설치했고 추가 solver 의존성은 없다. 이 기록은 GCC14.2.0, OpenSSL3.5.10, Python3.12.16, Z3 5.4.1에서 생성됐다. [manifest](../../research/phase3/results/manifest.json)는 깨끗한 실험 커밋 `7538e2001ed4b8ce4a7583e823d721c01f0ffa07`, 재귀 연구 코드·모델·등록·규범·빌드/CI 설정·실행 바이너리의 hash와 단계별 원본/관측 hash를 보존한다.

해당 full은 **75.209초**, 50ms 표본 기준 전체 프로세스 RSS 최고 **517,713,920바이트(약494MiB)**였다. actual worker는 1개, solver는 총 24질의다. 이전 작업 트리 실행과 깨끗한 체크아웃의 17단계 결정적 관측 hash가 모두 같았다. solver의 timeout과 유동적인 assignment는 원본에 보존하고 결정적 관측 비교에서 분리했다.

6시간·8GiB·최대4worker·solver 최대256질의 상한을 자동 연장하지 않았다. 새 필수 계산은 solver보다 먼저 수행했다. 실제 초기 1/2차 기준선 실행과 최종 인수 비용은 위 신규 캠페인 시간과 별도로 기록한다. 제품 코어 벤치마크로 연구 시간을 산출하지 않았다. RSS 감시는 샘플링이며 cgroup 수준의 순간 상한 증명이 아니다.

대형 SMT/JSONL은 ignored build에 생성하고 결과에 크기·hash·재생성 명령을 둔다. 압축 사례별 ANF witness와 소형 결과는 저장소에 있다. 자동 resume는 없고 원자 checkpoint는 증거다. 출력 디렉터리 재사용과 중복 집계를 거부한다.

```sh
python3.12 -m venv build-phase3-env
. build-phase3-env/bin/activate
python -m pip install -r research/phase2/requirements.txt -r research/phase3/requirements.txt
cmake -S . -B build-phase3 -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_PHASE2=ON -DCRYPTO_BUILD_PHASE3=ON -DCRYPTO_BUILD_BENCHMARKS=ON -DPython3_EXECUTABLE="$(command -v python)"
cmake --build build-phase3 --config Release --parallel 4
ctest --test-dir build-phase3 -C Release --output-on-failure
cmake --build build-phase3 --config Release --target phase3-smoke
cmake --build build-phase3 --config Release --target phase3-full
cmake --build build-phase3 --config Release --target phase3-verify
```

재실행할 때는 존재하지 않는 새 work 경로를 지정한다.

```sh
python research/phase3/run.py --driver build-phase3/phase2_oracle --profile full --work build-phase3/replay-02
```

Windows/MSVC 다중 구성에서는 `--config Release`를 쓰고, 직접 호출할 oracle 경로는 `build-phase3/Release/phase2_oracle.exe`다. 3차 solver를 실제 검증한 환경은 Linux/Python3.12이며 다른 OS의 기존 제품 CI와 구분한다.

CI는 작은 모델·ANF·DP·변조 거부·smoke/verify를 수행하며 6시간 캠페인을 매 push에서 실행하지 않는다. ASan의 shadow 예약과 연구 worker의 가상 주소 공간 상한이 충돌하므로 감독 pipeline의 smoke/failure-path 테스트는 Release에서 실행한다. sanitizer 구성에서는 이 1개를 제외하고 기존 C oracle 회귀와 새 순수 Python 증거 테스트 3개를 실행한다. LSan 결과는 ASan/UBSan과 구분해 최종 인수 기록에 남긴다.

## 방법의 출처와 적용 범위

- [Wide Trail Design Strategy](https://cs.ru.nl/~joan/papers/JDA_VRI_Wide_2001.pdf)는 구조 경계 방법의 참고 자료다. SPN/key-alternating 구조의 결론을 FM에 그대로 적용하지 않았다.
- [MILP-based automatic differential search for LEA and HIGHT](https://doi.org/10.1049/IET-IFS.2018.5539)는 상수 덧셈과 일반 덧셈의 전제를 구별하는 참고 자료다. 본 모델은 공유 값을 유지한 bitvector 관계를 사용한다.
- [Clustering effects and active S-boxes](https://link.springer.com/article/10.1186/s42400-025-00427-9)는 trail/hull 및 키 모델 구별의 참고 자료다. 해당 논문의 SPN 분석 결과를 Interlock의 결과로 사용하지 않는다.
- 등록한 division property 참고 문헌은 원문 접근에 제약이 있어 해당 정리의 적용을 주장하지 않는다. 본 연구의 지원집합 포함성은 명시한 Boolean 연산의 귀납과 유한 대조로 직접 도출했다.

재설계·제품화·4차 연구는 진행하지 않았다. 확보한 수치와 모델별 증거, 명시한 미해결 범위로 이번 연구를 마감한다.
