#pragma once
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <secp256k1.h>

namespace godot {
class NostrCrypto : public RefCounted {
    GDCLASS(NostrCrypto, RefCounted)
    secp256k1_context *context = nullptr;

protected:
    static void _bind_methods();

public:
    NostrCrypto();
    ~NostrCrypto() override;
    PackedByteArray public_key(const PackedByteArray &secret) const;
    PackedByteArray sign(const PackedByteArray &secret, const PackedByteArray &digest,
                         const PackedByteArray &aux_random) const;
    bool verify(const PackedByteArray &pubkey, const PackedByteArray &digest,
                const PackedByteArray &signature) const;
    PackedByteArray shared_secret(const PackedByteArray &secret, const PackedByteArray &pubkey) const;
    PackedByteArray encrypt(const PackedByteArray &key, const PackedByteArray &nonce,
                            const PackedByteArray &ad, const PackedByteArray &plaintext) const;
    PackedByteArray decrypt(const PackedByteArray &key, const PackedByteArray &nonce,
                            const PackedByteArray &ad, const PackedByteArray &ciphertext) const;
};
}
