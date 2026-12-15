#include "game_pake.h"
#include <godot_cpp/core/class_db.hpp>
#include <monocypher.h>
#include <cstring>

using namespace godot;

void GamePake::_bind_methods() {
    ClassDB::bind_method(D_METHOD("start", "host", "password_hash"), &GamePake::start);
    ClassDB::bind_method(D_METHOD("next_round", "other_round_one"), &GamePake::next_round);
    ClassDB::bind_method(D_METHOD("finish", "other_round_two"), &GamePake::finish);
}

GamePake::GamePake() {
    mbedtls_ecjpake_init(&context);
    random.instantiate();
}

GamePake::~GamePake() {
    mbedtls_ecjpake_free(&context);
}

static int random_bytes(void *source, unsigned char *out, size_t count) {
    auto bytes = static_cast<Crypto *>(source)->generate_random_bytes(count);
    if (size_t(bytes.size()) != count) return MBEDTLS_ERR_ECP_RANDOM_FAILED;
    std::memcpy(out, bytes.ptr(), count);
    crypto_wipe(bytes.ptrw(), count);
    return 0;
}

constexpr int MAX_ROUND = 512;

PackedByteArray GamePake::start(bool host, const PackedByteArray &password_hash) {
    if (phase != FRESH) return {};
    phase = DONE;
    auto role = host ? MBEDTLS_ECJPAKE_SERVER : MBEDTLS_ECJPAKE_CLIENT;
    if (password_hash.size() != 32 || random.is_null() ||
        mbedtls_ecjpake_setup(&context, role, MBEDTLS_MD_SHA256, MBEDTLS_ECP_DP_SECP256R1,
                              password_hash.ptr(), password_hash.size()) != 0) return {};
    PackedByteArray message;
    message.resize(MAX_ROUND);
    size_t written = 0;
    if (mbedtls_ecjpake_write_round_one(&context, message.ptrw(), message.size(), &written,
                                        random_bytes, random.ptr()) != 0) return {};
    message.resize(written);
    phase = FIRST_SENT;
    return message;
}

PackedByteArray GamePake::next_round(const PackedByteArray &other_round_one) {
    if (phase != FIRST_SENT) return {};
    phase = DONE;
    if (other_round_one.is_empty() || other_round_one.size() > MAX_ROUND ||
        mbedtls_ecjpake_read_round_one(&context, other_round_one.ptr(), other_round_one.size()) != 0)
        return {};
    PackedByteArray message;
    message.resize(MAX_ROUND);
    size_t written = 0;
    if (mbedtls_ecjpake_write_round_two(&context, message.ptrw(), message.size(), &written,
                                        random_bytes, random.ptr()) != 0) return {};
    message.resize(written);
    phase = SECOND_SENT;
    return message;
}

PackedByteArray GamePake::finish(const PackedByteArray &other_round_two) {
    if (phase != SECOND_SENT) return {};
    phase = DONE;
    if (other_round_two.is_empty() || other_round_two.size() > MAX_ROUND ||
        mbedtls_ecjpake_read_round_two(&context, other_round_two.ptr(), other_round_two.size()) != 0)
        return {};
    PackedByteArray key;
    key.resize(32);
    size_t written = 0;
    if (mbedtls_ecjpake_derive_secret(&context, key.ptrw(), key.size(), &written,
                                      random_bytes, random.ptr()) != 0 || written != 32) {
        crypto_wipe(key.ptrw(), key.size());
        return {};
    }
    return key;
}
