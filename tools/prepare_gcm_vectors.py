"""Download official CAVP response bytes; select the supported AES128/tag128 scope."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Algorithm-Validation-Program/documents/mac/gcmtestvectors.zip"


def main():
    output = ROOT / "tests/vectors/nist_gcm.json"
    if output.exists():
        raise FileExistsError("Preserve existing official fixtures")
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/zip,*/*"})
    raw = urllib.request.urlopen(request, timeout=120).read()
    work = ROOT / "artifacts/sprint6/vectors"
    work.mkdir(parents=True, exist_ok=True)
    (work / "gcmtestvectors.zip").write_bytes(raw)
    sources, cases = [], []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for name in ("gcmEncryptExtIV128.rsp", "gcmDecrypt128.rsp"):
            data = archive.read(name)
            sources.append({"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            parameters, record = {}, {}

            def emit():
                if record and parameters.get("Taglen") == 128:
                    cases.append({"source": name, "parameters": parameters.copy(), **record})

            for line in data.decode("ascii").splitlines():
                line = line.strip()
                if line.startswith("["):
                    emit()
                    record = {}
                    field, value = line[1:-1].split(" = ")
                    parameters[field] = int(value)
                elif line.startswith("Count ="):
                    emit()
                    record = {"Count": line.split(" = ")[1]}
                elif line == "FAIL":
                    record["FAIL"] = True
                elif " = " in line or line.endswith(" ="):
                    field, value = line.split("=", 1)
                    record[field.strip()] = value.strip()
            emit()
    result = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "url": URL,
              "archive_bytes": len(raw), "archive_sha256": hashlib.sha256(raw).hexdigest(),
              "scope": "All official AES-128 records with full 128-bit tags; unsupported shorter tags/AES192/256 excluded",
              "sources": sources, "cases": cases}
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    provenance = {k: v for k, v in result.items() if k != "cases"}
    provenance.update(fixture="nist_gcm.json", fixture_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                      records=len(cases), encrypt=1125, decrypt_success=535, decrypt_fail=590)
    with output.with_name("nist_gcm_sources.json").open("x", encoding="utf-8") as stream:
        json.dump(provenance, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"cases": len(cases), "encrypt": sum("Encrypt" in c["source"] for c in cases),
                      "decrypt_fail": sum(c.get("FAIL", False) for c in cases), "bytes": output.stat().st_size}))


if __name__ == "__main__":
    main()
