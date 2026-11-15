"""Freeze V1/V2 × four ECC levels × two payloads × eight masks independently.

Pass the separately obtained official Nayuki qrcodegen.py, never installed or
shipped with the app. Normal tests read the resulting JSON only.
"""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def main():
    source = Path(sys.argv[1])
    module_spec = importlib.util.spec_from_file_location("spec_reference", source)
    ref = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(ref)
    code, segment = ref.QrCode, ref.QrSegment
    levels = dict(zip("LMQH", (code.Ecc.LOW, code.Ecc.MEDIUM, code.Ecc.QUARTILE, code.Ecc.HIGH)))
    cases = []
    for version in (1, 2):
        for level, ecc in levels.items():
            data_count = code._get_num_data_codewords(version, ecc)
            capacity = (data_count * 8 - 12) // 8
            boundary = (" \x00\r\n\xa0éÿ<>abcd" * 3)[:capacity]
            for text in ("known", boundary):
                segments = [segment.make_bytes(text.encode("latin-1"))]
                candidates = []
                for mask in range(8):
                    qr = code.encode_segments(segments, ecc, version, version, mask, False)
                    candidates.append(dict(mask=mask, total=qr._get_penalty_score(),
                                           matrix=["".join(str(int(qr.get_module(c, r))) for c in range(qr.get_size()))
                                                   for r in range(qr.get_size())]))
                automatic = code.encode_segments(segments, ecc, version, version, -1, False)
                cases.append(dict(version=version, ecc=level, text=text, capacity=capacity,
                                  data_codewords=data_count,
                                  ecc_per_block=code._ECC_CODEWORDS_PER_BLOCK[ecc.ordinal][version],
                                  blocks=code._NUM_ERROR_CORRECTION_BLOCKS[ecc.ordinal][version],
                                  auto_mask=automatic.get_mask(), candidates=candidates))
    fixture = dict(source="https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py",
                   source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   configuration="ISO-8859-1 byte mode; fixed version/ECC; boostecl=False", cases=cases)
    path = Path(__file__).resolve().parents[1] / "tests" / "specification_reference.json"
    path.write_text(json.dumps(fixture, ensure_ascii=True, indent=2) + "\n")
    print("Frozen 128 matrices/totals and 16 automatic masks across all eight specifications.")


if __name__ == "__main__":
    main()
