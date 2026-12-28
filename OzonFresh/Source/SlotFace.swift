import SwiftUI

enum SlotLight: String {
    case idle = "focus", playing = "spin", prize = "win"

    static let step: TimeInterval = 0.1

    static func isLit(_ bulb: Int, at time: TimeInterval) -> Bool {
        (bulb + Int(time / step)).isMultiple(of: 3)
    }
}

/// Keep the three lighting passes decoded during a round. Image opacity is
/// animated separately from the drum clock so lighting never resets a spin.
struct LightingPass: View {
    let light: SlotLight
    let cabinet: Bool

    @MainActor private struct Plate {
        let room: UIImage
        let machine: UIImage

        init(_ name: String) {
            func decoded(_ suffix: String) -> UIImage {
                let image = BundleArt.image("Fridge/" + name + suffix)
                return image.preparingForDisplay() ?? image
            }
            room = decoded(".jpg")
            machine = decoded("-machine.png")
        }
    }

    private static let plates = [SlotLight.idle, .playing, .prize].map { Plate($0.rawValue) }
    @Environment(\.accessibilityReduceMotion) private var reduced

    private func plate(_ index: Int) -> some View {
        let pass = Self.plates[index]
        return Image(uiImage: cabinet ? pass.machine : pass.room)
            .resizable()
            .interpolation(.high)
    }

    var body: some View {
        ZStack {
            plate(0)
            plate(1).opacity(light == .playing ? 1 : 0)
            plate(2).opacity(light == .prize ? 1 : 0)
        }
        .animation(reduced ? nil : .easeInOut(duration: light == .playing ? 0.19 : 0.12), value: light)
    }
}

/// Positions use the 1200 × 1080 transparent crop around the optical axis.
struct SlotFace: View {
    let spin: SlotSpin?
    let time: Double
    let light: SlotLight
    let invitation: Double

    private static let symbols = tiles(in: "Reel.png", columns: 1, rows: 8)
    private static let poses = tiles(in: "lever.png", columns: 5, rows: 5)

    private static func tiles(in name: String, columns: Int, rows: Int) -> [Image] {
        let source = BundleArt.image("Fridge/" + name)
        let bitmap = (source.preparingForDisplay() ?? source).cgImage!
        let w = bitmap.width / columns, h = bitmap.height / rows
        return (0..<(columns * rows)).map { index in
            let box = CGRect(x: index % columns * w, y: index / columns * h, width: w, height: h)
            return Image(decorative: bitmap.cropping(to: box)!, scale: 1)
        }
    }

    var body: some View {
        let icons = Self.symbols
        // The lever atlas has 19 pull angles, five idle poses and a warm resting pose.
        let pose: Int = switch light {
        case .idle: 19 + Int((4 * invitation).rounded())
        case .playing: spin?.lever(time) ?? 0
        case .prize: 24
        }
        let lever = Self.poses[pose]
        let lights = SlotProjection.shared.bulbs
        ZStack {
            LightingPass(light: light, cabinet: true)
            Canvas { context, size in
                context.scaleBy(x: size.width / 1200, y: size.width / 1200)
                for column in 0..<3 {
                    let rest = light == .prize ? 0 : SlotSpin.initial[column]
                    let phase = spin?.phase(column, at: time) ?? Double(rest)
                    let previous = spin?.phase(column, at: time - 0.01) ?? phase
                    drawDrum(context, column: column, phase: phase, speed: phase - previous, icons: icons)
                }
            }
            .blendMode(.multiply)

            Canvas { context, size in
                context.scaleBy(x: size.width / 1200, y: size.width / 1200)
                context.draw(lever, in: CGRect(x: 960, y: 120, width: 240, height: 720))
                bulbs(&context, lights)
            }
        }
    }

    private func drawDrum(_ context: GraphicsContext, column: Int, phase: Double,
                          speed: Double, icons: [Image]) {
        let x = 298.0 + Double(column) * 232.5
        let window = CGRect(x: x - 108, y: 355, width: 216, height: 370)
        var drum = context
        drum.clip(to: Path(roundedRect: window, cornerRadius: 16))
        if speed > 0.015 { drum.addFilter(.blur(radius: min(6.5, speed * 32))) }
        // Project the curved edges of the paper through the final Blender lens.
        func edge(_ delta: Double) -> Double {
            let angle = delta * .pi / 4
            let perspective = 1 + (1 - cos(angle)) * 0.253 / 2.64
            return 540 + 284 * sin(angle) / perspective
        }
        let middle = Int(phase.rounded())
        for index in (middle - 1)...(middle + 1) {
            let delta = phase - Double(index)
            let top = edge(delta - 0.5)
            let bottom = edge(delta + 0.5)
            guard bottom >= window.minY && top <= window.maxY else { continue }
            // Leave a glimpse of the adjacent symbols even at rest. The strip
            // wraps from bottom to top in Blender.
            let rect = CGRect(x: x - 116, y: top, width: 232, height: bottom - top + 0.5)
            drum.draw(icons[(8 - index % 8) % 8], in: rect)
        }
        let shadow = Gradient(stops: [
            .init(color: .black.opacity(0.29), location: 0),
            .init(color: .clear, location: 0.20),
            .init(color: .clear, location: 0.80),
            .init(color: .black.opacity(0.26), location: 1)
        ])
        context.fill(Path(roundedRect: window, cornerRadius: 16),
                     with: .linearGradient(shadow, startPoint: CGPoint(x: x, y: window.minY),
                                           endPoint: CGPoint(x: x, y: window.maxY)))
    }

    private func bulbs(_ context: inout GraphicsContext, _ lights: [CGPoint]) {
        context.blendMode = .plusLighter
        for (i, point) in lights.enumerated() {
            let strength: Double
            switch light {
            case .idle: strength = 0.18 + invitation * (i.isMultiple(of: 2) ? 0.35 : 0.03)
            case .playing: strength = SlotLight.isLit(i, at: time) ? 1 : 0.11
            case .prize: strength = 0.87 + 0.13 * cos(time * 15)
            }
            let center = CGPoint(x: point.x, y: point.y - 960)
            let gradient = Gradient(colors: [
                Color.white.opacity(strength), Color.yellow.opacity(0.42 * strength),
                Color.orange.opacity(0.18 * strength), .clear
            ])
            let spot = Path(ellipseIn: CGRect(x: center.x - 55, y: center.y - 55, width: 110, height: 110))
            context.fill(spot, with: .radialGradient(gradient, center: center, startRadius: 4, endRadius: 55))
        }
    }
}
