import AVFoundation
import SwiftUI

/// The active pane holds its last frame while the second pane prepares the
/// next pull. Both use the same video colour conversion, including at rest.
@MainActor @Observable
final class StudioMovie {
    private static let pullTime = CMTime(value: 72, timescale: 60)
    private let first: URL
    private let replay: URL
    private var front = MoviePane()
    private var standby = MoviePane()
    private var start: CMTime = .zero
    private var preparation: Task<Void, Never>?
    private var active = false
    private var prepared = false
    let surface = UIView()
    private(set) var ready = false
    private(set) var failed = false

    init?() {
        guard let first = Bundle.main.url(forResource: "Ikorsk", withExtension: "mp4"),
              let replay = Bundle.main.url(forResource: "Ikorsk-Replay", withExtension: "mp4")
        else { return nil }
        self.first = first
        self.replay = replay
        for pane in [standby, front] {
            pane.autoresizingMask = [.flexibleWidth, .flexibleHeight]
            surface.addSubview(pane)
        }
    }

    /// The one-off lever hint ends before the pull. Seeking on a tap would
    /// otherwise have to decode the first 72 frames of the file again.
    func prepare() async {
        do {
            try await front.cue(first, at: .zero, end: Self.pullTime)
            try await standby.cue(first, at: Self.pullTime)
            prepared = true
            ready = true
            if active { front.player.playImmediately(atRate: 1) }
        } catch is CancellationError {
        } catch {
            failed = true
        }
    }

    func setActive(_ visible: Bool) {
        guard visible != active else { return }
        active = visible
        guard prepared, let item = front.player.currentItem else { return }
        if !visible {
            front.player.pause()
        } else {
            let end = item.forwardPlaybackEndTime.isNumeric ? item.forwardPlaybackEndTime : item.duration
            if item.currentTime() < end { front.player.playImmediately(atRate: 1) }
        }
    }

    func pull(repeating: Bool) {
        ready = false
        start = repeating ? .zero : Self.pullTime
        let previous = front
        front = standby
        standby = previous
        let interrupted = previous.player.rate != 0
        previous.player.pause()
        surface.bringSubviewToFront(previous)
        front.alpha = 1
        front.player.playImmediately(atRate: 1)
        // A tap can interrupt either the hint or the last pieces of confetti.
        if interrupted {
            UIView.animate(withDuration: 0.075) { previous.alpha = 0 }
        } else {
            previous.alpha = 0
        }

        preparation = Task {
            do {
                try await Task.sleep(for: .milliseconds(300))
                try await previous.cue(replay, at: .zero)
                ready = true
            } catch is CancellationError {
            } catch {
                failed = true
            }
        }
    }

    /// Synchronise haptics, VoiceOver and the button with the media clock,
    /// even if the app was backgrounded halfway through a spin.
    func wait(until seconds: Double) async throws {
        while true {
            try Task.checkCancellation()
            if front.player.currentItem?.status == .failed {
                failed = true
                throw CancellationError()
            }
            let remaining = seconds - (front.player.currentTime() - start).seconds
            guard remaining > 0 else { return }
            try await Task.sleep(for: .seconds(remaining))
        }
    }

    func clear() {
        prepared = false
        ready = false
        active = false
        preparation?.cancel()
        for pane in [front, standby] {
            pane.player.pause()
            pane.player.replaceCurrentItem(with: nil)
        }
    }
}

private final class MoviePane: UIView {
    override class var layerClass: AnyClass { AVPlayerLayer.self }
    private var video: AVPlayerLayer { layer as! AVPlayerLayer }
    let player = AVPlayer()

    func cue(_ url: URL, at position: CMTime, end: CMTime = .invalid) async throws {
        try Task.checkCancellation()
        if (player.currentItem?.asset as? AVURLAsset)?.url != url {
            let item = AVPlayerItem(url: url)
            item.forwardPlaybackEndTime = end
            player.actionAtItemEnd = .pause
            player.isMuted = true
            player.replaceCurrentItem(with: item)
            video.player = player
        }
        let sought = await player.seek(to: position, toleranceBefore: .zero, toleranceAfter: .zero)
        for _ in 0..<300 {
            if player.status == .readyToPlay && video.isReadyForDisplay { break }
            if player.currentItem?.status == .failed { break }
            try await Task.sleep(for: .milliseconds(10))
        }
        try Task.checkCancellation()
        guard sought, player.status == .readyToPlay, video.isReadyForDisplay,
              await player.preroll(atRate: 1) else { throw CocoaError(.fileReadCorruptFile) }
        try Task.checkCancellation()
    }
}

/// The movie is the 1200 × 1710 crop starting at y = 690 of the last
/// 1200 × 3000 camera pose. The same refrigerator stays behind the crop.
struct StudioSurface: UIViewRepresentable {
    let movie: StudioMovie

    func makeUIView(context: Context) -> UIView { movie.surface }
    func updateUIView(_ uiView: UIView, context: Context) {}
}
