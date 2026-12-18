# 정확 모델과 독립 재생

이 문서는 해당 분석의 수식·모델·관측 범위를 다룹니다. 종합 판정은 [암호분석](../cryptanalysis_ko.md), 실행과 증거 확인은 [검증](../validation_ko.md)을 참고합니다.

[모델 코드](../../research/structural/bitvectors.py)는32비트 원래 상태 두 개를 같은 키 아래 계산한다. C의 Boolean ANF와 달리 각4비트 S-box를16값 If 식으로 구성했다. FM 두 덧셈은32비트 모듈러 연산이며 키 AND·중간값 공유·a/c/b/d 순차갱신·마지막회전/재배열을 보존한다. [유한 대조](../../research/results/structural/model_validation.json)는179사례와 고정 KAT·0..28 prefix·carry 경계의 독립 Python/C 일치를 기록한다. 이 검사는 모델 전체의 메타 증명이 아니다.

## 고정된 반례 존재 질의

2R은 입력 차분(1,0,0,0)에서 출력 word0이 기존 네 차분 밖으로 나갈 수 있는지 묻는다.3R 이상은 같은 입력 차분에서 출력 word1의0x001f001f 비트 중 하나라도1이 될 수 있는지 묻는다. [모든 질의·가정·SMT 원문 압축·hash·witness·재실행](../../research/results/structural/impossible.json)을 보존했다. Solver는 Z3 5.4.1이다.

| 라운드 | 키 모델 | 결과 | 양화/고정 범위 | solver 전체초 |
| ---: | --- | --- | --- | ---: |
| 2 | free_subkeys | unsat | 모든 평문·동일 자유 서브키 | 0.303 |
| 2 | fixed_master | unsat | 모든 평문·고정 SHAKE 키0 | 0.230 |
| 3 | free_subkeys | unsat | 모든 평문·동일 자유 서브키 | 0.268 |
| 3 | fixed_master | unsat | 모든 평문·고정 SHAKE 키0 | 0.334 |
| 4 | free_subkeys | sat | 구체 평문·일정에 고정한 존재 반례 | 0.553 |
| 4 | fixed_master | sat | 구체 평문·일정에 고정한 존재 반례 | 0.496 |
| 5 | free_subkeys | sat | 구체 평문·일정에 고정한 존재 반례 | 0.786 |
| 5 | fixed_master | sat | 구체 평문·일정에 고정한 존재 반례 | 0.638 |
| 6 | free_subkeys | sat | 구체 평문·일정에 고정한 존재 반례 | 0.769 |
| 6 | fixed_master | sat | 구체 평문·일정에 고정한 존재 반례 | 0.724 |
| 8 | free_subkeys | sat | 구체 평문·일정에 고정한 존재 반례 | 2.011 |
| 8 | fixed_master | sat | 구체 평문·일정에 고정한 존재 반례 | 1.474 |

2R/3R 자유 서브키 모델의 UNSAT은 인코딩과 solver가 건전하다는 조건에서 모든 평문과 동일 자유 서브키에 대해 해당 반례가 없다는 결과다. 실제 SHAKE 일정은 이 집합에 포함된다. 고정 마스터키 결과는 등록한 키0에 한정하며 SHAKE 자체를 기호적으로 풀거나 모든 마스터키를 열거한 결과가 아니다.3R의0비트는 별도로 도출한 지원집합 상계와도 일치한다.

4/5/6/8R은 C에서 관측한 구체 평문과 실제 일정을 고정해 SAT을 재검증했다. 추가 가정은 원문에 모두 들어 있다. 더 넓은 존재 질의에 대한 구체 반례로 사용할 수 있지만, 미고정 문제를 solver가 탐색했다거나 현상의 빈도를 알아냈다고 해석하지 않는다. 같은 성질의 단순 연장은 이미4R에서 깨지므로28R 공격 또는 보안 여유로 연결할 근거가 아니다.

## 실제4R 반례

- 마스터키: `28d2cd4b7fb84fab7ac6d0841a18eb7274e86935ab15dba157aa3166cba453f3`
- plaintext: `09f7d2b92e1a87438787e0e02a37b13f`
- paired_plaintext: `08f7d2b92e1a87438787e0e02a37b13f`
- left_output: `7ab96cfe5907780655ab338c90a9c98d`
- right_output: `eb877a410af05b5e9e128336c7ecaa95`
- 출력 word1 차분 &0x001f001f: `00030013`

C의 실제 마스터키 경로·자유 일정 경로와 독립 Python 계산이 같은 출력을 재현했다. SAT 값은 공격의 정보 제약이나 키 복구 비용을 자동으로 충족하지 않으며, 자유 서브키 해의 실제 키 실현 가능성은 별도로 확인해야 한다.

## 검증 수준과 미해결

UNSAT proof certificate를 생성하거나 외부 proof checker로 검사하지 않았다. raw SMT와 SHA256을 남겨 같은 버전에서 재실행할 수 있다. SAT witness는 두 별도 구현으로 재실행하며 변조 출력·잘못된 순차갱신·잘못된 master 일정의 오류를 거부한다. 무작위 교차검사만으로 근사 모델의 건전성을 주장하지 않는다. 이번12개 질의는 모두 sat/unsat으로 종료됐고 unknown/timeout은 없었다. 다른 차분·다른 출력 사건·관련키·모든 공격군은 이 결과가 답하지 않는다.

자료: [Z3 비트벡터 의미론](https://microsoft.github.io/z3guide/docs/theories/Bitvectors/). 특정 전체 암호의 보안성을 보증하는 자료가 아니다.
