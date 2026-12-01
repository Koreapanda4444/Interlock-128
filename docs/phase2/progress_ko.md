# 2차 연구 진행표

기준: `0df38076c5eb682e1dac1685cdfb8e4a176986d1`. 1차 이력33개 보존. 2차01~26 전체 구현·연구·검증·커밋·푸시 승인. 푸시 사이 인위적 대기 없음. 제품 수식/코어/KAT 보존. 최종 자기 SHA는 인계 응답에 기록한다.

| 번호 | 제목 | 상태 | 검증 / SHA |
| ---: | --- | --- | --- |
| 01 | `docs: define phase-two research protocol` | 완료 | `cfb76d79d4d4cf53369700b60a63bb7b9a93bfe5` / 질문·고정코어·필수/조건부 gate·표본/가설군·통계·4h/8GiB/64solver 상한 및26단위 고정
| 02 | `test: freeze first-phase baselines` | 완료 | `7697543c16758a1e2583903bde09c6625fb5a39d` / 1차53파일 hash 동결·변조거부; Release23/23·1차full6단계21.58초 재실행·모든 수치/후보/cohort 동일
| 03 | `feat: add batched research oracles` | 완료 | `628b8cd2a5f4019820e3110eb1609ac50e669d7a` / 연구전용 master/free 정역 batch·요청당 일정1회확장·0..28 Python/legacy 대조696블록·잘못된입력거부; 4/5/6/8/28R 실제 I/O포함 처리량3표본
| 04 | `feat: register experiments and resource budgets` | 완료 | `f74652e3d001e5ec2de346d2f6e7b74a38b33e73` / seed/domain/키구획·표본분리·정확binomial검정력/Holm·재귀hash·원자checkpoint/중복거부·시간/RSS감시 구현; foundation/0예산incomplete 검사·연구CI 추가
| 05 | `feat: map round dependencies` | 완료 | `99e0f6729fc430812e533d109f49ca0aa474ebda` / 순차갱신·두 덧셈 carry·동일키 AND·회전/재배열의 건전한 지원상계와 비트 의존성; 2R/3R 기준재현·270개 C 포함성검사; 확률/필수의존 주장 제외
| 06 | `feat: encode exact round bitvector constraints` | 완료 | `1ba0cec378401ccd65435f2977bd65eb60db2774` / Z3 32-bit 원래값쌍 정확FS/FM·두 modular add/AND·정역라운드·고정SHAKE/자유키 모델; 독립 Python/C와179개 Sbox·carry·0..28 경계/KAT 대조 통과
| 07 | `test: cross-validate constraint witnesses` | 완료 | `b7e34fee98b9ec8e4c9b65a65c598d9011868240` / 실제 SAT witness C/독립 Python 재실행·잘못된 출력 UNSAT 대조·10개 변조 출력 거부·옛 c를 쓴 순차갱신 오류 검출·자유키 실현성 분리
| 08 | `feat: probe bounded impossible differentials` | 완료 | `8954ea4de659c712c1e1604ff61761c2de9c88df` / 정확 반례존재12질의: 2R/3R 자유/고정키 UNSAT4개·4/5/6/8R 실제구체 반례 SAT8개 C/Python재실행; SMT원문압축/hash·가정·solver버전·증명checker미실행 보존
| 09 | `docs: report exact-model assumptions and limits` | 완료 | `2b143504d214e28201e2895a87cea1cb26e6d9b4` / 자유/고정 master 양화범위·2/3R 조건부 UNSAT·4~8R pinned SAT의 존재반례 해석·실제4R PC/key 예시·proof checker 미실행 및 공백 명시; SMT 압축/hash 복원 확인
| 10 | `feat: register multibit differential families` | 완료 | `c41145a16decd94e6f27b8f79992e298dba25d7c` / 중복없는134차분·166사건·711808가설·동률/선정/A/B규칙을 표본 전 JSON 고정; 직렬화·정확 귀무확률·가설/도메인namespace 검사
| 11 | `feat: search bounded differential candidates` | 완료 | `308892f1bfe8fc11dbccd9aa3017d62ce00bf0ef` / 4/5/6/8R×134차분×8키×1024쌍=4390912쌍·711808사건가설 전부 탐색/Holm·원시계수 hash·라운드별후보4개 고정; 반복 원시계수/선정 동일·166사건/unsigned-zero 회귀
| 12 | `test: reproduce differential candidates independently` | 완료 | `9e6a1d642dd282b59808929e17eef68deb6f228b` / 후보4개고정 A4×16384·B64×16384 분리·사전 power/Holm·평문겹침0·새key/표본검증·원시hash검사; 관심효과 재현없음, 복제gate미진입; 약키/반대상관 부호 단위대조
| 13 | `feat: probe small integral structures` | 완료 | `12fbee853320b7666554248a3751547a192ef64e` / 4/5/6/8R×8개16/256입력구조×8키×4기저=1024구조139264블록 전수·XOR/합·0R대조; 표본키/기저 범위와 조건부 새기저/새키 검증 분리
| 14 | `docs: classify differential and integral evidence` | 완료 | `27c931ba6d6e59fc14a925f5def8d750ec3355d6` / 정확상계/모델조건부/구체반례/통계탐색/A4·B64검증/1024구조전수/미진입을 분리한 한국어 보고; 작은효과/모든키/전체공격에 대한 부정 금지
| 15 | `feat: screen registered linear masks` | 완료 | `6644591b3fd6e89834d3f041accb46c79894f945` / 384마스크쌍×4라운드×8키=12288가설·키별부호rho 및 불편rho²/귀무1/n 보존·전체Holm·후보4개고정; 독립scalar384대조·±1상관/유한표본bias 대조
| 16 | `test: validate key-dependent linear correlations` | 완료 | `e96c63a09b483800c29640fa995257f0534476f2` / 선형후보4개 A4/B64 새자료검증·키별부호rho/제곱bias/구간·power/Holm 보존·부호일치 요구/풀링 없음; 관심효과 재현없고 추가복제 미진입
| 17 | `feat: construct bounded boomerang experiments` | 완료 | `5c897d46b11baf10049abae1119a137f72a506c0` / CCA 정역 quartet·퇴화/중복 query 제외/비용분리·0R대조·1/2/3R 독립E/D검사·Sbox BCT전수; 0/1/2/3/4/5/6/8R 각8키×1024시도·희귀성공률 임계값 사전등록
| 18 | `test: verify boomerang and subkey-recovery candidates` | 완료 | `f980ef6cf2f1ffe26e56aae28bc7ddb37d748f6d` / 2R CCA A1/B16/복제8 재현·2R k3 후보필터/다중차분32키32비트복구·정보경계 검증; CI 중간실행 누적 제한은 별도fix
| 19 | `docs: compare attack families and search gaps` | 완료 | `4ce6c899e940c994e5d04f138f905bd73e628487` / 차분/적분/선형/CCA boomerang/1R·2R확장서브키의 가정·질의·결과 비교; 새2R결과/전체trail-hull·관련키·4R+복구 공백과28R미연결 구분
| 20 | `feat: validate candidates with master-key schedules` | 완료 | `510306e9a886c710d80789cd2e46a30e72b19f03` / 32마스터키112워드 C/Python/BV확장 대조 및8prefix actual/free 동치·SAT8개 실제SHAKE 키0실현·56개2R서브키target 재확인; 자유키 일반실현성/독립SHAKE provider 주장 없음
| 21 | `feat: evaluate registered full-round hypotheses` | 완료 | `1f2c17b2bfda5cb5266ef747c6e7cedf98c0316c` / 8R의독립A/B관심효과+적용가능구조근거 gate 평가·pinned/저라운드/미확증거부 대조; 후보없음으로28R가설0·not_run_gate_unmet, 전라운드음성/안전성 주장 안함
| 22 | `test: independently validate full-round findings` | 완료 | `beeb4693e7ebde2067fc36c4e98bfdcc06f1e095` / 조건부 새키/새자료28R 전블록 독립Python/별도scalar사건·power/Holm 검증경로 구현; 166+55독립predicate 대조·실제후보없음 분기0검사로 기록, 성공/음성 미계수
| 23 | `feat: estimate attack time data and memory costs` | 완료 | `094d199b100eb56fec90b4e5dc76c093e782959e` / 실제 공격질의/후보상자/오프라인/전처리/메모리 분리 완료; 추가fix는 이전선정질의 포함 귀무상계와 실패JSON 보강·최종 full 재실행 완료: 원시계수·복구·독립검증 동일
| 24 | `docs: record negative and unresolved findings` | 완료 | `aae79aca32ce1a3386cf862a5d9f0ee0e2b0333a` / 검출/관심효과 미재현·탐색 검정력 한계·적분 표본관측·boomerang3R+성공0·unknown/timeout/조건부미진입·28R미검사를 기계판정/한국어로 분리
| 25 | `docs: write phase-two cryptanalysis report` | 완료 | `a40901d5ba36c9baf693c840ae365cc931e782e0` / 18단계 full과 보수적 상계 재실행·원시계수/복구/CCA 관측 동일 확인; 통합 한국어 보고서·실행명령·재귀hash/단계추적·축소공격과28R미검사 구분
| 26 | `test: verify phase-two clean-checkout acceptance` | 완료 | 새 checkout25 Release34/34·ASan/UBSan33/33·1차6단계/2차18단계 full 관측 전부재현·제품설치/연구단독 통과; 최종 Release35/35·증거변조거부/부분실행상태 보강, 발행SHA 재검증

추가 수정: 중간 커밋마다 쌓이는 CI가 최종 인수를 지연하지 않도록 두 workflow를 workflow/ref별 최신 실행으로 제한했다. 대체된 실행의 cancelled는 코드 실패나 성공으로 세지 않는다. 이 수정은 제품/연구 수식을 바꾸지 않는다.

CI 자원 제한 수정 SHA: `0ec920b204874dad91c338627a39ba970adfdd78`. 계획26개 외 추가fix이며 대체된 중간 CI와 최종 CI를 구분한다.

추가 수정: 후보선정의 이전 질의까지 보수적 TV 상계에 포함했다. 전체 등록 질의상한2^28을 oracle에서 제한하고 검정력에도 같은 보정을 적용했다. 임계값을 완화하지 않으며 최종 full에서 원래 계수·독립검증 결과를 재현 확인한다. 초기화 전 worker 실패의 JSON 상태도 failed로 보존한다.

통계 상계 보강 SHA: `262d3b407f6fd88d51d6e19cda9f07f3d4e7ce63`. 계획26개 외 추가fix는 총2개다.
