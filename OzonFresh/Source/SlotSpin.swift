import CoreGraphics
import Foundation

/// Timing follows the 60 fps Blender scene. Frame 73 is the start of a round.
struct SlotSpin: Equatable {
    static let stops = [1.60, 2.00, 2.40]
    static let initial = [3, 1, 7]  // Cherry, lemon, carrot. Slot zero is the tin.
    static let jackpot = stops[2]
    static let release = (246.0 - 73) / 60
    static let delivered = (304.0 - 73) / 60
    static let finish = jackpot + 2.25

    let start: Date
    let replay: Bool
    let reduced: Bool
    let initialLever: Double

    func elapsed(_ date: Date) -> TimeInterval {
        max(0, date.timeIntervalSince(start))
    }

    private func ease(_ t: Double) -> Double {
        let u = max(0, min(1, t))
        return u * u * (3 - 2 * u)
    }

    func lever(_ time: Double) -> Int {
        // Frames 85–88 hold the handle down before the spring pulls it up.
        let pull = initialLever + (1 - initialLever) * ease(time / 0.2)
        let spring = ease((31.0 / 60 - time) / (16.0 / 60))
        return Int((18 * min(pull, spring)).rounded())
    }

    /// The last drum comes to rest one click early, then slowly rolls into place.
    func phase(_ column: Int, at time: Double) -> Double {
        let release = 7.0 / 60
        let last = column == 2
        let stop = last ? 1.8 : Self.stops[column]
        let t = min(1, max(0, (time - release) / (stop - release)))
        let up = 0.12, down = 0.34
        let area = 1 - (up + down) * 0.5
        let progress: Double
        if t < up {
            progress = t * t / (2 * up * area)
        } else if t < 1 - down {
            progress = (t - up * 0.5) / area
        } else {
            progress = 1 - (1 - t) * (1 - t) / (2 * down * area)
        }
        let initial = replay ? 0 : Self.initial[column]
        let target = 8 * (2 + column) - (last ? 1 : 0)
        let finalClick = last ? ease((time - 2.15) / 0.25) : 0
        return Double(initial) + Double(target - initial) * progress + finalClick
    }

    /// Displacements of the independent cabinet layer, in 1200 px projection space.
    func recoil(_ time: Double) -> CGSize {
        let frame = time * 60
        if frame < 18 {
            return CGSize(width: -sin(frame * .pi / 6) * (1 - frame/18) * 4, height: 0)
        }
        let hop = (time - Self.jackpot) * 60
        guard hop > 0, hop < 24 else { return .zero }
        let t = hop <= 16 ? hop/16 : (hop-16)/8
        return CGSize(width: 0, height: -4*t*(1-t)*(hop <= 16 ? 21 : 4))
    }
}
