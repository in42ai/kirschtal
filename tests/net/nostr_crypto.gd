extends SceneTree
## ./scripts/godot --headless --script ../tests/net/nostr_crypto.gd

var crypto := NostrCrypto.new()
var failures := 0

func check(ok: bool, message: String):
	if not ok:
		printerr("FAIL ", message)
		failures += 1

func _initialize():
	# BIP-340, vector 2, includes nonzero auxiliary randomness.
	var secret := "C90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B14E5C9".hex_decode()
	var pubkey := "DD308AFEC5777E13121FA72B9CC1B7CC0139715309B086C960E18FD969774EB8".hex_decode()
	var aux := "C87AA53824B4D7AE2EB035A2B5BBBCCC080E76CDC6D1692C4B0B62D798E6D906".hex_decode()
	var digest := "7E2D58D8B3BCDF1ABADEC7829054F90DDA9805AAB56C77333024B9D0A508B75C".hex_decode()
	var signature := ("5831AAEED7B44BB74E5EAB94BA9D4294C49BCF2A60728D8B4C200F50DD313C1B"
			+ "AB745879A5AD954A72C45A91C3A51D3C7ADEA98D82F8481E0E1E03674A6F3FB7").hex_decode()
	check(crypto.public_key(secret) == pubkey, "x-only public key")
	check(crypto.sign(secret, digest, aux) == signature, "BIP-340 signature")
	check(crypto.verify(pubkey, digest, signature), "BIP-340 verification")
	digest[0] ^= 1
	check(not crypto.verify(pubkey, digest, signature), "modified digest")
	check(not crypto.verify(pubkey, digest, signature.slice(1)), "short signature")
	var zeros := "00".repeat(32).hex_decode()
	check(crypto.public_key(zeros).is_empty() and crypto.sign(zeros, digest, aux).is_empty(), "invalid scalar")

	# Wycheproof ecdh_secp256k1_test.json, tcId 1, raw X coordinates.
	var local := "f4b7ff7cccc98813a69fae3df222bfe3f4e28f764bf91b4a10d8096ce446b254".hex_decode()
	var remote := "d8096af8a11e0b80037e1ee68246b5dcbb0aeb1cf1244fd767db80f3fa27da2b".hex_decode()
	var shared := "544dfae22af6af939042b1d85b71a1e49e9a5614123c4d6ad0c8af65baf87d65".hex_decode()
	check(crypto.shared_secret(local, remote) == shared, "ECDH vector")
	check(crypto.shared_secret(local, pubkey) == crypto.shared_secret(secret, crypto.public_key(local)), "ECDH agreement")
	check(crypto.shared_secret(local, zeros).is_empty(), "invalid public key")
	check(crypto.shared_secret(zeros, pubkey).is_empty(), "invalid ECDH scalar")

	# draft-irtf-cfrg-xchacha-03, A.3.1
	var plaintext := ("4c616469657320616e642047656e746c656d656e206f662074686520636c6173"
			+ "73206f66202739393a204966204920636f756c64206f6666657220796f75206f"
			+ "6e6c79206f6e652074697020666f7220746865206675747572652c2073756e73"
			+ "637265656e20776f756c642062652069742e").hex_decode()
	var key := "808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f".hex_decode()
	var nonce := "404142434445464748494a4b4c4d4e4f5051525354555657".hex_decode()
	var ad := "50515253c0c1c2c3c4c5c6c7".hex_decode()
	var sealed := ("bd6d179d3e83d43b9576579493c0e939572a1700252bfaccbed2902c21396cbb"
			+ "731c7f1b0b4aa6440bf3a82f4eda7e39ae64c6708c54c216cb96b72e1213b452"
			+ "2f8c9ba40db5d945b11b69b982c1bb9e3f3fac2bc369488f76b2383565d3fff9"
			+ "21f9664c97637da9768812f615c68b13b52ec0875924c1c7987947deafd8780acf49").hex_decode()
	check(crypto.encrypt(key, nonce, ad, plaintext) == sealed, "XChaCha20-Poly1305 encryption")
	check(crypto.decrypt(key, nonce, ad, sealed) == plaintext, "XChaCha20-Poly1305 decryption")
	check(crypto.decrypt(key, nonce, ad.slice(1), sealed).is_empty(), "modified associated data")
	check(crypto.decrypt(key, nonce, ad, sealed.slice(0, 15)).is_empty(), "truncated input")
	check(crypto.encrypt(key, nonce.slice(1), ad, plaintext).is_empty(), "short nonce")
	sealed[-1] ^= 1
	check(crypto.decrypt(key, nonce, ad, sealed).is_empty(), "modified tag")
	print("NOSTR_CRYPTO failures ", failures)
	quit(1 if failures else 0)
