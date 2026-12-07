// Faces in a folder of frames, by Apple's Vision framework (on the Mac; no model to download).
// Usage: faces <folder>   -> JSON on stdout: {"00001.jpg": [{"x","y","w","h","mouth","conf"}], ...}
// x, y: the face's centre as a share of the frame (top-left origin); w, h: its size as a share;
// mouth: how open the inner lips are, as a share of the face's height (-1 when no landmarks).
// Used by src/speakercrop.py to keep the speaker in the centre of every cropped shape
// (Chris, 5 December 2026: "We should always ensure the speaker is centre").
import Foundation
import ImageIO
import Vision

let folder = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "."
let names = ((try? FileManager.default.contentsOfDirectory(atPath: folder)) ?? [])
    .filter { $0.hasSuffix(".jpg") || $0.hasSuffix(".png") }.sorted()
var out: [String: [[String: Double]]] = [:]
for name in names {
    let url = URL(fileURLWithPath: folder).appendingPathComponent(name)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(src, 0, nil) else { continue }
    let request = VNDetectFaceLandmarksRequest()
    try? VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    var faces: [[String: Double]] = []
    for face in request.results ?? [] {
        let box = face.boundingBox
        var mouth = -1.0
        if let lips = face.landmarks?.innerLips {
            let ys = lips.normalizedPoints.map { Double($0.y) }
            if let hi = ys.max(), let lo = ys.min() { mouth = hi - lo }
        }
        faces.append(["x": Double(box.midX), "y": 1.0 - Double(box.midY), "w": Double(box.width),
                      "h": Double(box.height), "mouth": mouth, "conf": Double(face.confidence)])
    }
    out[name] = faces
}
let data = try JSONSerialization.data(withJSONObject: out, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
