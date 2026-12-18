# Interlock-128 규범 사양

수학적 정의·직렬화·공개 API·고정 벡터가 이 문서의 규범 범위입니다. 절 식별자는 기존 참조와 일치하도록 유지합니다. 구현과 실행 방법은 [구현](implementation_ko.md)과 [검증](validation_ko.md)에 있습니다.

## 3. 규범 알고리즘

### 3.1 데이터와 표기

키는 정확히 32바이트, 블록은 정확히 16바이트다. 입력 블록을 차례로 LE32로 읽어 상태 `(a,b,c,d)`를 만든다. 출력도 이 순서로 LE32 직렬화한다. 덧셈은 `mod 2^32`, `^`는 XOR, `&`는 비트 AND다. `ROL32`·`ROR32`는 32비트 순환회전이다. 일반 회전 helper는 0·32도 정의된 결과를 내도록 구현하며 폭만큼 shift하지 않는다.

PRESENT S-box는 다음 16개 값이다.

```text
S = [12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2]
S_inverse = [5,14,15,8,12,1,2,13,11,4,6,3,0,7,9,10]
```

`S(x)`는 32비트의 8개 니블 각각에 같은 치환을 적용한 워드다. Python oracle에서는 표를 써도 되지만 제품 C에서는 비밀값으로 표를 인덱싱하지 않고 고정 Boolean 식 또는 같은 성질의 검증 가능한 구현을 사용한다.

### 3.2 혼합 함수

```text
L32(x) = x ^ ROL32(x,3) ^ ROL32(x,17)

FS(x,k):
    return L32(S(x ^ k))

FM(x,k):
    y = S(x ^ k)
    u = (y + ROL32(k,9)) mod 2^32
    v = ROL32(y ^ k,7)
    w = ROL32((u + v) mod 2^32,11) ^ ROL32(y & ROL32(k,3),19)
    z = S(w ^ ROL32(k,13))
    return L32(z)
```

### 3.3 키 확장

```text
input = ASCII("Interlock-128/roundkeys") || 0x00 || key[32]
stream = SHAKE256(input, 448 bytes)
round_key[r][j] = LE32(stream[16*r + 4*j : 16*r + 4*j + 4])
r = 0..27; j = 0..3
```

문자열 뒤 NUL은 정확히 1바이트다. C `sizeof`에 따른 암묵 NUL과 명시 NUL을 중복 추가하지 않는다. SHAKE 출력은 448바이트 한 번에 요청하고 성공 반환을 확인한다. 축소 라운드도 같은 112개 워드의 prefix를 사용한다. 키 길이·출력 길이·도메인은 보안 강도 주장이 아니라 형식 정의다.

### 3.4 암호화와 복호화

각 라운드 `r=0..27`에서 `(k0,k1,k2,k3)=round_key[r]`를 사용한다. **네 XOR는 아래 순서대로** 실행한다.

```text
a ^= FS(b,k0)
c ^= FM(d,k1)
b ^= FM(c,k2)       # 갱신한 c를 사용
d ^= FS(a,k3)       # 갱신한 a를 사용
(a,b,c,d) = (ROL32(c,5), ROL32(a,13), ROL32(d,21), ROL32(b,27))
```

마지막 라운드에도 재배열·회전을 수행한다. 추가 whitening·마지막 swap은 없다.

복호화는 `r=27..0` 순서다. 현재 워드를 `(o0,o1,o2,o3)`라 하면:

```text
c = ROR32(o0,5)
a = ROR32(o1,13)
d = ROR32(o2,21)
b = ROR32(o3,27)
d ^= FS(a,k3)
b ^= FM(c,k2)
c ^= FM(d,k1)
a ^= FS(b,k0)
state = (a,b,c,d)
```

라운드 전체의 가역성에 FM 역함수는 필요하지 않다. 검증용 0라운드는 항등이고 1..28은 앞부분 라운드다. **제품 공개 API에는 라운드 수 인자를 넣지 않는다.** 축소 라운드 진입점·중간 상태 노출은 별도 비공개 테스트/연구 target에서만 빌드하며 제품 라이브러리에는 포함하지 않는다. `BUILD_TESTING=ON`만으로 0..28라운드 검증 드라이버를 빌드할 수 있어야 하며, 이 경로는 `CRYPTO_BUILD_RESEARCH` 옵션과 독립적이다.

## 4. 공개 C API와 실패 계약

`include/interlock.h`는 `<stddef.h>`, `<stdint.h>`와 다음 계약을 제공한다. 공개 헤더에서 OpenSSL 내부 타입을 노출하지 않는다. include guard와 C++ 소비자를 위한 조건부 `extern "C"` guard를 둔다.

