"""Freeze extra decoder boundary cases using a separately obtained reference source.

Usage: python -m tools.build_decode_reference /path/to/qrcodegen.py
The application and ordinary tests do not import this external QR implementation.
"""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def main():
    source = Path(sys.argv[1])
    spec = importlib.util.spec_from_file_location("decode_reference", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    code, segment = module.QrCode, module.QrSegment
    cases = []
    latin = " \x00\r\n\xa0éÿ<> "
    settings = [("controls", [segment.make_bytes(latin.encode("latin-1"))], 1, "L", latin),
                ("two_segments", [segment.make_bytes(b"ab"), segment.make_bytes(b" c")], 1, "L", "ab c"),
                ("version_2", [segment.make_bytes(b"known")], 2, "L", "known"),
                ("version_3", [segment.make_bytes(b"known")], 3, "L", None),
                ("numeric", [segment.make_numeric("12345678")], 1, "L", None),
                ("alphanumeric", [segment.make_alphanumeric("KNOWN")], 1, "L", None),
                ("eci", [segment.make_eci(26), segment.make_bytes("你好".encode())], 1, "L", None)]
    for level in "MQH":
        settings.append((f"ecc_{level}", [segment.make_bytes(b"known")], 1, level, "known"))
    levels = dict(zip("LMQH", (code.Ecc.LOW, code.Ecc.MEDIUM, code.Ecc.QUARTILE, code.Ecc.HIGH)))
    for name, segments, version, level, expected in settings:
        qr = code.encode_segments(segments, levels[level], version, version, 5, False)
        cases.append(dict(name=name, text=expected, version=version, ecc=level, mask=5,
                          matrix=["".join(str(int(qr.get_module(c, r))) for c in range(qr.get_size()))
                                  for r in range(qr.get_size())]))
    fixture = dict(source="https://github.com/nayuki/QR-Code-generator/blob/master/python/qrcodegen.py",
                   source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), cases=cases)
    path = Path(__file__).resolve().parents[1] / "tests" / "decode_reference.json"
    path.write_text(json.dumps(fixture, ensure_ascii=True, indent=2) + "\n")
    print(f"Frozen {len(cases)} independent decoding boundary cases.")


if __name__ == "__main__":
    main()
