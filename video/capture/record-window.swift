// Records one window of a running app to a movie, at Retina size and 60 fps, even while other
// windows cover it. Needs Screen Recording permission: run it from the app's Terminal panel.
//   swiftc -O video/capture/record-window.swift -o /tmp/claude/record-window
//   record-window <app name part> <seconds> <out.mov>
import AppKit
import AVFoundation
import Foundation
import ScreenCaptureKit

final class Recorder: NSObject, SCStreamOutput {
    let writer: AVAssetWriter, input: AVAssetWriterInput
    var started = false
    init(url: URL, width: Int, height: Int) throws {
        try? FileManager.default.removeItem(at: url)
        writer = try AVAssetWriter(url: url, fileType: .mov)
        input = AVAssetWriterInput(mediaType: .video, outputSettings: [
            AVVideoCodecKey: AVVideoCodecType.hevc, AVVideoWidthKey: width, AVVideoHeightKey: height,
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 60_000_000, AVVideoExpectedSourceFrameRateKey: 60],
        ])
        input.expectsMediaDataInRealTime = true
        writer.add(input)
        writer.startWriting()
    }
    func stream(_ stream: SCStream, didOutputSampleBuffer buffer: CMSampleBuffer, of type: SCStreamOutputType) {
        guard type == .screen, buffer.isValid,
              let attachments = CMSampleBufferGetSampleAttachmentsArray(buffer, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]],
              let raw = attachments.first?[.status] as? Int, SCFrameStatus(rawValue: raw) == .complete else { return }
        if !started { started = true; writer.startSession(atSourceTime: CMSampleBufferGetPresentationTimeStamp(buffer)) }
        if input.isReadyForMoreMediaData { input.append(buffer) }
    }
}

_ = NSApplication.shared
let arguments = CommandLine.arguments
let name = arguments[1].lowercased(), seconds = Double(arguments[2])!, out = URL(fileURLWithPath: arguments[3])
Task {
    do {
        var window: SCWindow?
        for _ in 0..<200 {
            let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
            window = content.windows.filter { ($0.owningApplication?.applicationName.lowercased().contains(name) ?? false) && $0.frame.width > 700 }.first
            if window != nil { break }
            try await Task.sleep(for: .milliseconds(100))
        }
        guard let window else { print("no window"); exit(1) }
        let config = SCStreamConfiguration()
        let width = Int(window.frame.width) * 2, height = Int(window.frame.height) * 2
        config.width = width; config.height = height
        config.minimumFrameInterval = CMTime(value: 1, timescale: 60)
        config.showsCursor = false
        config.captureResolution = .best
        config.scalesToFit = true
        config.queueDepth = 8
        config.ignoreShadowsSingleWindow = true
        let recorder = try Recorder(url: out, width: width, height: height)
        let stream = SCStream(filter: SCContentFilter(desktopIndependentWindow: window), configuration: config, delegate: nil)
        try stream.addStreamOutput(recorder, type: .screen, sampleHandlerQueue: DispatchQueue(label: "frames"))
        try await stream.startCapture()
        print("recording \(width)x\(height)")
        // Stops early when the stop file appears.
        let stop = out.path + ".stop"
        let end = Date().addingTimeInterval(seconds)
        while Date() < end, !FileManager.default.fileExists(atPath: stop) { try await Task.sleep(for: .milliseconds(30)) }
        try? FileManager.default.removeItem(atPath: stop)
        try await stream.stopCapture()
        recorder.input.markAsFinished()
        await recorder.writer.finishWriting()
        print("wrote \(out.path)")
        exit(0)
    } catch { print("failed: \(error)"); exit(1) }
}
RunLoop.main.run()
