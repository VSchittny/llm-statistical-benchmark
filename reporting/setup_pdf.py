"""Install the pinned Linux x86-64 PDF wheel into the project venv without pip."""
import hashlib
import sys
import sysconfig
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = ("https://files.pythonhosted.org/packages/2a/6b/"
       "3de1714d734ff949be1e90a22375d0598d3540b22ae73eb85c2d7d1f36a9/"
       "pymupdf-1.26.7-cp310-abi3-manylinux_2_28_x86_64.whl")
SHA256 = "69dfc78f206a96e5b3ac22741263ebab945fdf51f0dbe7c5757c3511b23d9d72"


def main():
    if Path(sys.prefix) != ROOT / ".venv":
        raise SystemExit("Run this with the project .venv/bin/python.")
    download = ROOT / ".tmp" / "pymupdf-1.26.7.whl"
    download.parent.mkdir(exist_ok=True)
    if not download.exists():
        with urllib.request.urlopen(URL, timeout=60) as response:
            download.write_bytes(response.read())
    if hashlib.sha256(download.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("PDF wheel checksum mismatch.")
    with zipfile.ZipFile(download) as wheel:
        wheel.extractall(sysconfig.get_path("platlib"))


if __name__ == "__main__":
    main()
