"""Retrieve the two attributed pilot fixtures from Rdatasets and verify exact bytes."""
import hashlib
import json
import urllib.request

from benchmark.cases import ROOT


def main():
    sources = json.loads((ROOT / "provenance/original.json").read_text())["omitted_pilot_csv_sha256"]
    target = ROOT / "data" / "public"
    target.mkdir(exist_ok=True)
    for name, checksum in sources.items():
        path = target / name
        if path.exists():
            contents = path.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/datasets/{name}"
            with urllib.request.urlopen(url, timeout=30) as response:
                contents = response.read(65536)
        if hashlib.sha256(contents).hexdigest() != checksum:
            raise SystemExit(f"Pilot source does not match the archived checksum: {name}")
        if not path.exists():
            with path.open("xb") as f:
                f.write(contents)
        print(f"Verified {name}")


if __name__ == "__main__":
    main()
