#include "nostr_crypto.h"
#include <godot_cpp/classes/crypto.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <monocypher.h>
#include <secp256k1_ecdh.h>
#include <secp256k1_extrakeys.h>
#include <secp256k1_schnorrsig.h>
#include <cstring>

using namespace godot;

void NostrCrypto::_bind_methods() {
    ClassDB::bind_method(D_METHOD("public_key", "secret"), &NostrCrypto::public_key);
    ClassDB::bind_method(D_METHOD("sign", "secret", "digest", "aux_random"), &NostrCrypto::sign);
    ClassDB::bind_method(D_METHOD("verify", "pubkey", "digest", "signature"), &NostrCrypto::verify);
    ClassDB::bind_method(D_METHOD("shared_secret", "secret", "pubkey"), &NostrCrypto::shared_secret);
    ClassDB::bind_method(D_METHOD("encrypt", "key", "nonce", "ad", "plaintext"), &NostrCrypto::encrypt);
    ClassDB::bind_method(D_METHOD("decrypt", "key", "nonce", "ad", "ciphertext"), &NostrCrypto::decrypt);
}

NostrCrypto::NostrCrypto() {
    Ref<Crypto> rng;
    rng.instantiate();
    auto seed = rng->generate_random_bytes(32);
    ERR_FAIL_COND_MSG(seed.size() != 32, "Cannot randomize secp256k1 context.");
    context = secp256k1_context_create(SECP256K1_CONTEXT_NONE);
    bool ok = secp256k1_context_randomize(context, seed.ptr());
    crypto_wipe(seed.ptrw(), seed.size());
    if (!ok) {
        secp256k1_context_destroy(context);
        context = nullptr;
        ERR_PRINT("Cannot randomize secp256k1 context.");
    }
}

NostrCrypto::~NostrCrypto() {
    if (context) secp256k1_context_destroy(context);
}

PackedByteArray NostrCrypto::public_key(const PackedByteArray &secret) const {
    secp256k1_pubkey full;
    if (!context || secret.size() != 32 || !secp256k1_ec_pubkey_create(context, &full, secret.ptr())) return {};
    secp256k1_xonly_pubkey key;
    secp256k1_xonly_pubkey_from_pubkey(context, &key, nullptr, &full);
    PackedByteArray result;
    result.resize(32);
    secp256k1_xonly_pubkey_serialize(context, result.ptrw(), &key);
    return result;
}

PackedByteArray NostrCrypto::sign(const PackedByteArray &secret, const PackedByteArray &digest,
                                  const PackedByteArray &aux_random) const {
    if (!context || secret.size() != 32 || digest.size() != 32 || aux_random.size() != 32) return {};
    secp256k1_keypair pair;
    if (!secp256k1_keypair_create(context, &pair, secret.ptr())) return {};
    secp256k1_xonly_pubkey key;
    secp256k1_keypair_xonly_pub(context, &key, nullptr, &pair);
    PackedByteArray result;
    result.resize(64);
    bool ok = secp256k1_schnorrsig_sign32(context, result.ptrw(), digest.ptr(), &pair, aux_random.ptr());
    // The signing API copies the private scalar into this temporary keypair.
    crypto_wipe(&pair, sizeof(pair));
    if (!ok || !secp256k1_schnorrsig_verify(context, result.ptr(), digest.ptr(), 32, &key)) return {};
    return result;
}

bool NostrCrypto::verify(const PackedByteArray &pubkey, const PackedByteArray &digest,
                         const PackedByteArray &signature) const {
    if (!context || pubkey.size() != 32 || digest.size() != 32 || signature.size() != 64) return false;
    secp256k1_xonly_pubkey key;
    return secp256k1_xonly_pubkey_parse(context, &key, pubkey.ptr()) &&
           secp256k1_schnorrsig_verify(context, signature.ptr(), digest.ptr(), 32, &key);
}

// Nostr uses the raw X coordinate as input to the key derivation step.
static int copy_x(unsigned char *out, const unsigned char *x, const unsigned char *, void *) {
    std::memcpy(out, x, 32);
    return 1;
}

PackedByteArray NostrCrypto::shared_secret(const PackedByteArray &secret, const PackedByteArray &pubkey) const {
    if (!context || secret.size() != 32 || pubkey.size() != 32) return {};
    unsigned char compressed[33] = {0x02}; // Even Y representative of the x-only public key.
    std::memcpy(compressed + 1, pubkey.ptr(), 32);
    secp256k1_pubkey key;
    if (!secp256k1_ec_pubkey_parse(context, &key, compressed, sizeof(compressed))) return {};
    PackedByteArray result;
    result.resize(32);
    if (!secp256k1_ecdh(context, result.ptrw(), &key, secret.ptr(), copy_x, nullptr)) return {};
    return result;
}

PackedByteArray NostrCrypto::encrypt(const PackedByteArray &key, const PackedByteArray &nonce,
                                     const PackedByteArray &ad, const PackedByteArray &plaintext) const {
    if (key.size() != 32 || nonce.size() != 24) return {};
    PackedByteArray result;
    result.resize(plaintext.size() + 16);
    auto *out = result.ptrw();
    crypto_aead_lock(out, out + plaintext.size(), key.ptr(), nonce.ptr(), ad.ptr(), ad.size(),
                     plaintext.ptr(), plaintext.size());
    return result;
}

PackedByteArray NostrCrypto::decrypt(const PackedByteArray &key, const PackedByteArray &nonce,
                                     const PackedByteArray &ad, const PackedByteArray &ciphertext) const {
    if (key.size() != 32 || nonce.size() != 24 || ciphertext.size() < 16) return {};
    const auto size = ciphertext.size() - 16;
    PackedByteArray result;
    result.resize(size);
    if (crypto_aead_unlock(result.ptrw(), ciphertext.ptr() + size, key.ptr(), nonce.ptr(),
                           ad.ptr(), ad.size(), ciphertext.ptr(), size) != 0) return {};
    return result;
}
