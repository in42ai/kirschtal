#pragma once
#include <godot_cpp/classes/crypto.hpp>
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <mbedtls/ecjpake.h>

namespace godot {
// One EC-JPAKE exchange per instance. The caller must confirm the derived key
// with the peer before admitting it, even when both rounds parse successfully.
class GamePake : public RefCounted {
    GDCLASS(GamePake, RefCounted)
    mbedtls_ecjpake_context context;
    Ref<Crypto> random;
    enum Phase { FRESH, FIRST_SENT, SECOND_SENT, DONE } phase = FRESH;

protected:
    static void _bind_methods();

public:
    GamePake();
    ~GamePake() override;
    PackedByteArray start(bool host, const PackedByteArray &password_hash);
    PackedByteArray next_round(const PackedByteArray &other_round_one);
    PackedByteArray finish(const PackedByteArray &other_round_two);
};
}
