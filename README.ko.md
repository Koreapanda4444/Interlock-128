# Interlock-128

[English](README.md)

## 소개

Interlock-128은 128비트 블록, 256비트 키, 28라운드의 실험용 블록 암호입니다. C11 구현, 독립 Python 참조 구현, 제한된 암호분석과 재현 가능한 측정 자료를 제공합니다. [국문 명세](docs/spec_ko.md)가 유일한 규범 사양입니다.

축소 라운드 공격 실험과 전체 28라운드의 구조 분석을 제공합니다. 결과와 미해결 질문은 모델별 적용 범위에 한정하며, 전라운드 안전성 증명이나 실제 기밀 보호 용도의 승인이 아닙니다.

## 구현

공개 헤더 [`interlock.h`](include/interlock.h)는 불투명 키 컨텍스트와 고정 28라운드 암호화·복호화를 제공합니다. 키 확장은 명세의 도메인과 little-endian 직렬화를 적용한 OpenSSL SHAKE256을 사용합니다.

길이·출력 용량·부분 중첩을 검사하고 정확한 in-place 처리를 지원하며, 실패 시 호출자의 출력을 보존합니다. 컨텍스트는 확장키를 직접 소유하고 해제 전에 소거합니다. 독립된 입출력을 사용하는 호출은 불변의 살아 있는 컨텍스트를 공유할 수 있습니다. 소유권·오류 우선순위·버퍼 계약은 [API 안내](docs/api_ko.md)에 있습니다.

축소 라운드와 자유 서브키 인터페이스는 비공개 검증·연구 target에 분리되어 설치 라이브러리에 포함되지 않습니다. 공개 API는 단일 블록만 처리하며 인증이나 운용모드는 제공하지 않습니다.

## 연구 결과

| 연구 | 확인한 결과 |
| --- | --- |
| 1차 | 부품 항등식과 역변환 검사, 1라운드 확장 서브키 두 워드 복구, 제한된 차분·선형·구조 분석. |
| 2차 | 정확 비트벡터 대조와 기존 저라운드 성질의 단순 확장을 반박하는 구체 반례, 32개 시험 키에서 키당 선택평문 512회로 2라운드 확장 서브키 한 워드 32비트 복구, 암호화·복호화 오라클을 사용하는 2라운드 boomerang 관측의 독립 재현. |
| 3차 | 전라운드 구조 하한(28R 차분40·선형FS14), 정·역 차수 상계, 제한공간2,000개 정확 ANF 전수 계산. 등록 단항식·접합 분석에서 새 공격 후보는 없었고 일부 solver 질문은 미해결. |

4·5·6·8라운드의 등록 차분·선형 후보는 확인 표본에서 정해진 관심 효과를 재현하지 못했습니다. 28라운드 공격 실험의 진입 조건을 충족한 후보가 없어 해당 실험은 실행하지 않았습니다. 일부 서브키 복구는 마스터키 복구가 아닙니다.

[3차 보고서](docs/phase3/report_ko.md)와 [증거 manifest](research/phase3/results/manifest.json)에 경계 정의·정확 ANF·미해결 질의를 정리했습니다. 활성 수를 전체 암호 확률이나 보안 비트로 환산하지 않습니다.

[2차 보고서](docs/phase2/report_ko.md)에 수식·정확한 질의 가정·원시 계수·witness·자원 기록을 연결했습니다. [저장된 요약](research/phase2/results/full-summary.json)은 단계별 결과와 관측 해시를 연결합니다. 1차 증거는 [`research/results/`](research/results/)에 보존했습니다. 스칼라 최적화 측정은 기존 코어를 교체할 근거를 확보하지 못했으며 [성능 보고서](docs/benchmark_ko.md)에 판단과 비교 조건을 기록했습니다.

## 빌드 및 사용

CMake 3.20 이상, C11 컴파일러, OpenSSL 3.x 개발 파일이 필요합니다. 테스트에는 Python 3.11 이상이 필요하고 라이브러리 자체에는 필요하지 않습니다.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build --config Release --parallel 4
ctest --test-dir build -C Release --output-on-failure
```

공개 라이브러리만 설치하는 구성입니다.

```sh
cmake -S . -B build-lib -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build-lib --config Release
cmake --install build-lib --config Release --prefix /your/prefix
```

소비자는 `find_package(Interlock128 CONFIG REQUIRED)`와 `Interlock128::interlock`을 사용합니다. [독립 소비자 예제](tests/consumer/consumer.c)는 컨텍스트 수명·암복호화·고정 KAT 검사를 보여 줍니다. 설치 패키지는 외부 의존성인 OpenSSL을 탐색합니다.

선택 연구 target은 명시적으로 활성화합니다.

```sh
python -m pip install -r research/phase2/requirements.txt -r research/phase3/requirements.txt
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_PHASE2=ON -DCRYPTO_BUILD_PHASE3=ON -DCRYPTO_BUILD_BENCHMARKS=ON
cmake --build build-research --config Release --parallel 4
ctest --test-dir build-research -C Release --output-on-failure
cmake --build build-research --config Release --target phase2-smoke
cmake --build build-research --config Release --target phase3-smoke
cmake --build build-research --config Release --target phase3-verify
```

연구·벤치마크 옵션은 기본 OFF입니다. 고정된 과학 계산 Python 패키지와 Z3는 연구용 의존성입니다. 기존 전체 실행·측정 명령은 [빌드 안내](docs/build_ko.md)와 [연구 보고서](docs/phase2/report_ko.md)에 있으며 출력은 build 디렉터리 아래에 생성합니다.

## 검증

고정 KAT, 1,024개 사례의 29개 전체 prefix에 대한 독립 C/Python 대조, 키 일정, 실패 주입, 버퍼·소유권 계약, 동시성과 결정적 fuzz를 검사합니다. 설치 시험은 prefix를 이동한 뒤 외부 소비자를 빌드하고 비공개 심볼 격리도 확인합니다. 2차 검사는 동결 기준선·모델 일치·공격 경계·저장된 증거의 무결성을 확인합니다.

Linux GCC/Clang 메모리 검사 구성입니다.

```sh
cmake -S . -B build-sanitize -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_ENABLE_SANITIZERS=ON
cmake --build build-sanitize --parallel 4
ctest --test-dir build-sanitize --output-on-failure
```

[GitHub Actions](https://github.com/Koreapanda4444/Interlock-128/actions)는 Linux GCC/Clang·macOS·Windows 검사, 누수 검사를 포함한 Linux sanitizer, 고정 의존성의 별도 2차·3차 회귀 job을 실행합니다. LeakSanitizer의 프로세스 검사를 차단하는 로컬 환경은 누수 검사 결과를 제공할 수 없으며, 이 한계는 ASan·UBSan 결과와 구분해 기록했습니다.

## 문서

- [규범 명세](docs/spec_ko.md) · [API](docs/api_ko.md) · [빌드·설치](docs/build_ko.md)
- [1차 분석](docs/security_ko.md) · [2차 보고서](docs/phase2/report_ko.md) · [연구 규약](docs/phase2/protocol_ko.md)
- [구현 검증](docs/validation_ko.md) · [sanitizer 범위](docs/sanitizers_ko.md) · [구현 검토](docs/implementation_audit_ko.md)
- [실측](docs/benchmark_ko.md) · [연구 인계](docs/handoff_ko.md) · [2차 인수](docs/phase2/acceptance_ko.md)

상세 연구 문서는 한국어로 유지합니다. 소유자가 배포 라이선스를 선택하지 않은 상태이며, 외부 의존성 OpenSSL의 라이선스는 별도로 적용됩니다.
