# 3차 연구 진행표

시작 기준 `4c91a20b08b91ed2c21720be68926469f0435db6`, 기존62커밋 보존. 28개 순차 작업 및 필요한 수정만 추가한다.

| 번호 | 제목 | 상태 | 증거 / SHA |
| --- | --- | --- | --- |
| 01 | `docs: define phase-three structural research protocol` | 완료 | `d6f0e4de17776e301186da481b536b21b6ab4636` / 기준HEAD62커밋 일치·규범불변·필수28R/조건부공격·증거등급/예산·28단위 확정
| 02 | `test: freeze completed cryptanalysis baselines` | 완료 | `c24ebbc26755d4c829f3d976cba0584252425fa4` / 기존163파일 동결·원래53manifest유지·62이력보존·Release35/35·1차6/2차18단계 full 관측재현
| 03 | `feat: register bounded structural analysis experiments` | 완료 | `a74d655cb3ce466704b089d07f50184064dd466a` / 실행전28구조·2000전수사례/8038400블록·차분/선형각10threshold·36단항식질의·키/예산/gate 고정
| 04 | `feat: integrate private structural research targets` | 완료 | `6e002b8b4211c685ccb05367cbcde1e59dffcfd5` / 3차 private target·6h/8GiB 감독·원자checkpoint·부분실행상태·동결oracle 재사용·새도메인 prefix 정역대조
| 05 | `feat: derive differential word transition bounds` | 완료 | `1e693d72999c3188ebf4fffc34af042364e931aa` / FS가역/FM완화·순차XOR·비영불변식·15지원전체전이·독립2비트word전수 및 L32rank32 대조
| 06 | `feat: calculate differential activity across all rounds` | 완료 | `811a9bec0b866ce53f7bc596427a6cffffc8ba1e` / 1..28R min-plus 경계·완화최적경로/Bellman인증·별도행렬거듭제곱 전체재계산; 실제상계로 해석금지
| 07 | `feat: encode carry-aware differential propagation` | 완료 | `2b040a9fac40529ef56659f67dc8ee433cf8e4de` / DDT필요조건·FM공유y/동일key·두carry덧셈/AND·순차비트모델·4비트carry/AND전수/오류변형검출·과대근사함의
| 08 | `feat: optimize registered differential activity bounds` | 완료 | `de4c6d053d9bbfcafa101174f2b96bf8ddccad5f` / 등록10라운드 threshold 전부시도·SMT크기/hash/압축생성명령·모델생성포함90초격리; 모두2초timeout, 경계강화미확보·기존하한유지
| 09 | `test: validate concrete differential paths and weights` | 완료 | `77cf6af5567f8a290ded4c668acf9974544568ed` / 실제4키×28R활성추적/C-Python·2/3/4R16입력전수·toy고정키vs독립키평균 확률대조·unpinned최적화미해결·사전개정pinned SAT정역재실행
| 10 | `docs: report differential bounds and probability assumptions` | 완료 | `3edc8a49f6175bcd3951ec5134a55d55c9bebf17` / 전라운드하한표/함의/Bellman논증·10강화timeout/2정확최적화미해결·pinned양성대조·고정키/Markov평균/trail-hull 구분보고
| 11 | `feat: derive linear masks for ordered xor updates` | 완료 | `e86829defacfe08a1932a974e52f5746b76d92c5` / Walsh XOR갱신관계2비트진리표전수·source/target순서·L전치/역전치·회전mask방향기저전수·FM가역성오류대조·부호LAT
| 12 | `feat: calculate linear activity across all rounds` | 완료 | `326cb7fc7655771dcb46fcc112b72c9ef7def50d` / 별도선형15지원DP1..28R·FS마스크비용/FM비용0·순차source갱신/재배열·독립2비트전수/행렬거듭제곱
| 13 | `feat: encode and optimize linear propagation bounds` | 완료 | `33aab64b1735508cd39ede476e0fc7c13f736371` / FS LAT/L전치·순차fan-out mask결합·FM불투명과대근사로등록10라운드threshold실행·SAT완화경로/timeout/조건부하한 구분
| 14 | `test: distinguish trail correlations from linear hulls` | 완료 | `413e9f42c10731821ef23b2a7767408b3a60dab9` / 6비트합성대조4096개정확Walsh합성·양/음trail상쇄/hull0 확인·16key전LAT부호shift 검증; 실제후보확증은후속gate
| 15 | `docs: report linear bounds and key-model limitations` | 완료 | `dbefca6be9ccecb3fbd0f31c9c3d8509df90c0f2` / 차분/선형전라운드경계비교·고정키Walsh단일항2^-A_FS도출과28R2^-14범위·hull/ELP/SHAKE 전제미입증 구분
| 16 | `feat: derive algebraic component representations` | 완료 | `db400eff599cdd1ab3787c4ae67cfe0d1635230d` / Sbox정확ANF2/3/3/3·Booleancarry정확다항식/진리표Möbius 독립일치·멱등/상쇄·32비트FS/FM/정역회로 참조대조
| 17 | `feat: calculate algebraic degree bounds across rounds` | 완료 | `610f9c277b8f3692dd314aa59b61685d9947e253` / 정/역0..28R128좌표의 차수/변수지원 상계·분포/포화 저장·key차수0·Boolean지원합집합/균형127조건; 실제차수와구분
| 18 | `feat: measure exact degrees on registered subspaces` | 완료 | `9e6ae2a9308fe701943207c325f3e495135884f5` / 등록2000사례/8038400블록 전수·128좌표정확ANF/최고항/XOR·역Möbius/독립부분집합parity/4000Python블록대조·압축사례와hash 보존
| 19 | `feat: encode sound monomial propagation constraints` | 완료 | `68da3f97ed7953d33db73d0c1220debc519d7644` / 건전한downward-closed단항식/공유copy/Boolean곱·Sbox출력곱16관계전수·carry/XOR오류대조·등록36질의/216정확공간비교
| 20 | `test: verify higher-order integral candidates` | 완료 | `4fc7d91891ea08692ba944e016b3394bba634ae9` / 216정확공간과단항식예측/최고항일치·신규적분배제후보0이므로새키확증미진입·상계/제한정확차수/전수검증범위보고
| 21 | `feat: evaluate bidirectional structural candidates` | 완료 | `1ec5f3db9888fda22c49a71d3d92467974aa774f` / 4/6/8/12R각4지원쌍D/L양방향32접합·독립경로계수와일치·사전개정유한AC/Walsh제곱관계·신규boomerang근거미확보
| 22 | `docs: evaluate key-schedule attack assumptions` | 완료 | `55faeec53ea6d1c4151a0634e2f8a13b400b4d1d` / 실제전체master SHAKE입력·MITM독립분할미확보·r별대수state/Sbox/carry계수·related-master가설미확보; 후속key실험미진입
| 23 | `test: validate structural candidates on independent samples` | 완료 | `50456f7867368ccd56cb276f859f5b4a75359bc9` / 32접합/36단항식질의의실제후보0 검증·위조후보/미평가재분류거부gate·A/B/28R확증미진입과음성결과분리
| 24 | `feat: consolidate full-round structural evidence` | 완료 | `008dc5d137ab0d9d7005d07b07f98760839346b3` / 28R필수D/L지원/비트질의·정역차수·200개정확공간·6단항식질의통합; 모든라운드JSON/미해결/조건부공격 분리
| 25 | `docs: assess round selection and cryptanalytic margins` | 완료 | `7f87de7855a3d89d1258638c7c67a31dd1b39cf7` / 공격모델/비용/전라운드필수결과/미해결 종합·28R확산근거와미정당화범위·명목키길이/최대공격라운드차이의과장방지
| 26 | `test: verify structural evidence independently` | 완료 | `7538e2001ed4b8ce4a7583e823d721c01f0ffa07` / 독립전이/Boolean3변수연산131072전수·위조경계/최적화cost/누락사례/순서오류거부·full17단계77초·Release39/39·별도3차CI
| 27 | `docs: publish phase-three structural cryptanalysis report` | 완료 | `417051c1a236284c2e56e081b01470ce27640da0` / 깨끗한26커밋17관측동일·75초/494MiB·2000정확사례/20미해결/조건부미진입을한국어종합보고·영/한README 연구기능안내
| 28 | `test: verify phase-three clean-checkout acceptance` | 완료 | 새checkout27 기존1/2차full·3차smoke/full/verify 관측일치·Release39/39/ASanUBSan38/38·설치격리/Python없는제품·SMT24hash 검증; 발행SHA재확인
