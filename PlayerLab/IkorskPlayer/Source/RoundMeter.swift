import AVFoundation
import QuartzCore

/// Display-link ticks measure the main run loop. Optional video taps measure
/// the PTS available to AVPlayerItemVideoOutput, not the physical display.
struct RoundReport: Codable {
    let elapsedMS: Double
    let firstAdvanceMS: Double?
    let intervals: [Double]
    let videoFrames: [Int]?
    let startingWaits: Int
    let waitPositions: [Double]
    let layerNotReady: Int
    let interrupted: Bool

    var hertz: Double {
        guard !intervals.isEmpty else { return 0 }
        return 1000 * Double(intervals.count) / intervals.reduce(0, +)
    }

    var p95: Double {
        guard !intervals.isEmpty else { return 0 }
        return intervals.sorted()[Int(ceil(Double(intervals.count) * 0.95)) - 1]
    }

    var longIntervals: Int { intervals.filter { $0 > 25 }.count }
}

@MainActor
struct RoundMeter {
    private let started = CACurrentMediaTime()
    private var previous: Double?
    private var intervals = [Double]()
    private var firstAdvance: Double?
    private var startingWaits = 0
    private var waitPositions = [Double]()
    private var layerNotReady = 0
    private var interrupted = false
    private var videoFrames: [Int]?

    init(sampleVideo: Bool) {
        intervals.reserveCapacity(330)
        if sampleVideo { videoFrames = [] }
    }

    mutating func interrupt() {
        interrupted = true
        previous = nil
    }

    mutating func tick(_ link: CADisplayLink, player: AVPlayer, layer: AVPlayerLayer,
                       output: AVPlayerItemVideoOutput?, position: Double) {
        if let previous { intervals.append((link.timestamp - previous) * 1000) }
        previous = link.timestamp
        if firstAdvance == nil, position > 0.0001 {
            firstAdvance = (CACurrentMediaTime() - started) * 1000
        }
        if player.timeControlStatus == .waitingToPlayAtSpecifiedRate {
            if firstAdvance == nil { startingWaits += 1 } else { waitPositions.append(position) }
        }
        if !layer.isReadyForDisplay { layerNotReady += 1 }

        if let output {
            let time = output.itemTime(forHostTime: link.targetTimestamp)
            if output.hasNewPixelBuffer(forItemTime: time) {
                let frame = output.pixelBufferAndDisplayTime(forItemTime: time)
                if frame.pixelBuffer != nil, frame.itemTimeForDisplay.isNumeric {
                    videoFrames?.append(Int((frame.itemTimeForDisplay.seconds * 60).rounded()) + 1)
                }
            }
        }
    }

    func report() -> RoundReport {
        RoundReport(elapsedMS: (CACurrentMediaTime() - started) * 1000,
                    firstAdvanceMS: firstAdvance, intervals: intervals, videoFrames: videoFrames,
                    startingWaits: startingWaits, waitPositions: waitPositions,
                    layerNotReady: layerNotReady, interrupted: interrupted)
    }
}
