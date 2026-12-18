# Interlock-128

[English](README.md)

## 소개

Interlock-128는 256비트 키·128비트 블록·28라운드 블록 암호다. 규범 정의·구현·독립 검증·분석 도구와 실험 증거를 함께 제공한다. 연구 프로젝트이며 전체 라운드 안전성과 상용 사용 적합성은 입증되지 않았다.

## 구현

C11·OpenSSL 3 기반으로 고정 암호, 불변 키 컨텍스트와 검사된 블록 암·복호화를 구현한다. 정확한 in-place를 지원하며 오류 시 출력을 보존한다. 공개 헤더는 `include/interlock.h`다.

C11·CMake3.20 이상·OpenSSL3을 사용한다. 테스트·연구에는 Python3.11 이상이 필요하며 저장 연구의 기준은 Python3.12다. 라이브러리 전용 빌드에는 Python·solver가 필요하지 않다. 연구 인터페이스와 비교 후보는 설치 공개 라이브러리에 포함하지 않는다.

## 연구 결과

- 축소 라운드 외부 transcript로 1·2라운드 확장 서브키 워드를 복구했다. 2라운드 32비트 복구는 실제 일정32개에서 키당512선택평문 질의로 성공했으며 마스터키 복구는 아니다.
- 지원 완화의28라운드 차분 비용은40, 별개 선형 FS활성 하한은14다. 선형 결과는 명시한 단일 Walsh 항의 경계이며 전체 hull·보안 비트가 아니다.
- 등록 부분공간2000개(8038400블록)의 정확 ANF를 계산했다.28라운드16변수 공간의 관측 차수는15~16이다.
- 등록한 높은 라운드 후보는 확인되지 않았고 구조 solver20질문은 미해결이다. 전체 라운드 공격은 진입 조건이 충족되지 않았다.

[통합 암호분석](docs/cryptanalysis_ko.md)은 각 주장에 가정·증명·원시 counts·미해결 결과를 연결한다. 상세 연구 문서는 한국어로 제공한다.

## 빌드 및 사용

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build --config Release --parallel 2
ctest --test-dir build -C Release --output-on-failure
```

라이브러리 전용은 `-DBUILD_TESTING=OFF`를 사용한다. `cmake --install build --config Release --prefix /your/prefix`로 공개 라이브러리와CMake package를 설치한다. 외부 소비자는 `find_package(Interlock128 CONFIG REQUIRED)`와 `Interlock128::interlock`를 사용한다. 소유권·버퍼·오류·예제는 [API](docs/api_ko.md)에 있다.

## 검증 및 재현

```sh
python -m pip install -r research/requirements.txt
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_BENCHMARKS=ON -DCRYPTO_BUILD_EXACT_RESEARCH=ON -DCRYPTO_BUILD_STRUCTURAL_RESEARCH=ON
cmake --build build-research --config Release --parallel 2
ctest --test-dir build-research -C Release --output-on-failure
python -m research list
python -m research verify
```

연구 옵션의 기본값은OFF다. `python -m research run EXPERIMENT --help`로 기존 실행기를 선택하며 등록 입력·예산을 바꾸지 않는다. smoke와 저장 증거 재생은 장시간 full캠페인을 반복하지 않는다.

`research/`의 도구와 결과는 주제별로, 공유 실행·출처 코드는 `research/common`에 둔다. [증거 목록](research/evidence/catalog.json)은 원본 경로·크기·SHA-256·Git blob과 현재 위치를 연결한다. 불변 결과·등록·역사적ID의 바이트를 보존한다. source archive는 hash에 묶인 원래 소스와 방법론을 보존하며 현재 리팩토링 도구와 구별한다. checkpoint는 일치하는 identity에서만 재개할 수 있다.

## 문서

- [규범 사양](docs/spec_ko.md) · [API](docs/api_ko.md) · [구현](docs/implementation_ko.md)
- [암호분석](docs/cryptanalysis_ko.md) · [보안 평가](docs/security_ko.md)
- [실험 방법론](docs/research-methodology_ko.md) · [빌드·검증](docs/validation_ko.md) · [성능](docs/performance_ko.md)
