import SwiftUI

/// All positions use the same 1200 × 850 crop around the optical axis of focus.jpg.
struct SlotFace: View {
    let spin: SlotSpin?
    let time: Double
    let won: Bool

    private static let symbols = tiles(in: "Reel.png", columns: 1, rows: 8)
    private static let poses = tiles(in: "lever.jpg", columns: 5, rows: 4)

    /// Decode each sheet once. Drawing just the selected tile avoids resampling
    /// the entire lever sheet while the first few frames are playing.
    private static func tiles(in name: String, columns: Int, rows: Int) -> [Image] {
        let source = BundleArt.image("Fridge/\(name)")
        let bitmap = (source.preparingForDisplay() ?? source).cgImage!
        let w = bitmap.width / columns, h = bitmap.height / rows
        return (0..<(columns * rows)).map { index in
            let box = CGRect(x: index % columns * w, y: index / columns * h, width: w, height: h)
            return Image(decorative: bitmap.cropping(to: box)!, scale: 1)
        }
    }

    var body: some View {
        let icons = Self.symbols
        let lever = Self.poses[spin?.lever(time) ?? 0]
        ZStack {
            Canvas { context, size in
                context.scaleBy(x: size.width / 1200, y: size.width / 1200)
                for column in 0..<3 {
                    let rest = won ? 0 : SlotSpin.initial[column]
                    let phase = spin?.phase(column, at: time) ?? Double(rest)
                    let previous = spin?.phase(column, at: time - 0.01) ?? phase
                    drawDrum(context, column: column, phase: phase, speed: phase - previous, icons: icons)
                }
            }
            .blendMode(.multiply)

            Canvas { context, size in
                context.scaleBy(x: size.width / 1200, y: size.width / 1200)
                context.draw(lever, in: CGRect(x: 960, y: 125, width: 240, height: 600))
                if spin != nil || won { bulbs(&context) }
            }
        }
    }

    /// Project the top and bottom of each symbol around the axle. The clip
    /// keeps the moving print inside the raised gold bezel and its dividers.
    private func drawDrum(_ context: GraphicsContext, column: Int, phase: Double,
                          speed: Double, icons: [Image]) {
        let x = 298.0 + Double(column) * 232.5
        let window = CGRect(x: x - 108, y: 335, width: 216, height: 250)
        var drum = context
        drum.clip(to: Path(roundedRect: window, cornerRadius: 16))
        if speed > 0.015 {
            drum.addFilter(.blur(radius: min(4, speed * 19)))
        }
        func edge(_ delta: Double) -> Double {
            let angle = delta * .pi / 4
            let perspective = 1 + (1 - cos(angle)) * 0.253 / 3.04
            return 460 + 284 * sin(angle) / perspective
        }
        let middle = Int(phase.rounded())
        for index in (middle - 1)...(middle + 1) {
            let delta = phase - Double(index)
            let top = edge(delta - 0.5)
            let bottom = edge(delta + 0.5)
            guard abs(delta) < 1, bottom >= window.minY && top <= window.maxY else { continue }
            // Let the adjacent symbols disappear under the curved lip at each stop.
            drum.opacity = min(1, (1 - abs(delta)) * 8)
            let rect = CGRect(x: x - 116, y: top, width: 232, height: bottom - top)
            // The strip is wrapped from bottom to top in Blender.
            drum.draw(icons[(8 - index % 8) % 8], in: rect)
        }
    }

    private func bulbs(_ context: inout GraphicsContext) {
        context.blendMode = .plusLighter
        let wave = Int(time * 11)
        func light(_ x: Double, _ y: Double, _ index: Int) {
            let center = CGPoint(x: x, y: y)
            let strength = won ? 0.88 + 0.12 * cos(time * 15) : ((index + wave) % 3 == 0 ? 0.96 : 0.17)
            let gradient = Gradient(colors: [
                Color.white.opacity(strength), Color.yellow.opacity(0.44 * strength),
                Color.orange.opacity(0.16 * strength), .clear
            ])
            let spot = Path(ellipseIn: CGRect(x: x - 45, y: y - 45, width: 90, height: 90))
            context.fill(spot, with: .radialGradient(gradient, center: center, startRadius: 3, endRadius: 45))
        }
        for i in -6...6 {
            let x = Double(i) * 57
            light(529 + x, 102 + 973 - sqrt(973 * 973 - x * x), i + 6)
        }
        for (i, y) in [335.0, 397, 522, 585].enumerated() {
            light(121, y, 3 - i)
            light(939, y, i)
        }
    }
}
