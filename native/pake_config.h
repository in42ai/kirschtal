#pragma once
// Only EC-JPAKE with P-256 and SHA-256. Godot Crypto supplies the random bytes.
#define MBEDTLS_BIGNUM_C
#define MBEDTLS_ECP_C
#define MBEDTLS_ECP_DP_SECP256R1_ENABLED
#define MBEDTLS_ECP_NIST_OPTIM
#define MBEDTLS_MD_C
#define MBEDTLS_SHA256_C
#define MBEDTLS_ECJPAKE_C
#if defined(_WIN32)
#define MBEDTLS_PLATFORM_C
#endif
