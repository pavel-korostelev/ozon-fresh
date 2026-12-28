import AVFoundation
import Observation
import UIKit

private final class VideoPane: UIView {
    override class var layerClass: AnyClass { AVPlayerLayer.self }
    var movie: AVPlayerLayer { layer as! AVPlayerLayer }
}

final class MovieView: UIView {
    private var pane = VideoPane()
    private var previous: VideoPane?
    var movie: AVPlayerLayer { pane.movie }

    // Only during an explicit reset are two panes present. A still image
    // rendered by UIImageView changes the brightness of this BT.709 clip.
    func attach(_ player: AVPlayer) {
        if pane.superview != nil {
            previous = pane
            pane = VideoPane()
        }
        pane.frame = bounds
        pane.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        pane.movie.player = player
        insertSubview(pane, at: 0)
    }

    func revealIdle() async {
        guard let previous else { return }
        await withCheckedContinuation { continuation in
            UIView.animate(withDuration: 0.28, animations: {
                previous.alpha = 0
            }, completion: { _ in continuation.resume() })
        }
        previous.removeFromSuperview()
        previous.movie.player = nil
        self.previous = nil
    }
}

@Observable @MainActor
final class RoundPlayer: NSObject {
    enum Phase: String {
        case loading = "Подготовка", idle = "Ожидание", spinning = "Вращение"
        case win = "Выигрыш", resetting = "К началу", failed = "Ошибка"
    }
    private(set) var phase: Phase = .loading
    private(set) var stopped = 0
    private(set) var running = false
    private(set) var reports: [RoundReport] = []
    private(set) var error: String?
    let surface = MovieView()
    private var player = AVPlayer()
    private let pullTime = CMTime(value: 72, timescale: 60)
    private let stops = [2.8, 3.2, 3.6]
    private var duration = CMTime.zero
    private var link: CADisplayLink?
    private var output: AVPlayerItemVideoOutput?
    @ObservationIgnored private var meter = RoundMeter(sampleVideo: false)
    private var foreground = true
    private var autoCount = 0

    func prepare() async {
        guard player.currentItem == nil || phase == .resetting else { return }
        guard let url = Bundle.main.url(forResource: "Ikorsk", withExtension: "mp4") else {
            return fail("В сборке отсутствует Ikorsk.mp4")
        }
        let args = ProcessInfo.processInfo.arguments
        if let index = args.firstIndex(of: "-labAuto"), index + 1 < args.count {
            autoCount = min(Int(args[index + 1]) ?? 0, 100)
        }
        let item = AVPlayerItem(url: url)
        if args.contains("-sampleVideo") {
            let probe = AVPlayerItemVideoOutput(pixelBufferAttributes: CVPixelBufferAttributes())
            item.add(probe)
            output = probe
        }
        player = AVPlayer(playerItem: item)
        player.actionAtItemEnd = .pause
        player.isMuted = true
        surface.attach(player)
        do {
            duration = try await item.asset.load(.duration)
            try await cue()
        } catch { fail(error.localizedDescription) }
    }

    private func cue() async throws {
        guard await player.seek(to: pullTime, toleranceBefore: .zero, toleranceAfter: .zero) else {
            return fail("Не удалось открыть начальный кадр")
        }
        for _ in 0..<500 {
            if let error = player.currentItem?.error ?? player.error { throw error }
            if player.status == .readyToPlay && surface.movie.isReadyForDisplay { break }
            try await Task.sleep(for: .milliseconds(10))
        }
        guard player.status == .readyToPlay, surface.movie.isReadyForDisplay,
              await player.preroll(atRate: 1) else {
            return fail("Плеер не подготовил видео")
        }
        await surface.revealIdle()
        stopped = 0
        phase = .idle
        if autoCount > reports.count {
            Task {
                try? await Task.sleep(for: .milliseconds(reports.isEmpty ? 2200 : 900))
                pull()
            }
        }
    }

    func pull() {
        guard phase == .idle, foreground else { return }
        meter = RoundMeter(sampleVideo: output != nil)
        player.playImmediately(atRate: 1)
        running = true
        phase = .spinning
        let display = CADisplayLink(target: self, selector: #selector(tick(_:)))
        display.preferredFrameRateRange = CAFrameRateRange(minimum: 60, maximum: 60, preferred: 60)
        display.add(to: .main, forMode: .common)
        link = display
    }

    @objc private func tick(_ display: CADisplayLink) {
        let time = player.currentTime().seconds
        meter.tick(display, player: player, layer: surface.movie, output: output,
                   position: time - pullTime.seconds)
        if let error = player.currentItem?.error ?? player.error {
            return fail(error.localizedDescription)
        }
        if stopped < stops.count, time >= stops[stopped] {
            stopped += 1
            if stopped == stops.count { phase = .win }
        }
        if time >= duration.seconds - 0.001 && player.rate == 0 {
            display.invalidate()
            link = nil
            reports.append(meter.report())
            running = false
            if autoCount > 0 {
                do {
                    let url = URL.documentsDirectory.appending(path: "measurements.json")
                    try JSONEncoder().encode(reports).write(to: url, options: .atomic)
                } catch { return fail(error.localizedDescription) }
                if reports.count < autoCount {
                    Task {
                        try? await Task.sleep(for: .milliseconds(1000))
                        reset()
                    }
                }
            }
        }
    }

    func reset() {
        guard phase == .win, !running else { return }
        phase = .resetting
        Task { await prepare() }
    }

    func active(_ active: Bool) {
        guard foreground != active else { return }
        foreground = active
        guard running else { return }
        if active {
            player.playImmediately(atRate: 1)
            link?.isPaused = false
        } else {
            meter.interrupt()
            player.pause()
            link?.isPaused = true
        }
    }

    private func fail(_ message: String) {
        link?.invalidate()
        link = nil
        player.pause()
        running = false
        error = message
        phase = .failed
    }
}
