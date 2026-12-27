import SwiftUI

struct AddressHeader: View {
    let topInset: CGFloat
    let scrolled: Bool

    var body: some View {
        HStack(spacing: 6) {
            Text("ул. Адмирала Макарова, 43")
                .font(Fresh.type(16, weight: 700))
                .tracking(0.095)
                .lineLimit(1)
                .accessibilityIdentifier("address")
            Glyph(.chevron).icon(8)
                .foregroundStyle(Fresh.secondary)
                .offset(y: 1)
        }
        .offset(x: -2)
        .padding(.horizontal, 24)
        .frame(height: 44)
        .frame(maxWidth: .infinity)
        .frame(height: 111 + topInset, alignment: .bottom)
        .background(alignment: .top) {
            if scrolled {
                LinearGradient(stops: [
                    .init(color: Fresh.panel, location: 0),
                    .init(color: Fresh.panel.opacity(0.98), location: 0.43),
                    .init(color: Fresh.panel.opacity(0.49), location: 0.64),
                    .init(color: Fresh.panel.opacity(0.27), location: 0.81),
                    .init(color: .clear, location: 1)
                ], startPoint: .top, endPoint: .bottom)
                .frame(height: 141 + topInset)
                .allowsHitTesting(false)
            } else {
                Fresh.panel.allowsHitTesting(false)
            }
        }
    }
}

struct BottomBar: View {
    var body: some View {
        HStack(spacing: 0) {
            item("Продукты", icon: .fresh, width: 16, x: 1)
            item("Каталог", icon: .search, width: 18, x: -7)
            item("Уже готово", icon: .fork, width: 16, x: -1)
            item("Корзина", icon: .basket, width: 19.3, x: -1, selected: true)
        }
        .padding(.horizontal, 10)
        .frame(maxWidth: 395)
        .frame(height: 62)
        .glassEffect(.regular.tint(.black.opacity(0.15)), in: .capsule)
        .padding(.horizontal, 20.5)
        .padding(.bottom, 21)
        .frame(maxWidth: .infinity)
        .background {
            ZStack {
                Rectangle().fill(.ultraThinMaterial)
                LinearGradient(stops: [
                    .init(color: .clear, location: 0),
                    .init(color: Fresh.panel.opacity(0.40), location: 0.35),
                    .init(color: Fresh.panel.opacity(0.88), location: 0.75),
                    .init(color: Fresh.panel, location: 1)
                ], startPoint: .top, endPoint: .bottom)
            }
            .mask {
                LinearGradient(colors: [.clear, .black, .black], startPoint: .top, endPoint: .init(x: 0.5, y: 0.37))
            }
            .allowsHitTesting(false)
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }

    private func item(_ title: String, icon: GlyphPath, width: CGFloat,
                      x: CGFloat, selected: Bool = false) -> some View {
        VStack(spacing: 3) {
            Glyph(icon).icon(width)
                .frame(height: 24)
            Text(title)
                .font(Fresh.type(10, weight: selected ? 600 : 500))
                .tracking(0.27)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .frame(height: 13)
        }
        .foregroundStyle(.white)
        .frame(maxWidth: .infinity)
        .frame(height: 54)
        .background {
            if selected {
                Capsule().fill(.black.opacity(0.36))
                    .padding(.horizontal, -6)
            }
        }
        .offset(x: x, y: 0.7)
    }
}
