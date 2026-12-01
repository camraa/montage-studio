"""Tous les modules de l'app compilent (une erreur de syntaxe casserait les apps des clients)."""
import py_compile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Compilation(unittest.TestCase):
    def test_modules(self):
        for f in sorted(ROOT.glob("*.py")):
            with self.subTest(f.name):
                py_compile.compile(str(f), doraise=True, cfile=str(Path(f).with_suffix(".pyc_test")))
                Path(f).with_suffix(".pyc_test").unlink()


if __name__ == "__main__":
    unittest.main()
