import SwiftUI

struct ProductTile: View {
    let product: Product
    let compact: Bool

    var body: some View {
        Image(uiImage: BundleArt.image("Products/\(product.id).jpg"))
            .resizable()
            .aspectRatio(1, contentMode: .fit)
            .clipShape(.rect(cornerRadius: compact ? 20 : Fresh.radius, style: .continuous))
            .overlay(alignment: .topTrailing) {
                if !compact {
                    Glyph(.heart).icon(18)
                        .foregroundStyle(Fresh.favorite)
                        .background {
                            Glyph(.heart).stroke(Fresh.panel, style: StrokeStyle(lineWidth: 8, lineJoin: .round))
                        }
                        .padding(.top, 1.5)
                        .padding(.trailing, 1.8)
                        .frame(width: 44, height: 44, alignment: .topTrailing)
                        .visualEffect { content, geometry in
                            let y = geometry.frame(in: .named(CartSpace.viewport)).minY
                            return content.blur(radius: max(0, min(2.75, (132 - y) / 16)))
                        }
                }
            }
            .overlay(alignment: .bottomTrailing) {
                Glyph(.basket).icon(compact ? 14.7 : 18)
                    .foregroundStyle(Fresh.backdrop)
                    .frame(width: compact ? 32 : 44, height: compact ? 32 : 44)
                    .background(.white, in: Circle())
                    .shadow(color: .black.opacity(0.05), radius: 10, y: 3)
                    .frame(width: compact ? 40 : 56, height: compact ? 40 : 56)
            }
            .accessibilityLabel(product.name)
            .accessibilityHidden(!compact)
    }
}

struct ProductInfo: View {
    let product: Product

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(alignment: .center, spacing: 5) {
                Text(product.priceText)
                    .font(Fresh.type(20, weight: 700))
                if let oldPrice = product.oldPrice {
                    Glyph(.card).icon(15).foregroundStyle(Fresh.discount)
                    Text("\(oldPrice) ₽")
                        .font(Fresh.type(14, weight: 700))
                        .strikethrough()
                        .foregroundStyle(Fresh.muted)
                        .offset(y: 2)
                }
            }
            .frame(height: 24)
            .offset(y: 0.5)
            .lineLimit(1)

            if !product.tags.isEmpty {
                VStack(alignment: .leading, spacing: 4) {
                    ForEach(product.tags, id: \.self) { tag in
                        ProductTag(tag: tag)
                    }
                }
                .padding(.top, 2)
            }

            let name = product.id == "maretti" ? "Брускетты - ломтики Maretti со вкусом..." : product.name
            let weight = product.weight.map { " " + $0 } ?? ""
            Text("\(Text(name))\(Text(weight).foregroundStyle(Fresh.secondary))")
                .font(Fresh.type(14))
                .lineSpacing(1)
                .offset(y: product.tags.isEmpty ? -1.4 : 1.4)
                .lineLimit(2)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.top, 4)

            if let rating = product.rating, let reviews = product.reviews {
                let high = rating == "4.9"
                HStack(spacing: 5.5) {
                    Glyph(.star).icon(12).foregroundStyle(high ? Fresh.star : Fresh.muted)
                    Text(rating).foregroundStyle(high ? Fresh.primary : Fresh.secondary)
                    Glyph(.message).icon(11).foregroundStyle(Fresh.muted)
                    Text(reviews).foregroundStyle(Fresh.secondary)
                }
                .font(Fresh.type(12, weight: 650))
                .frame(height: 16)
                .padding(.top, 6)
                .offset(y: product.tags.isEmpty ? -1 : 0.8)
                .accessibilityElement(children: .combine)
                .accessibilityLabel("Рейтинг \(rating), отзывов \(reviews)")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

private struct ProductTag: View {
    let tag: Product.Tag

    var body: some View {
        HStack(spacing: 6) {
            switch tag {
            case .combo: Glyph(.fork).icon(10.67).frame(width: 12)
            case .fresh: Glyph(.fresh).icon(10.67).frame(width: 12)
            case .hot: Glyph(.fire).icon(12)
            case .last: EmptyView()
            }
            Text(tag.rawValue)
        }
        .font(Fresh.type(12, weight: 600))
        .foregroundStyle(tag == .combo ? Fresh.combo : (tag == .fresh ? Fresh.aqua : Fresh.hot))
        .frame(height: 16)
    }
}
