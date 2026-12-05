"""Projenin bağımsız çalıştırılmasını ve başlatıcı dosyalarını sınar."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PROJE_KLASORU = Path(__file__).resolve().parents[1]


class TeslimTestleri(unittest.TestCase):
    def test_ana_program_proje_klasoru_disindan_calismali(self):
        with tempfile.TemporaryDirectory() as gecici_klasor:
            sonuc = subprocess.run(
                [sys.executable, "-I", "-B",
                 str(PROJE_KLASORU / "gorunmezlik_pelerini.py"), "--self-test"],
                cwd=gecici_klasor,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("BAŞARILI: Turuncu renk algılama", sonuc.stdout)

    @unittest.skipUnless(shutil.which("bash"), "Bu test için Bash gereklidir.")
    def test_macos_baslatici_sozdizimi(self):
        sonuc = subprocess.run(
            ["bash", "-n", str(PROJE_KLASORU / "Start.command")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)


if __name__ == "__main__":
    unittest.main()
