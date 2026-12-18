# 실험 방법론

## 결정적 입력과 모델

역사적 domain·실험 ID는 입력의 일부이며 그대로 유지한다. 축소 라운드 관계·확인 계열은 seed20261118과 `Interlock-128/phase2/v1.1` NUL, label NUL 뒤 LE32(seed,rounds,family_id,key_index,replicate)를 쓴다. 구조·ANF 계열은 seed20261204와 `Interlock-128/phase3/v1.0` NUL 뒤 LE32(seed,experiment_id,rounds,key,sample)를 쓴다. key label의 나머지 필드는0이다.

탐색키0..7·새키8..23·복제24..31을 분리한다. 키 번호가 같아도 다른 domain의 실험은 입력이 다르다. 원본 등록·revision·선정 규칙은 `research/experiments/registrations`와 [증거 목록](../research/evidence/catalog.json)에 연결한다.

같은 두 상태·같은 키·공유 carry/AND를 보존하는 정확 모델과 지원·마스크·단항식의 과대근사 모델을 구별한다. 자유 일정은 실제 SHAKE 일정을 포함하나 동일하지 않다. SAT는 C/독립 Python으로 재생하고 UNSAT는 질의·양화 범위·solver버전·외부 proof 검사 여부를 기록한다.

## 선정과 통계

차분 discovery는134입력차분×166사건×4라운드×8키, 선형은384마스크쌍×4라운드×8키다. 라운드별 최소 raw-p를 고정하고 동률은 등록 ID순이다. A는 선택한 같은 키의 새16384표본, B는16개 새키의각16384표본이다. 관측 뒤 불리한 후보를 family에서 제외하지 않는다.

확증은 보수적 양측 binomial tail·Holm FWER0.05, 관심 확률차0.02(선형 |rho|0.04), 목표power0.8이다. pointwise Wilson95는 동시구간이 아니다. 이상 순열의 유한모집단 의존성은 `4q²/(2^128−2q)`의 보수적TV 항과 전체등록 block질의 상한2^28을 반영한다. quartet은 CPA+CCA이며 퇴화·중복 및 모든 oracle호출을 따로 센다. 독립키 평균 ELP의 전제를 실제 SHAKE로 옮기지 않는다.

## 구조·자원·완료

지원DP의 목적함수, ANF의 고정키, downward-closed 단항식 과대근사를 명시한다. 축소 full 상한14400초·8GiB·solver60초/최대64질의, 구조 full 상한21600초·8GiB·최대4worker/solver총256질의다. 구조 threshold는등록2초, 생성·직렬화를 포함하는 자식은90초 상한이다. 실제 순차1worker를 사용했다.50ms RSS 표본감시는 cgroup 순간상한 증명이 아니다.

원자 checkpoint는 증거이며 자동resume 기능은 아니다. 새work를 요구하고 중복ID를 거부한다. 필수사례 누락은incomplete, 모델불일치는failed, timeout은질문미해결, 조건미충족은not_run_gate_unmet이다. 구현·실행·주장 해결을 구별한다.

역사적 축소 full은70.932초·peak452808704B, 구조 full은75.209초·peak517713920B였다. 서로 다른 실행을 합친 benchmark가 아니다. 현재 배치는 결정적 회귀와 저장 증거 재생으로 검증한다.
