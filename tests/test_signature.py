"""Signature Ed25519 des mises à jour : vecteurs officiels (RFC 8032) et manifeste latest.json."""
import os
import unittest

import signature as S


class Signature(unittest.TestCase):
    VECTORS = [
        ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
         "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
         "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
        ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
         "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
         "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ]

    def test_rfc8032(self):
        for sk, pk, msg, sig in self.VECTORS:
            sk, pk, msg, sig = map(bytes.fromhex, (sk, pk, msg, sig))
            self.assertEqual(S.public_key(sk), pk)
            self.assertEqual(S.sign(sk, msg), sig)
            self.assertTrue(S.verify(pk, msg, sig))

    def test_signature_modifiee_refusee(self):
        seed = os.urandom(32)
        pub, msg = S.public_key(seed), b"mise a jour"
        sig = bytearray(S.sign(seed, msg))
        sig[5] ^= 1
        self.assertFalse(S.verify(pub, msg, bytes(sig)))
        self.assertFalse(S.verify(pub, b"autre", S.sign(seed, msg)))
        self.assertFalse(S.verify(pub, msg, b"court"))

    def test_manifeste(self):
        seed, other = os.urandom(32), os.urandom(32)
        pub = S.public_key(seed).hex()
        m = {"version": "1.2.3", "url": "https://github.com/a/b/releases/download/v1.2.3/u.zip",
             "sha256": "ab" * 32, "notes": "Corrigé : « accents »"}
        sm = S.sign_manifest(m, seed)
        self.assertTrue(S.manifest_ok(sm, pub))
        self.assertFalse(S.manifest_ok(m, pub), "manifeste sans signature")
        self.assertFalse(S.manifest_ok(S.sign_manifest(m, other), pub), "signé par une autre clé")
        for k, v in (("url", "https://evil.example/u.zip"), ("sha256", "00" * 32), ("version", "9.9.9")):
            self.assertFalse(S.manifest_ok(dict(sm, **{k: v}), pub), k)


if __name__ == "__main__":
    unittest.main()
