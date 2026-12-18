# 빌드·검증·재현

## 기본 공개 API

C11 compiler·CMake3.20 이상·OpenSSL3 개발 파일이 필요하다. 테스트/연구에는 Python3.11 이상을 사용하며 저장 연구의 기준환경은 Python3.12다.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build --config Release --parallel 2
ctest --test-dir build -C Release --output-on-failure
```

CTest는 고정 KAT·독립 Python 대조·정역변환·인자/길이/중첩/출력 보존·관련 실패 경로를 검사한다. 테스트를 켜도 장시간 full 연구를 자동 실행하지 않는다.

## 연구와 저장 증거

```sh
python -m pip install -r research/requirements.txt
cmake -S . -B build-research -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCRYPTO_BUILD_RESEARCH=ON -DCRYPTO_BUILD_BENCHMARKS=ON -DCRYPTO_BUILD_EXACT_RESEARCH=ON -DCRYPTO_BUILD_STRUCTURAL_RESEARCH=ON
cmake --build build-research --config Release --parallel 2
ctest --test-dir build-research -C Release --output-on-failure
python -m research list
python -m research verify
cmake --build build-research --config Release --target research-smoke research-exact-smoke research-structure-smoke research-structure-verify
```

`python -m research run <실험이름> --help`는 해당 원래 실행기의 인자를 보여 준다. 명시적으로 선택한 실행만 수행한다. smoke는 작은 회귀이며 원래 full 실험을 대체하는 연구 결과로 사용하지 않는다. 원본 결과는 새로 계산하지 않아도 읽고 검증할 수 있다.

`research/evidence/catalog.json`은 이동 전 source commit,원본 path·size·SHA-256·Git blob과 현재 destination을 연결한다. 결과 gzip/JSON/SMT·등록의 실제 바이트와 생산 코어·헤더·독립reference/KAT를 확인한다. 원본 소스/명세는 `original-source.tar.gz`의 hash를 먼저 검사한 후 원래blob과 대조한다. 현재 구현이 바뀐 도구를 원래 소스라고 표시하지 않는다. 규범 정의/API/KAT 절도 원본과 같은 내용을 유지하는지 별도로 검사한다.

과거 manifest의 역사적 path는 읽기 계층이 현재 위치로 연결한다. 원본 도구가 필요한 재현은 검증한 source archive를 **별도 새 디렉터리**에 풀어 수행할 수 있다. archive는 Git metadata를 포함하지 않으며 원래 commit은 catalog에 명시한다. 등록과 도구 지문이 바뀐 실행에 기존 checkpoint를 resume하지 않는다. 실험별 예산·resume 계약은 [방법론](research-methodology_ko.md)에 있다.

## 설치·외부 소비자·옵션 OFF

```sh
cmake -S . -B build-lib -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DCRYPTO_BUILD_RESEARCH=OFF -DCRYPTO_BUILD_BENCHMARKS=OFF
cmake --build build-lib --config Release
cmake --install build-lib --config Release --prefix /your/prefix
```

외부 소비자는 [API](api_ko.md)의 CMake package와 공개 헤더만 사용한다. 내부 연구 헤더·worker·solver는 설치되지 않는다. 기본 연구 옵션도 모두OFF이며 라이브러리 전용 경로는 Python을 요구하지 않는다.

## Sanitizer와 CI

Linux GCC/Clang에서 `-DCRYPTO_ENABLE_SANITIZERS=ON`으로 별도 Debug 빌드 후 CTest를 실행한다. ASan·UBSan과 누수 검사를 구별하며, 실행환경의 LSan ptrace 제약으로 누수 검사를 못한 경우 그대로 기록한다. 원격 CI의 누수 검사를 임의로 끄지 않는다.

[워크플로](../.github/workflows)는 제품·설치·연구 회귀를 검사한다. 개별 실행의 통과 상태는 그commit의 GitHub Actions에서 확인한다. 역사적 측정/검증 기록은 source commit과 함께 증거 archive에 보존되며 현재 HEAD의 실행으로 표현하지 않는다.

## 통합 배치의 실제 검증

Linux x86-64·GCC14.2·OpenSSL3.5.10·Python3.12.16에서 다음을 실행했다.

| 확인 | 결과 |
| --- | --- |
| 전체 연구 옵션 Release CTest | 41/41 통과 |
| ASan·UBSan CTest | 40/40 통과 (`detect_leaks=0`) |
| Python 탐색을 차단한 라이브러리 전용 빌드·설치 | 통과 |
| 원본 파일 size/SHA-256/Git blob·현 위치·규범 절 검사 | 통과 |
| 실험 선택 CLI·원래 실행기 help | 통과 |
| 증거·생산 코어 변조 거부 | 통과 |

기본 LSan 실행은 세 저장소 모두 ptrace 환경의 fatal error로 실패했다. 따라서 위 sanitizer 결과를 로컬 누수 검사 통과로 표시하지 않는다. 원격 CI는 기존 누수 검사 설정을 유지한다. 설치 소비자와 KAT·독립 구현·오류/중첩 계약은 위 CTest에 포함된다.

Git metadata가 없는 source archive에서도 benchmark를 실행할 수 있다. 실제 소스·binary 해시는 기록하고 `git_head`는null로 남긴다. 구조 실행기의 commit·worktree 상태도 Git정보가 없으면null로 기록한다. 상위의 무관한 Git저장소를 실행 소스로 오인하지 않는 회귀를 포함한다.