```c
#define INTERLOCK_KEY_BYTES 32u
#define INTERLOCK_BLOCK_BYTES 16u

typedef struct interlock_key_ctx interlock_key_ctx;

typedef enum {
    INTERLOCK_OK = 0,
    INTERLOCK_EINVAL = 1,
    INTERLOCK_ELENGTH = 2,
    INTERLOCK_ECAPACITY = 3,
    INTERLOCK_EOVERLAP = 4,
    INTERLOCK_ENOMEM = 5,
    INTERLOCK_ECRYPTO = 6
} interlock_status;

interlock_status interlock_key_ctx_create(
    interlock_key_ctx **out_ctx, const uint8_t *key, size_t key_len);
void interlock_key_ctx_free(interlock_key_ctx *ctx);

interlock_status interlock_encrypt_block(
    const interlock_key_ctx *ctx,
    const uint8_t *input, size_t input_len,
    uint8_t *output, size_t output_capacity);
interlock_status interlock_decrypt_block(
    const interlock_key_ctx *ctx,
    const uint8_t *input, size_t input_len,
    uint8_t *output, size_t output_capacity);
```

### 4.1 컨텍스트와 소유권

- `interlock_key_ctx_create`에서 `out_ctx`와 `key`는 비NULL이며 `key_len==32`여야 한다. `out_ctx`는 초기화된 포인터 변수의 주소이고 `*out_ctx==NULL`을 전제로 한다. 기존 값이 비NULL이면 덮어쓰지 않고 `INTERLOCK_EINVAL`을 반환한다.
- 실패하면 `*out_ctx`를 변경하지 않는다. 정상 전제에서 실패 후에도 NULL이다. 성공한 뒤에만 새 컨텍스트 주소를 기록한다. `out_ctx` 슬롯과 키 입력의 메모리 범위는 겹치면 안 되며 해당 중첩은 검사한다.
- 컨텍스트는 112개 라운드키를 소유하고 생성 후 불변이다. 원본 키는 생성 후 보관할 필요가 없다. 호출자는 자신의 키 버퍼를 소거할 책임을 가진다.
- `interlock_key_ctx_free(NULL)`은 no-op이다. 해제 전에 라이브러리가 보유한 키 일정을 소거한다. 호출자는 해제 뒤 포인터를 NULL로 바꾸며, 해제 후 사용·이중 해제는 호출자 오류다.
- 읽기 전용 컨텍스트를 여러 스레드에서 서로 겹치지 않는 입출력에 재사용할 수 있게 전역 가변 scratch를 두지 않는다. 실행 중 해제와 동시 호출의 동기화는 호출자 책임이다.

### 4.2 블록 처리

- `ctx`, `input`, `output`은 모두 비NULL. `input_len==16`, `output_capacity>=16`을 검사한다. 성공하면 처음 16바이트만 쓰며 뒤쪽 용량은 보존한다.
- `input==output`인 정확한 in-place를 지원한다. 서로 다른 시작 주소의 입출력 16바이트 범위가 겹치면 `INTERLOCK_EOVERLAP`. 길이·용량·중첩 검사 후 로컬 워드/임시 16바이트에서 계산하고 마지막에 출력한다.
- **오류 반환 시 호출자 데이터 출력 버퍼는 전혀 바꾸지 않는다.** 작은 용량, 잘못된 길이, NULL, 부분 겹침, 키 준비의 할당·EVP 오류를 각각 검사한다. 여러 오류를 동시에 준 경우 특정 우선순위를 호환성 계약으로 삼지 않는다.
- 비NULL 포인터는 선언한 범위만큼 유효한 C 객체를 가리켜야 한다. opaque 컨텍스트는 정상 생성되어 아직 해제되지 않았어야 한다. 임의 주소·dangling pointer·초기화하지 않은 포인터를 라이브러리가 안전하게 판별할 수 있다고 약속하지 않는다.
- 다른 객체 포인터끼리 `<` 비교·뺄셈하지 않는다. 지원하는 평탄 주소 플랫폼의 `uintptr_t` 표현을 사용해 범위 끝 덧셈의 overflow를 먼저 검사한다. `UINTPTR_MAX`가 없는 환경은 빌드에서 지원하지 않음을 명시한다. 정수 범위 검사가 유효하지 않은 포인터를 안전하게 만드는 것은 아니다.
- 컨텍스트 내부 저장소와 입출력 버퍼를 의도적으로 겹치게 만들지 않는 것은 호출자 전제다. 입력/출력 인자로 주어진 두 범위의 부분 겹침은 위 계약대로 검사한다.

소거는 `OPENSSL_cleanse` 등 최적화 제거를 방지하는 수단을 사용한다. 레지스터·OS 복제·덤프까지 모든 사본이 지워진다는 보장은 하지 않는다. 비밀 의존 분기/주소를 피하는 C 코드와 실제 컴파일 결과에서 검토한 범위를 구별한다.

## 5. 고정 벡터와 기능 검증

