# 3차 구조 분석 연구 규약

입력 명세: Interlock-128_Phase3_Research_SPEC(1).md (개정1.0, 2026-12-04). 입력 SHA-256: `fc15af69eb09fa778ff1e2df15e486ae2fc5cf20120ba8bc0698875ff58b856c`.

시작 main `4c91a20b08b91ed2c21720be68926469f0435db6`, 기존62커밋. 규범 정의는 ../spec_ko.md. 제품·테스트·1/2차 코드/등록/결과는 동결한다. 변경 허용은 CMakeLists.txt의 연결, cmake/Phase3.cmake, 새3차 경로와영/한 README 안내뿐이다. 기존 workflow는 유지한다. 공개API/알고리즘/기존결과/이력을 바꾸지 않는다.

필수: 차분/선형 15비영 지원의 독립 min-plus DP 1..28R, 등록 비트 강화 질의, 정/역대수 상계0..28R, d=4/8/12/16 정확 부분공간 ANF, 4/5/6/8/12/28R 단항식 질의, 양방향 접합과 키 가정 검토, 새 checkout 재현. 조건부: 실제키 적용근거를 확보한 신규 공격후보만 A/B/복제 및28R 확증으로 진입한다. 후보가 없으면 not_run_gate_unmet이다.

증거는 exact_math / verified_bound / solver_conditional / heuristic_candidate / empirical / unresolved / not_run으로 분류한다. 실행 상태와 독립 필드다. 완화 SAT는 실제 witness나 실제 최적성 상계가 아니다. 외부 proof checker 없는 UNSAT는 조건부다. 활성수→확률·보안비트 자동환산, 단일trail→hull 대체, 상계 포화→실제차수 주장을 금지한다.

seed20261204, phase3/v1.0 NUL과 label NUL 뒤 LE32(seed,experiment_id,rounds,key,sample). discovery0..7, 새키8..23, 복제24..31. 등록 이후 관측을 보고 범위를 줄이지 않는다. 등록본에는 정확부분공간·비용·목적·키 모델·질의·시간·메모리·선정/동률 규칙을 고정한다.

smoke120초, full21600초, 프로세스 전체8GiB, worker최대4(실제순차1), solver질의당최대90초 및총256개. 기본 threshold질의는각라운드1회, 제한2초로 먼저 등록한다. SAT/unknown/timeout이면 해당 강화경계는 미해결/미확보로 남기고 반복하지 않는다. 수학적 유한DP/ANF 계산을 고비용 solver보다 먼저 실행한다. 전체예산으로 필수사례가 누락되면 incomplete, 의존성으로 미실행이면 blocked, 모델불일치면 failed다.

원자checkpoint는 증거이며 자동resume는 제공하지 않는다. 새 work 디렉터리를 요구하고중복사례ID를 거부한다. 재귀 소스·입력·등록·명세·바이너리hash, raw크기/hash와생성명령을 보존한다. 완전히 같은 관측의 시간·경로·solver직렬화는 별도 메타데이터다. 중요한 수학적 주장에는 다른 알고리즘/전수 대조를 포함한다.

28개 커밋은 진척의 단위이며 결과를 선결정하지 않는다. 실제구현/실행/해결/주장검증/조건부미실행을 나눠 보고한다. 제품화·재설계·4차연구는 범위 밖이다.
