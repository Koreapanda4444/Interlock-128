# 구현·연구 인계

## 완료 범위

Interlock-128의 1·2차 연구를 완료했습니다. 규범 사양은 [spec_ko.md](spec_ko.md)이며 128비트 블록·256비트 키·28라운드, 도메인·직렬화·KAT·공개 API와 연구 증거를 유지했습니다. C11 라이브러리, 독립 Python 대조, 실패·버퍼·수명·동시성 검사, 설치 소비자, 제한된 암호분석과 측정 자료를 제공합니다.

| 문서 | 내용 |
| --- | --- |
| [build_ko.md](build_ko.md), [api_ko.md](api_ko.md) | 빌드·설치·외부 소비자, 소유권·출력 보존·오류 계약 |
| [validation_ko.md](validation_ko.md), [sanitizers_ko.md](sanitizers_ko.md) | 독립 대조와 실제 계측 범위 |
| [implementation_audit_ko.md](implementation_audit_ko.md) | 생성 코드·비밀 접근 검토 범위 |
| [security_ko.md](security_ko.md), [phase2/report_ko.md](phase2/report_ko.md) | 1·2차 결과·질의 가정·계수·witness |
| [benchmark_ko.md](benchmark_ko.md) | 실측과 비교 조건, 기존 코어 유지 판단 |
| [acceptance_ko.md](acceptance_ko.md), [phase2/acceptance_ko.md](phase2/acceptance_ko.md) | 각 연구 시점의 인수 소스·검사·실행 자료 |

## 확인한 결과

1차의 1라운드 k0/k3 복구는 확장 서브키 64비트이며 마스터키 복구가 아닙니다. 2차에서는 실제 SHAKE 일정의 32개 시험 키에서 키당 선택평문 512회로 2라운드 확장 서브키 한 워드 32비트를 복구했습니다. 2라운드 boomerang은 암호화·복호화 오라클을 사용하는 별도 모델에서 새 표본·새 키로 재현했습니다.

기존 2·3라운드 성질의 단순 확장에는 4라운드부터 구체 반례가 있습니다. 등록한 4·5·6·8라운드 차분·선형 후보는 확인 표본에서 관심 효과를 재현하지 못했습니다. 28라운드 공격의 진입 조건을 만족한 후보가 없어 해당 분기는 미실행이며, 공격 부재나 안전성 증명으로 세지 않습니다. [full 요약](../research/phase2/results/full-summary.json)에 단계별 원본·관측 해시와 수행량을 보존했습니다.

스칼라 ANF 후보는 정확성을 유지했지만 일관된 성능 이득을 확보하지 못해 기존 코어를 유지했습니다. AES 실측은 호출 단위·가속 조건이 다른 성능 참고이며 동일 안전 강도 비교가 아닙니다.

## 최종 정비 검증

2026-12-04 정비는 연구 마감 소스 `9e2f297d5fa160e72fdc17d2d73774ba65c54f16`에서 시작했습니다. 암호 코어·공개 헤더·규범 명세·벡터·연구 실행기·결과는 수정하지 않았습니다. 영어 기본 README와 별도 한국어 README를 작성하고 완료 결과·API·재현 자료를 연결했습니다.

Linux GCC 14.2.0 / OpenSSL 3.5.9에서 1·2차 연구·벤치 옵션 ON Release CTest 35/35와 ASan·UBSan 35/35를 통과했습니다. 후자는 `detect_leaks=0`이며 기본 LSan 실행은 실제 ptrace 오류로 차단되어 로컬 누수 검사 성공으로 기록하지 않습니다. CTest에는 53개 동결 파일, 저장 증거 무결성·변조 거부, 독립 C/Python 대조, 설치 prefix 이동·외부 소비자·비공개 심볼 격리가 포함됩니다. 장시간 full 캠페인을 재실행하거나 저장 결과를 덮어쓰지 않았습니다.

연구 마감 SHA의 [portable CI](https://github.com/Koreapanda4444/Interlock-128/actions/runs/46721438677)와 [2차 CI](https://github.com/Koreapanda4444/Interlock-128/actions/runs/46721438577)는 성공했습니다. 정비 커밋의 원격 실행은 해당 HEAD의 [Actions](https://github.com/Koreapanda4444/Interlock-128/actions)에서 구별합니다.

배포 라이선스는 소유자가 선택하지 않은 상태이며 의존성 라이선스는 별도로 적용됩니다. 구현 일치·한정된 기계어 검토·축소 라운드 관측은 전체 암호의 안전성 승인이 아닙니다.
