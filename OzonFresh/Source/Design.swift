import SwiftUI

enum Fresh {
    // Converted from the embedded Display P3 profile to sRGB.
    static let backdrop = Color(rgb: 0x070707)
    static let panel = Color(rgb: 0x1D2024)
    static let primary = Color(rgb: 0xF5F6FA)
    static let secondary = Color(rgb: 0xA4A6A7)
    static let muted = Color(rgb: 0x606265)
    static let favorite = Color(rgb: 0xCCD1D6)
    static let accent = Color(rgb: 0x00C2C2)
    static let aqua = Color(rgb: 0x00D3D3)
    static let combo = Color(rgb: 0xFFD540)
    static let hot = Color(rgb: 0xFE5C52)
    static let star = Color(rgb: 0xFFA800)
    static let discount = Color(rgb: 0x36CD69)
    static let radius: CGFloat = 24

    static func type(_ size: CGFloat, weight: Int = 400) -> Font {
        let base = UIFont(name: "Onest-Regular", size: size) ?? .systemFont(ofSize: size)
        let variation = UIFontDescriptor.AttributeName(rawValue: kCTFontVariationAttribute as String)
        let descriptor = base.fontDescriptor.addingAttributes([variation: [0x77676874: weight]])
        return Font(UIFont(descriptor: descriptor, size: size))
    }
}

private extension Color {
    init(rgb: Int) {
        self.init(.sRGB, red: Double(rgb >> 16) / 255,
                  green: Double(rgb >> 8 & 255) / 255, blue: Double(rgb & 255) / 255)
    }
}

struct Glyph: Shape {
    let symbol: GlyphPath
    init(_ symbol: GlyphPath) { self.symbol = symbol }

    func path(in rect: CGRect) -> Path {
        Path(symbol.path(in: rect))
    }
}

extension Glyph {
    func icon(_ width: CGFloat) -> some View {
        fill(style: FillStyle(eoFill: true))
            .frame(width: width, height: width * symbol.bounds.height / symbol.bounds.width)
            .accessibilityHidden(true)
    }
}

// The safe area bar changes the origin of ScrollView coordinates. Use the
// whole viewport to fade only the elements that actually pass under the address.
enum CartSpace {
    static let viewport = "cartViewport"
    static let screen = "cartScreen"
}

struct SectionHeading: View {
    let title: String
    init(_ title: String) { self.title = title }

    var body: some View {
        Text(title)
            .font(Fresh.type(20, weight: 700))
            .frame(height: 24)
            .offset(y: 0.5)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 16)
            .visualEffect { content, geometry in
                let y = geometry.frame(in: .named(CartSpace.viewport)).midY
                return content.blur(radius: max(0, min(4, (128 - y) / 8)))
            }
            .accessibilityAddTraits(.isHeader)
    }
}

/// Folder resources keep the Blender sequence and the product JPEGs directly replaceable.
@MainActor
enum BundleArt {
    private static let cache: NSCache<NSString, UIImage> = {
        let result = NSCache<NSString, UIImage>()
        result.totalCostLimit = 32 * 1024 * 1024
        return result
    }()

    static func image(_ path: String) -> UIImage {
        if let cached = cache.object(forKey: path as NSString) { return cached }
        let picture = read(path)
        cache.setObject(picture, forKey: path as NSString,
                        cost: Int(picture.size.width * picture.size.height * 4))
        return picture
    }

    nonisolated static func read(_ path: String) -> UIImage {
        guard let url = Bundle.main.resourceURL?.appendingPathComponent(path),
              let picture = UIImage(contentsOfFile: url.path) else {
            assertionFailure("Missing bundle asset: \(path)")
            return UIImage()
        }
        return picture
    }
}
