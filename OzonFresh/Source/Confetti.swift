import SwiftUI

/// A single burst from the tin when the promo appears.
struct Confetti: View {
    let start: Date
    @State private var finished = false

    private static let lifetime = 2.05
    private static let maxDelay = 0.12

    private struct Piece {
        let color: Color
        let velocity: CGVector
        let delay: Double
        let spin: Double
        let size: Double
        let phase: Double
    }

    private static let pieces: [Piece] = {
        let colors = [Fresh.combo, Fresh.aqua, Color.pink, Color.orange, Color.indigo,
                      Color.green, Color.white, Color.red]
        return (0..<116).map { index in
            let angle = Double.random(in: -1.34...1.34)
            let speed = Double.random(in: 490...1040)
            let velocity = CGVector(dx: sin(angle) * speed * 0.68, dy: -cos(angle) * speed)
            return Piece(color: colors[index % colors.count], velocity: velocity,
                         delay: Double.random(in: 0...maxDelay), spin: Double.random(in: 5...15),
                         size: Double.random(in: 3.5...7), phase: Double.random(in: 0...6.28))
        }
    }()

    var body: some View {
        if !finished {
            TimelineView(.animation) { clock in
                burst(at: clock.date.timeIntervalSince(start))
            }
            .task {
                try? await Task.sleep(for: .seconds(Self.lifetime + Self.maxDelay))
                finished = true
            }
        }
    }

    private func burst(at time: Double) -> some View {
        let pieces = Self.pieces
        return Canvas { context, size in
            let origin = CGPoint(x: size.width / 2, y: size.height / 3)
            let scale = size.height / 874
            for piece in pieces {
                let age = time - piece.delay
                guard age > 0, age < Self.lifetime else { continue }
                let angle = age * piece.spin + piece.phase
                let x = piece.velocity.dx * (1 - exp(-2.5 * age)) / 2.5 + sin(angle) * 12 * age
                let y = piece.velocity.dy * (1 - exp(-0.9 * age)) / 0.9 + 388 * age * age
                var chip = context
                chip.translateBy(x: origin.x + x * scale, y: origin.y + y * scale)
                chip.rotate(by: .radians(angle))
                chip.scaleBy(x: max(0.12, abs(cos(1.6 * angle))), y: 1)
                let width = piece.size * scale
                let rect = CGRect(x: -width / 2, y: -width, width: width, height: width * 2)
                chip.fill(Path(roundedRect: rect, cornerRadius: 1), with: .color(piece.color))
            }
        }
    }
}