### 5.1 SHAKE256 어댑터 KAT

빈 입력을 64바이트로 확장한 결과:

```text
46b9dd2b0ba88d13233b3feb743eeb243fcd52ea62b81b82b50c27646ed5762fd75
dc4ddd8c0f200cb05019d67b592f6fc821c49479ab48640292eacb3b7c4be
```

위 두 줄을 연결한 64바이트다. 생산에서는 `EVP_DigestFinalXOF`의 요청 바이트 수와 성공 값을 확인한다. 같은 문맥에 final을 반복 호출해 임의 스트리밍 XOF처럼 사용하지 않는다.

### 5.2 Interlock KAT

모든 hex는 바이트 배열 표현이다. 아래 첫 라운드키 4개만 LE32로 해석된 정수 표기다.

| 항목 | 값 |
| --- | --- |
| key | `0000000000000000000000000000000000000000000000000000000000000000` |
| plaintext | `00000000000000000000000000000000` |
| 첫 라운드 k0,k1,k2,k3 | `634a205d`, `d56cc590`, `d6cf518c`, `9c8022bf` |
| 1라운드 출력 | `bc3f5fdced85606be7d9ad9f4bd37a1e` |
| 4라운드 출력 | `44045d030a10d4ccae45aa9b54964b1a` |
| 28라운드 출력 | `46272f4086f471ad8a7ec9c9917912bb` |

추가 전체 28라운드 벡터:

| key | plaintext | ciphertext |
| --- | --- | --- |
| `000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f` | `000102030405060708090a0b0c0d0e0f` | `55b8e32c0f8b46ab083cb4a21150c3e8` |
| `ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff` | `ffffffffffffffffffffffffffffffff` | `f8c5d0db5d69b06a2ef4398b6b4f55d6` |
| `0000000000000000000000000000000000000000000000000000000000000000` | `01000000000000000000000000000000` | `52e7cbd4aa223cdbf3232c0f9c1b75e0` |

이 값들은 사양용 기대값이다. 새로운 Work 구현이 이미 통과했다는 뜻이 아니며 외부 인증 벡터도 아니다. 암호화뿐 아니라 각 암호문에서 평문 복구와 in-place 양방향을 검사한다.

### 5.3 독립 대조·오류 테스트

- 고정 KAT는 실행 중 다시 생성해 기대값으로 덮어쓰지 않는다. Python oracle과 C의 전체 키 일정, 0..28라운드 상태와 역변환을 **1,024개 key/block**에서 비교한다. 0..28라운드 대조는 `BUILD_TESTING=ON`의 비공개 검증 target에서 가능하며 연구 옵션을 요구하지 않는다.
- test seed는 `20261109`. 사례 `j`의 바이트는 `SHAKE256(ASCII("Interlock-128/test") || 0x00 || LE32(20261109) || LE32(j),48)`의 앞32B를 키, 뒤16B를 블록으로 쓴다. 이는 테스트 데이터 생성 규칙이지 제품 난수 생성 API가 아니다.
- `check-differential` target은 위 **독립 구현 결과 대조**를 뜻한다. 차분 공격 실험은 `research-*`에서 따로 실행한다.
- C 드라이버는 한 줄의 공백 구분 `operation rounds key_hex block_hex`을 받고 결과 hex 한 줄을 낸다. JSON 파싱은 Python이 담당한다. 일반 API 드라이버와 테스트용 prefix 드라이버는 빌드 target을 분리하며 prefix 드라이버는 제품에 설치하지 않는다.
- `input_len`은 0/1/15/16/17 및 큰 정수, 용량은 0/15/16/17을 다룬다. 실제 메모리는 유효하게 확보하고, 비정상 길이를 거부하기 전에 읽거나 쓰지 않는지 검사한다.
- `input/output`의 같은 버퍼, 분리 버퍼, ±1..15바이트 부분 겹침, 경계 sentinel을 검사한다. 할당·EVP 실패는 테스트 전용 주입 지점으로 재현하며 제품 API로 노출하지 않는다.
- ASan/UBSan은 유효 객체 범위 내에서 만든 입력·인자 조합을 검사한다. 미초기화 포인터 자체를 넘기는 UB 테스트를 정상 오류처리 검증으로 사용하지 않는다.

## 10. 외부 규격 참고

- [NIST FIPS 202 — SHAKE256 정의](https://csrc.nist.gov/pubs/fips/202/final)
- [OpenSSL 3 EVP digest/XOF API](https://docs.openssl.org/3.0/man3/EVP_DigestInit/)

이 링크들은 표준 의존성 확인용이며 Interlock 자체의 보안성 증명이 아니다. Interlock의 고유 수식·도메인·KAT·실행 계획은 이 문서에 포함되어 있으며 외부 자료를 읽어 빈 설계를 추측하도록 하지 않는다.
