"""Serveur local (127.0.0.1) : seule l'interface de Montage Studio peut lui parler."""
import http.client
import json
import os
import unittest

import studio


class Serveur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv, _ = studio.start_server(0)
        cls.port = cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def req(self, method, path, headers=None, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": f"127.0.0.1:{self.port}"}
        h.update(headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        r.read()
        return r.status

    def json_post(self, path, origin=None, ctype="application/json"):
        h = {"Content-Type": ctype}
        if origin:
            h["Origin"] = origin
        return self.req("POST", path, h, "{}")

    def test_interface_acceptee(self):
        self.assertEqual(self.req("GET", "/api/update"), 200)
        self.assertEqual(self.req("GET", "/api/jobs", {"Host": f"localhost:{self.port}"}), 200)
        # route inconnue : la requête passe le contrôle et arrive au routeur (404)
        self.assertEqual(self.json_post("/api/inconnue", f"http://127.0.0.1:{self.port}"), 404)

    def test_rebinding_dns_refuse(self):
        self.assertEqual(self.req("GET", "/api/update", {"Host": f"evil.example:{self.port}"}), 403)

    def test_autre_site_refuse(self):
        self.assertEqual(self.json_post("/api/update/restart", "https://evil.example"), 403)
        self.assertEqual(self.json_post("/api/update/restart", "null"), 403)
        # formulaire / text/plain : envoyable par n'importe quel site sans pré-vérification
        self.assertEqual(self.json_post("/api/update/restart", None, "text/plain"), 403)
        self.assertEqual(self.json_post("/api/update/restart", None, "application/x-www-form-urlencoded"), 403)

    def test_partage_reseau_refuse(self):
        for p in ("\\\\evil\\share", "//evil/share", "https://evil.example", "ms-settings:"):
            self.assertFalse(studio.local_path(p), p)
        self.assertTrue(studio.local_path("C:\\Users\\x\\Videos" if os.name == "nt" else "/home/x/Videos"))
        body = json.dumps({"path": "\\\\evil\\share"})
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("POST", "/api/open", body=body, headers={"Host": f"127.0.0.1:{self.port}", "Content-Type": "application/json"})
        self.assertEqual(c.getresponse().status, 400)

    def test_dossiers_autorises(self):
        d = studio.DATA_DIR
        self.assertTrue(studio.allowed(d / "x.txt"))
        self.assertFalse(studio.allowed(str(d) + "2/x.txt"), "dossier voisin au nom proche")
        self.assertFalse(studio.allowed(d / ".." / "secret.txt"))


if __name__ == "__main__":
    unittest.main()
