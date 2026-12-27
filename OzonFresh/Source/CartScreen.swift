import SwiftUI

struct CartScreen: View {
    let topInset: CGFloat
    @Binding var fridgeOrigin: CGPoint?
    @State private var scrolled = false

    var body: some View {
        ScrollView(.vertical) {
            VStack(spacing: 0) {
                emptyCart
                    .frame(minHeight: 313, alignment: .top)
                    .frame(maxWidth: .infinity)
                    .background(Fresh.panel, in: UnevenRoundedRectangle(
                        bottomLeadingRadius: Fresh.radius, bottomTrailingRadius: Fresh.radius
                    ))
                    .padding(.bottom, 8)

                moodSection
                    .padding(.bottom, 4)
                suggestions
            }
            // Keep the dark separators inside the moving content, including during overscroll.
            .background(Fresh.backdrop, ignoresSafeAreaEdges: [])
        }
        .scrollIndicators(.hidden, axes: .vertical)
        .accessibilityIdentifier("cartScroll")
        .onScrollGeometryChange(for: Bool.self) { geometry in
            geometry.contentOffset.y + geometry.contentInsets.top > 1
        } action: { _, value in
            scrolled = value
        }
        .background(Fresh.panel)
        .scrollEdgeEffectStyle(.soft, for: .top)
        .safeAreaBar(edge: .top, spacing: 0) {
            AddressHeader(topInset: topInset, scrolled: scrolled)
        }
        .coordinateSpace(name: CartSpace.viewport)
    }

    private var emptyCart: some View {
        VStack(spacing: 0) {
            FridgeButton(origin: $fridgeOrigin)
                .padding(.top, 13)
            Text("Здесь пока пусто")
                .font(Fresh.type(24, weight: 700))
                .offset(y: 1)
                .frame(height: 30)
                .padding(.top, 10)
                .accessibilityAddTraits(.isHeader)
                .accessibilityIdentifier("emptyTitle")
            Text("Добавьте товары, чтобы оформить заказ")
                .font(Fresh.type(16))
                .offset(y: 1)
                .foregroundStyle(Fresh.secondary)
                .lineLimit(1)
                .minimumScaleFactor(0.83)
                .padding(.horizontal, 14)
                .frame(height: 22)
                .padding(.top, 6)
            Text("Начать покупки")
                .font(Fresh.type(16, weight: 600))
                .foregroundStyle(.white)
                .frame(width: 156, height: 44)
                .background(Fresh.accent, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                .padding(.vertical, 16)
                .accessibilityHidden(true)
        }
    }

    private var moodSection: some View {
        VStack(spacing: 16) {
            SectionHeading("Для настроения")
            ScrollView(.horizontal) {
                HStack(spacing: 8) {
                    ForEach(Product.mood) { product in
                        VStack(spacing: 6) {
                            ProductTile(product: product, compact: true)
                                .frame(width: 82, height: 82)
                            Text(product.priceText)
                                .font(Fresh.type(16, weight: 700))
                                .frame(height: 20)
                                .offset(y: 0.4)
                        }
                        .frame(width: 82)
                    }
                }
                .padding(.horizontal, 12)
            }
            .accessibilityIdentifier("moodScroll")
            .scrollIndicators(.hidden)
        }
        .padding(.top, 16)
        .padding(.bottom, 8)
        .background(Fresh.panel, in: RoundedRectangle(cornerRadius: Fresh.radius))
    }

    private var suggestions: some View {
        VStack(spacing: 10) {
            SectionHeading("Не забудьте купить")
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8, alignment: .top), count: 2),
                      alignment: .center, spacing: 15) {
                ForEach(Product.suggestions) { product in
                    VStack(alignment: .leading, spacing: 6) {
                        ProductTile(product: product, compact: false)
                        ProductInfo(product: product)
                            .padding(.horizontal, 10)
                    }
                }
            }
            .padding(.horizontal, 4)
        }
        .padding(.top, 16)
        .padding(.bottom, 106)
        .background(Fresh.panel, in: UnevenRoundedRectangle(
            topLeadingRadius: Fresh.radius, topTrailingRadius: Fresh.radius
        ))
    }
}
