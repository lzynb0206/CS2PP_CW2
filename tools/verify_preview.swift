// Optional macOS-only verification; not part of the Python application.
// Usage: swift tools/verify_preview.swift evidence/desktop-preview.png
import Foundation
import Vision

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let request = VNDetectBarcodesRequest()
request.symbologies = [.qr]
do {
    try VNImageRequestHandler(url: url, options: [:]).perform([request])
    let values = (request.results ?? []).compactMap { $0.payloadStringValue }
    print("Desktop preview decoded: \(values)")
    guard values == ["known"] else { exit(1) }
    print("PASS: rendered desktop preview decodes to the original input.")
} catch {
    print("FAIL: \(error)")
    exit(1)
}
