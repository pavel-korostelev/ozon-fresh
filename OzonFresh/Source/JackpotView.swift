import SwiftUI

struct JackpotView: View {
    let session: SlotSession
    let active: Bool
    let safeArea: EdgeInsets
    let close: () -> Void

    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.scenePhase) private var scenePhase
    @State private var spin: SlotSpin?
    @State private var landed = 0
    @State private var delivered = false
    @State private var promoDeadline: Date?
    @State private var controlsVisible = false
    @State private var nudge: Date?

    private var canPull: Bool {
        active && spin == nil && promoDeadline == nil && (session.movie?.ready ?? true)
    }

    private var light: SlotLight {
        landed == 3 ? .prize : .idle
    }

    private var status: String {
        if delivered { return "Три банки красной икры. На бутерброде одна икринка" }
        if landed == 3 { return "Три банки красной икры" }
        if spin != nil { return "Вращение. Остановилось барабанов: \(landed)" }
        return "Вишня, лимон, морковь"
    }

    var body: some View {
        GeometryReader { geometry in
            let size = geometry.size
            let w = size.width
            let center = CGPoint(x: w / 2, y: size.height * FridgeShade.focus)
            ZStack {
                Group {
                    if let movie = session.movie {
                        let midY = center.y + w * 45 / 1200
                        StudioSurface(movie: movie)
                            .frame(width: w, height: w * 1710 / 1200)
                            .overlay {
                                FridgeShade()
                                    .frame(height: size.height)
                                    .offset(y: size.height / 2 - midY)
                            }
                            .clipped()
                            // Feather only the outer edges of the video crop into
                            // the full camera plate. The machine stays opaque.
                            .mask(LinearGradient(stops: [
                                .init(color: .clear, location: 0),
                                .init(color: .black, location: 0.02),
                                .init(color: .black, location: 0.97),
                                .init(color: .clear, location: 1)
                            ], startPoint: .top, endPoint: .bottom))
                            .position(x: center.x, y: midY)
                    } else {
                        canvas(size: size, center: center)
                    }
                }
                .accessibilityHidden(true)

                if let promoDeadline {
                    Color.black.opacity(0.58)
                        .ignoresSafeArea()
                        .onTapGesture(perform: dismissPromo)
                        .accessibilityHidden(true)
                    CaviarPromoView(deadline: promoDeadline, dismiss: dismissPromo)
                        .padding(.horizontal, 20)
                        .transition(reduced ? .opacity : .scale(scale: 0.88).combined(with: .opacity))
                    if !reduced {
                        Confetti(start: promoDeadline.addingTimeInterval(-CaviarPromoView.duration))
                            .zIndex(1)
                            .transition(.identity)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                    }
                } else if controlsVisible {
                    // Describe the scene only while its controls are available.
                    Color.clear
                        .allowsHitTesting(false)
                        .accessibilityElement(children: .ignore)
                        .accessibilityAddTraits(.isImage)
                        .accessibilityIdentifier("slotMachine")
                        .accessibilityLabel("Игровой автомат Икорск")
                        .accessibilityValue(status)

                    Button(action: pull) {
                        Color.clear.contentShape(Rectangle())
                    }
                    .frame(width: w * 0.17, height: w * 0.48)
                    .position(x: w * 0.89, y: center.y - w * 0.09)
                    .accessibilityLabel("Рычаг автомата")
                    .accessibilityIdentifier("sideLever")
                    .disabled(!canPull)

                    Button(action: close) {
                        Image(systemName: "xmark")
                            .font(.system(size: 19, weight: .bold))
                            .foregroundStyle(Fresh.primary)
                            .frame(width: 44, height: 44)
                            .glassEffect(.regular.tint(.black.opacity(0.18)), in: .circle)
                    }
                    .buttonStyle(.plain)
                    .position(x: w - 34, y: max(22, safeArea.top) + 26)
                    .accessibilityLabel("Вернуться в корзину")
                    .accessibilityIdentifier("closeFridge")

                    Button("Дёрнуть рычаг", action: pull)
                        .buttonStyle(LeverButtonStyle())
                        .disabled(!canPull)
                        .position(x: w / 2, y: size.height - max(safeArea.bottom + 54, size.height * 0.12))
                        .accessibilityIdentifier("pullLever")
                }
            }
            .clipped()
        }
        .accessibilityAction(.escape, promoDeadline == nil ? close : dismissPromo)
        .onChange(of: active, initial: true) { _, visible in
            guard visible else { return }
            withAnimation(reduced ? nil : .easeOut(duration: 0.15)) { controlsVisible = true }
        }
        .onChange(of: active && scenePhase == .active, initial: true) { _, visible in
            session.movie?.setActive(visible)
        }
        .sensoryFeedback(.impact(weight: .medium), trigger: spin?.start) { _, new in new != nil }
        .sensoryFeedback(trigger: landed) { _, new in
            if new == 3 { return .success }
            return new > 0 ? .impact(weight: .light) : nil
        }
        .sensoryFeedback(.impact(weight: .light, intensity: 0.45), trigger: delivered) { _, new in new && !reduced }
        .task(id: active ? spin : nil) {
            if active, let spin { try? await play(spin) }
        }
        .task(id: active) {
            guard active && !reduced && session.movie == nil else { return }
            do {
                try await Task.sleep(for: .milliseconds(350))
                guard spin == nil else { return }
                nudge = .now
                try await Task.sleep(for: .milliseconds(720))
                nudge = nil
            } catch { /* Closing cancels the invitation. */ }
        }
    }

    private func canvas(size: CGSize, center: CGPoint) -> some View {
        let w = size.width
        return ZStack {
            LightingPass(light: light, cabinet: false, session: session)
                .frame(width: w, height: w * 2.5)
                .position(center)
            TimelineView(.animation(paused: reduced || (spin == nil && nudge == nil))) { clock in
                let motion = reduced ? nil : spin
                let time = motion?.elapsed(clock.date) ?? (delivered ? SlotSpin.finish : 0)
                let kick = motion?.recoil(time) ?? .zero
                ZStack {
                    SlotFace(spin: motion, time: time, light: light, invitation: invitation(at: clock.date),
                             session: session)
                        .frame(width: w, height: w * 0.9)
                        .position(x: center.x + kick.width * w / 1200, y: center.y + kick.height * w / 1200)
                    if let art = session.artwork, delivered || time >= SlotSpin.release {
                        PrizeView(sprite: art.roe, time: delivered ? SlotSpin.finish : time)
                            .frame(width: w, height: w * 2.5)
                            .position(center)
                    }
                    FridgeShade()
                }
            }
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
    }

    private func invitation(at date: Date) -> Double {
        guard let nudge, !reduced else { return 0 }
        let t = min(1, max(0, date.timeIntervalSince(nudge) / 0.72))
        return pow(sin(.pi * t), 2)
    }

    private func play(_ round: SlotSpin) async throws {
        // The warm lighting is only needed when the last drum stops.
        let movie = session.movie
        if movie == nil && session.prize == nil {
            let prepared = await SlotArtwork.preparePrize()
            try Task.checkCancellation()
            session.prize = prepared
        }
        func wait(until time: Double) async throws {
            if let movie { return try await movie.wait(until: time) }
            try await Task.sleep(for: .seconds(max(0, time - round.elapsed(.now))))
            try Task.checkCancellation()
        }
        for (column, stop) in SlotSpin.stops.enumerated() {
            try await wait(until: round.reduced ? 0.1 * Double(column + 1) : stop)
            landed = column + 1
        }
        if !round.reduced { try await wait(until: SlotSpin.delivered) }
        delivered = true
        AccessibilityNotification.Announcement(status).post()
        // Leave the bead visible for the same beat even on the shortened spin.
        if round.reduced {
            try await Task.sleep(for: .seconds(SlotSpin.finish - SlotSpin.delivered))
        } else {
            try await wait(until: SlotSpin.finish)
        }
        spin = nil
        withAnimation(reduced ? nil : .spring(duration: 0.36, bounce: 0.18)) {
            promoDeadline = Date.now.addingTimeInterval(CaviarPromoView.duration)
        }
    }

    private func dismissPromo() {
        withAnimation(reduced ? nil : .easeOut(duration: 0.18)) {
            promoDeadline = nil
        }
    }

    private func pull() {
        guard canPull else { return }
        session.movie?.pull(repeating: delivered)
        let now = Date.now
        let angle = (4 * invitation(at: now)).rounded() * 4
        spin = SlotSpin(start: now, replay: delivered, reduced: reduced, initialLever: angle / 92)
        nudge = nil
        delivered = false
        landed = 0
    }
}

private struct LeverButtonStyle: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    @Environment(\.accessibilityReduceMotion) private var reduced

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(Fresh.type(18, weight: 650))
            .foregroundStyle(.black)
            .padding(.horizontal, 24)
            .frame(minWidth: 212, minHeight: 62)
            .background(.white, in: Capsule())
            .contentShape(Capsule())
            .shadow(color: .black.opacity(0.14), radius: 14, y: 6)
            .opacity(enabled ? 1 : 0.68)
            .scaleEffect(configuration.isPressed && !reduced ? 0.94 : 1)
            // Animate the press only. The video starts on release.
            .animation(configuration.isPressed ? .easeOut(duration: 0.09) : nil,
                       value: configuration.isPressed)
    }
}

#Preview("Икорск") {
    GeometryReader { bounds in
        FridgeGame(origin: CGPoint(x: bounds.size.width / 2, y: 205),
                   safeArea: bounds.safeAreaInsets, dismiss: {})
            .ignoresSafeArea()
    }
    .preferredColorScheme(.dark)
}
