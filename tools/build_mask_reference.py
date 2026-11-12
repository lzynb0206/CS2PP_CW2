"""Optional developer tool: freeze independent reference data, not application code.

Pass a separately obtained Project Nayuki qrcodegen.py path. This file is not
installed or shipped with the app. Normal tests read the resulting JSON only.
Source: https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py
"""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def main():
    source = Path(sys.argv[1])
    spec = importlib.util.spec_from_file_location("reference_qrcodegen", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    code, segment = module.QrCode, module.QrSegment
    fixture = {
        "source": "https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "configuration": "Version 1, ECC LOW, ISO-8859-1 byte mode, boostecl=False; N3 scaled ratios/exterior light border",
        "cases": [],
    }
    for text in ("known", "We've succeeded!", "~¡256_-_aA&ñ", " a ", "a" * 17):
        segments = [segment.make_bytes(text.encode("iso-8859-1"))]
        candidates = []
        for mask in range(8):
            qr = code.encode_segments(segments, code.Ecc.LOW, 1, 1, mask, False)
            candidates.append({
                "mask": mask, "total": qr._get_penalty_score(),
                "matrix": ["".join(str(int(qr.get_module(col, row))) for col in range(21)) for row in range(21)],
            })
        automatic = code.encode_segments(segments, code.Ecc.LOW, 1, 1, -1, False)
        fixture["cases"].append({"text": text, "auto_mask": automatic.get_mask(), "candidates": candidates})
    destination = Path(__file__).resolve().parents[1] / "tests" / "mask_reference.json"
    destination.write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n")
    print(f"Frozen 40 reference matrices/totals and 5 automatic selections: {destination.name}")


if __name__ == "__main__":
    main()
