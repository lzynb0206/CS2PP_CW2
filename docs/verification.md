# Version 1.0 verification

Verified on this Mac with Python 3.13.9, numpy 2.5.4, reedsolo 1.7.0 and
matplotlib 3.11.2. See `requirements.txt` for the direct dependency pins.

1. **Reference matrix:** all 441 modules for `known` match the Version 1-L,
   mask-0, byte-mode reference printed on page 13 of the supplied assignment.
   The fixture in `tests/known_reference.txt` was sampled from the PDF image,
   not from the program under test.
2. **Prescribed demonstrations:** `demo_1`, `demo_2` and `demo_3` succeed;
   `demo_4` stops at the unsupported character α and retains its partial trace;
   `demo_5` records 25 input bytes and reports the 17-byte capacity limit.
3. **Tests:** eight unittest tests cover the reference matrix, recovered payloads
   and whitespace, maximum capacity, rejection and partial logs, computed format
   bits, PNG dimensions and quiet zone, HTTP generation, recovery after errors,
   and rejection of requests from foreign origins. Results:
   [test-results.txt](../evidence/test-results.txt).
4. **Independent scan:** macOS Vision (`VNDetectBarcodesRequest`) decoded the
   three generated PNGs to their exact input strings, including `¡` and `ñ`.
   Vision was an external verification tool, not a Python dependency or part of
   the QR implementation. Results: [decoder-results.txt](../evidence/decoder-results.txt).
5. **Browser flow:** actual Chrome clicks verified input, generation, PNG
   download, Information, unsupported characters, excess capacity, subsequent
   successful generation, clear, and the 390px mobile layout. No JavaScript
   execution errors were observed. The downloaded PNG equals the CLI PNG.
6. **CLI:** interactive input successfully creates an image and log; unsupported
   text exits with status 2 and still writes the partial log.

Screenshots:

- [Generation and save controls](../evidence/web-success.png)
- [Information expanded](../evidence/web-information.png)
- [Invalid input and cleared preview](../evidence/web-error.png)
- [Narrow-screen layout](../evidence/web-mobile.png)

These checks do not replace the required live phone-scanning demonstration,
the teaching-lab PC demonstration, or validation of the interface tools taught
in class. Personal enhancement tests and a successful school GitLab pipeline
are future coursework stages, not claimed by this baseline.
