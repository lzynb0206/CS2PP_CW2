// macOS-only independent decoder check; the Python application does not depend on Swift.
// swift tools/verify_appearance.swift evidence/appearance-scan
import Foundation
import Vision

let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let files = try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil)
    .filter { $0.pathExtension == "png" }.sorted { $0.lastPathComponent < $1.lastPathComponent }
guard !files.isEmpty else { print("FAIL: no scan samples"); exit(1) }
var failures = 0
for url in files {
    let request = VNDetectBarcodesRequest()
    request.symbologies = [.qr]
    do {
        try VNImageRequestHandler(url: url, options: [:]).perform([request])
        let values = (request.results ?? []).compactMap { $0.payloadStringValue }
        let passed = values == ["known"]
        print("\(passed ? "PASS" : "FAIL"): \(url.lastPathComponent) -> \(values)")
        if !passed { failures += 1 }
    } catch {
        print("FAIL: \(url.lastPathComponent): \(error)")
        failures += 1
    }
}
print("\(files.count - failures)/\(files.count) images decoded to known. Software image checks only; target device scanning still required.")
exit(failures == 0 ? 0 : 1)
