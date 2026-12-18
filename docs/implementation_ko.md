# 구현과 책임 경계

`src/interlock.c`는 고정 28라운드 블록 연산·직렬화·공개 버퍼 검사를, `src/interlock_key.c`는 SHAKE256 확장과 키 컨텍스트 생성·해제를, `src/support.c`는 범위 검사와 공통 메모리 처리를 담당한다. 공개 헤더는 `include/interlock.h`이며 내부 헤더와 OpenSSL 타입을 설치하지 않는다.

키 컨텍스트는 생성 뒤 불변이다. 전체 112워드 일정을 한 번 준비하며 전역 가변 scratch가 없다. 공개 연산은 검증을 마친 뒤 로컬 상태에서 계산하고 성공 시 마지막에 출력한다. 소거는 OpenSSL의 명시적 소거 함수를 이용한다. 상세 계약은 [API](api_ko.md)에 있다.

`research/common`은 오라클 프로토콜·결정적 입력·출처·실행 자원·통계를 담당한다. `differential`, `linear`, `algebraic`, `structural`, `key_schedule`은 각각 독립적인 기술 책임을 갖는다. 공유 오라클과 기존 정확 모델을 재사용하며 공격 모듈에는 정답 키를 전달하지 않는다. 공격 함수의 import·입력 경계를 테스트한다.

`CRYPTO_BUILD_RESEARCH`는 기존 유한 통계 도구, `CRYPTO_BUILD_EXACT_RESEARCH`는 실제 값/BV 대조와 복구 oracle, `CRYPTO_BUILD_STRUCTURAL_RESEARCH`는 지원·ANF·구조 검증을 선택한다. 기본값은 OFF다. 축소 라운드·자유 일정·중간 상태 API는 연구 실행파일에만 링크되며 설치 라이브러리에는 노출하지 않는다.

C11·OpenSSL 3·CMake 3.20 이상을 사용한다. Python 3.11 이상은 테스트·연구에 필요하고 설치 라이브러리의 소비자는 Python이나 solver에 의존하지 않는다. 생산 코어·공개 헤더·KAT·독립 reference의 원래 바이트를 증거 검사에서 확인한다.
