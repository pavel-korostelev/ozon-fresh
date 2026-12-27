import SwiftUI

/// Match the mechanical stops in the 60 fps Blender scene, measured from frame 73.
struct SlotSpin: Equatable {
    static let stops = [1.60, 2.00, 2.40]
    static let initial = [3, 1, 2]
    static let jackpot = stops[2]

    let start: Date
    let replay: Bool
    let reduced: Bool

    func elapsed(_ date: Date) -> TimeInterval {
        max(0, date.timeIntervalSince(start))
    }

    func lever(_ time: Double) -> Int {
        let position = min(1, max(0, min(time / 0.2, (0.55 - time) / 0.30)))
        return Int((19 * position * position * (3 - 2 * position)).rounded())
    }

    /// Unwrapped symbol index. Each stop is a whole number of turns from caviar.
    func phase(_ column: Int, at time: Double) -> Double {
        let release = 7.0 / 60
        let t = min(1, max(0, (time - release) / (Self.stops[column] - release)))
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
        return Double(initial) + Double(8 * (2 + column) - initial) * progress
    }
}

struct JackpotView: View {
    let safeArea: EdgeInsets
    let close: () -> Void

    @Environment(\.accessibilityReduceMotion) private var reduced
    @State private var spin: SlotSpin?
    @State private var landed = 0
    @State private var controlsVisible = false

    private var busy: Bool { spin != nil && landed < 3 }

    private var status: String {
        if landed == 3 { return "Джекпот! Три банки красной икры" }
        if busy { return "Вращение. Остановилось барабанов: \(landed)" }
        return "Вишня, лимон, морковь"
    }

    var body: some View {
        GeometryReader { geometry in
            let size = geometry.size
            let w = size.width
            let center = CGPoint(x: w / 2, y: size.height * 0.48)
            ZStack {
                Image(uiImage: BundleArt.image("Fridge/focus.jpg"))
                    .resizable()
                    .interpolation(.high)
                    .frame(width: w, height: w * 2.5)
                    .position(center)
                    .accessibilityIdentifier("slotMachine")
                    .accessibilityLabel("Игровой автомат")
                    .accessibilityValue(status)

                TimelineView(.animation(paused: spin == nil || reduced)) { clock in
                    let time = spin?.elapsed(clock.date) ?? 0
                    let motion = reduced ? nil : spin
                    ZStack {
                        SlotFace(spin: motion, time: time, won: landed == 3)
                            .frame(width: w, height: w * 850 / 1200)
                            .position(center)
                        FridgeShade()
                        if motion != nil && time >= SlotSpin.jackpot {
                            Confetti(time: time - SlotSpin.jackpot,
                                     origin: CGPoint(x: w * 530 / 1200, y: center.y + w * 35 / 1200))
                        }
                    }
                }
                .allowsHitTesting(false)
                .accessibilityHidden(true)

                Button(action: pull) {
                    Color.clear.contentShape(Rectangle())
                }
                .frame(width: w * 0.18, height: w * 0.48)
                .position(x: w * 0.89, y: center.y)
                .accessibilityLabel("Рычаг автомата")
                .accessibilityIdentifier("sideLever")
                .disabled(busy)

                Button(action: close) {
                    Image(systemName: "xmark")
                        .font(.system(size: 19, weight: .bold))
                        .foregroundStyle(Fresh.primary)
                        .frame(width: 44, height: 44)
                        .glassEffect(.regular.tint(.black.opacity(0.18)), in: .circle)
                }
                .buttonStyle(.plain)
                .position(x: w - 34, y: max(22, safeArea.top) + 26)
                .opacity(controlsVisible ? 1 : 0)
                .accessibilityLabel("Вернуться в корзину")
                .accessibilityIdentifier("closeFridge")

                Button("Дёрнуть рычаг", action: pull)
                    .buttonStyle(LeverButtonStyle())
                    .disabled(busy)
                    .position(x: w / 2, y: size.height - max(safeArea.bottom + 66, size.height * 0.17))
                    .opacity(controlsVisible ? 1 : 0)
                    .accessibilityIdentifier("pullLever")
            }
            .clipped()
        }
        .onAppear {
            withAnimation(reduced ? nil : .easeOut(duration: 0.15)) { controlsVisible = true }
        }
        .accessibilityAction(.escape, close)
        .sensoryFeedback(.impact(weight: .medium), trigger: spin?.start) { _, new in new != nil }
        .sensoryFeedback(trigger: landed) { _, new in
            if new == 3 { return .success }
            return new > 0 ? .impact(weight: .light) : nil
        }
        .task(id: spin) {
            guard let spin else { return }
            do {
                for (column, stop) in SlotSpin.stops.enumerated() {
                    let delay = spin.reduced ? 0.1 * Double(column + 1) : stop
                    try await Task.sleep(for: .seconds(max(0, delay - spin.elapsed(.now))))
                    try Task.checkCancellation()
                    landed = column + 1
                }
                AccessibilityNotification.Announcement(status).post()
                if !spin.reduced {
                    try await Task.sleep(for: .seconds(2.25))
                }
                if !Task.isCancelled { self.spin = nil }
            } catch { /* Returning to the cart cancels pending stops. */ }
        }
    }

    private func pull() {
        guard !busy else { return }
        spin = SlotSpin(start: .now, replay: landed == 3, reduced: reduced)
        landed = 0
    }
}

private struct LeverButtonStyle: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    @Environment(\.accessibilityReduceMotion) private var reduced

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(Fresh.type(16, weight: 650))
            .foregroundStyle(.black)
            .padding(.horizontal, 24)
            .frame(minWidth: 172, minHeight: 56)
            .background(.white, in: Capsule())
            .contentShape(Capsule())
            .shadow(color: .black.opacity(0.14), radius: 14, y: 6)
            .opacity(enabled ? 1 : 0.68)
            .scaleEffect(configuration.isPressed && !reduced ? 0.94 : 1)
            .animation(.snappy(duration: 0.2), value: configuration.isPressed)
            .animation(.easeOut(duration: 0.16), value: enabled)
    }
}

#Preview("Икорный джекпот") {
    JackpotView(safeArea: .init(top: 62, leading: 0, bottom: 34, trailing: 0), close: {})
        .preferredColorScheme(.dark)
        .ignoresSafeArea()
}
