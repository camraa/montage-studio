"""Mises à jour : en mode signé, seul un latest.json signé par l'éditeur est installé."""
import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

import signature as S
import updater


def package():
    code = io.BytesIO()
    with zipfile.ZipFile(code, "w") as z:
        z.writestr("common.pyc", b"x")
    pkg = io.BytesIO()
    with zipfile.ZipFile(pkg, "w") as z:
        z.writestr("code.zip", code.getvalue())
    return pkg.getvalue()


class Resp(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Updater(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (updater.UPD, updater.STATE_P, updater._get, updater._repo, updater.public_key,
                      updater.latest_url, updater.current_version)
        updater.UPD, updater.STATE_P = self.tmp, self.tmp / "state.json"
        updater._repo = lambda: "camraa/montage-studio"
        updater.latest_url = lambda: "https://github.com/camraa/montage-studio/releases/latest/download/latest.json"
        updater.current_version = lambda: "1.0.0"
        self.seed = os.urandom(32)
        self.blob = package()
        self.manifest = {"version": "1.0.1", "sha256": hashlib.sha256(self.blob).hexdigest(), "min_base": "0",
                         "url": "https://github.com/camraa/montage-studio/releases/download/v1.0.1/update-1.0.1.zip"}
        updater.STATE.update(ready=None, error=None, available=None)

    def tearDown(self):
        (updater.UPD, updater.STATE_P, updater._get, updater._repo, updater.public_key,
         updater.latest_url, updater.current_version) = self.saved

    def serve(self, manifest):
        updater._get = lambda url, timeout=15: Resp(json.dumps(manifest).encode() if url.endswith(".json") else self.blob)

    def test_signee_installee(self):
        updater.public_key = lambda: S.public_key(self.seed).hex()
        self.serve(S.sign_manifest(self.manifest, self.seed))
        st = updater.check()
        self.assertIsNone(st["error"])
        self.assertEqual(st["ready"], "1.0.1")

    def test_non_signee_refusee(self):
        updater.public_key = lambda: S.public_key(self.seed).hex()
        self.serve(self.manifest)
        st = updater.check()
        self.assertIn("signature", st["error"])
        self.assertIsNone(st["ready"])
        self.assertFalse((self.tmp / "1.0.1").exists())

    def test_signee_par_un_autre_refusee(self):
        updater.public_key = lambda: S.public_key(self.seed).hex()
        self.serve(S.sign_manifest(self.manifest, os.urandom(32)))
        self.assertIn("signature", updater.check()["error"])

    def test_sans_cle_ancien_fonctionnement(self):
        updater.public_key = lambda: ""
        self.serve(self.manifest)
        self.assertEqual(updater.check()["ready"], "1.0.1")


if __name__ == "__main__":
    unittest.main()
