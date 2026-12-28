import SwiftUI

struct CaviarPromoView: View {
    static let duration: TimeInterval = 15 * 60
    private let code = "IKOROCHKA"
    let deadline: Date
    let dismiss: () -> Void

    @State private var copied = false

    var body: some View {
        VStack(spacing: 0) {
            prize
            VStack(spacing: 0) {
                Text("−67%")
                    .font(Fresh.type(72, weight: 850))
                    .tracking(-1.5)
                    .foregroundStyle(LinearGradient(colors: [.white, Fresh.combo],
                                                    startPoint: .top, endPoint: .bottom))
                Text("на красную икру в Ozon Fresh")
                    .font(Fresh.type(18, weight: 600))
                    .multilineTextAlignment(.center)
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("Скидка 67 процентов на красную икру в Ozon Fresh")
            .accessibilityAddTraits(.isHeader)

            TimelineView(.periodic(from: .now, by: 1)) { clock in
                let seconds = max(0, Int(ceil(deadline.timeIntervalSince(clock.date))))
                VStack(spacing: 14) {
                    promoField(expired: seconds == 0)
                    countdown(seconds)
                }
            }
            .padding(.top, 24)
        }
        .foregroundStyle(Fresh.primary)
        .padding(.horizontal, 22)
        .padding(.top, 14)
        .padding(.bottom, 22)
        .frame(maxWidth: 360)
        .background {
            RadialGradient(colors: [Fresh.star.opacity(0.32), .clear],
                           center: UnitPoint(x: 0.5, y: 0.13), startRadius: 0, endRadius: 185)
                .background(Fresh.panel)
        }
        .clipShape(.rect(cornerRadius: 32))
        .overlay(alignment: .topTrailing) {
            Button(action: dismiss) {
                Image(systemName: "xmark")
                    .font(.system(size: 15, weight: .bold))
                    .frame(width: 32, height: 32)
                    .background(.white.opacity(0.12), in: .circle)
                    .frame(width: 44, height: 44)
                    .contentShape(.circle)
            }
            .buttonStyle(.plain)
            .padding(8)
            .accessibilityLabel("Закрыть промокод")
            .accessibilityIdentifier("closePromo")
        }
        .accessibilityAddTraits(.isModal)
    }

    private var prize: some View {
        let bead = Image(uiImage: BundleArt.image("Fridge/roe.png")).resizable()
        let star = Image(systemName: "sparkle").foregroundStyle(Fresh.combo)
        return ZStack {
            Image(uiImage: BundleArt.image("Fridge/caviar.png"))
                .resizable()
                .frame(width: 148, height: 148)
                .rotationEffect(.degrees(-9))
                .shadow(color: .black.opacity(0.38), radius: 10, y: 8)
            bead.frame(width: 38, height: 38).offset(x: -92, y: 21)
            bead.frame(width: 24, height: 24).offset(x: -63, y: -46)
            bead.frame(width: 31, height: 31).offset(x: 84, y: -24)
            star.font(.system(size: 20)).offset(x: -97, y: -21)
            star.font(.system(size: 24)).offset(x: 87, y: 16)
            star.font(.system(size: 11)).offset(x: 68, y: 37)
        }
        .frame(height: 136)
        .accessibilityHidden(true)
    }

    private func promoField(expired: Bool) -> some View {
        Button {
            guard deadline > .now else { return }
            UIPasteboard.general.string = code
            copied = true
        } label: {
            Text(code)
                .font(Fresh.type(24, weight: 750))
                .tracking(1.5)
                .lineLimit(1)
                .minimumScaleFactor(0.75)
                .padding(.horizontal, 48)
                .frame(maxWidth: .infinity, minHeight: 58)
                .overlay(alignment: .trailing) {
                    Image(systemName: copied ? "checkmark" : "doc.on.doc")
                        .font(.system(size: 19, weight: .semibold))
                        .foregroundStyle(copied ? Fresh.aqua : Fresh.primary)
                        .frame(width: 56)
                }
                .background(.white.opacity(0.06), in: .rect(cornerRadius: 16))
                .overlay {
                    RoundedRectangle(cornerRadius: 16)
                        .strokeBorder(.white.opacity(0.35), style: StrokeStyle(lineWidth: 1.5, dash: [5, 4]))
                }
                .contentShape(.rect)
        }
        .buttonStyle(.plain)
        .accessibilityLabel(copied ? "Скопировано" : "Скопировать промокод")
        .accessibilityValue(Text(code).speechSpellsOutCharacters())
        .accessibilityIdentifier("copyPromo")
        .disabled(expired)
        .opacity(expired ? 0.4 : 1)
        .sensoryFeedback(.success, trigger: copied) { _, value in value }
        .task(id: copied) {
            guard copied else { return }
            try? await Task.sleep(for: .seconds(2))
            copied = false
        }
    }

    private func countdown(_ seconds: Int) -> some View {
        HStack(spacing: 6) {
            Image(systemName: "timer")
            if seconds > 0 {
                Text("Действует ещё")
                Text(String(format: "%02d:%02d", seconds / 60, seconds % 60))
                    .font(.system(size: 15, weight: .semibold).monospacedDigit())
                    .foregroundStyle(Fresh.primary)
            } else {
                Text("Срок действия истёк")
            }
        }
        .font(Fresh.type(15, weight: 500))
        .foregroundStyle(Fresh.secondary)
        .accessibilityElement(children: .combine)
        .accessibilityIdentifier("promoTimer")
    }
}

#Preview("Промокод") {
    CaviarPromoView(deadline: .now.addingTimeInterval(CaviarPromoView.duration), dismiss: {})
        .preferredColorScheme(.dark)
}
