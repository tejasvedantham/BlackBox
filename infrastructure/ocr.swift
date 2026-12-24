import Foundation
import Vision
for file in CommandLine.arguments.dropFirst() {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(url: URL(fileURLWithPath: file)).perform([request])
    let items = (request.results ?? []).compactMap { line -> [String:Any]? in
        guard let first = line.topCandidates(1).first else {return nil}
        return ["text":first.string,"x":line.boundingBox.midX,"y":1-line.boundingBox.midY]
    }
    print(String(data:try JSONSerialization.data(withJSONObject:items),encoding:.utf8)!)
}
