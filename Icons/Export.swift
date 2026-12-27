import Foundation
import CoreGraphics

// Run from the project root. This utility stays outside the iOS target.
@main
enum Export {
    static func number(_ value: CGFloat) -> String {
        String(format: "%.4f", locale: Locale(identifier: "en_US_POSIX"), Double(value))
            .replacingOccurrences(of: "\\.?0+$", with: "", options: .regularExpression)
    }

    static func svgPath(_ path: CGPath) -> String {
        var commands: [String] = []
        path.applyWithBlock { ptr in
            let element = ptr.pointee
            let (command, count): (String, Int) = switch element.type {
            case .moveToPoint: ("M", 1)
            case .addLineToPoint: ("L", 1)
            case .addQuadCurveToPoint: ("Q", 2)
            case .addCurveToPoint: ("C", 3)
            case .closeSubpath: ("Z", 0)
            @unknown default: fatalError("Unexpected CGPath element")
            }
            let points = (0..<count).map { i in
                let p = element.points[i]
                return number(p.x) + " " + number(p.y)
            }
            commands.append(command + points.joined(separator: " "))
        }
        return commands.joined(separator: " ")
    }

    static func main() throws {
        let entries: [(String, GlyphPath, String, CGFloat)] = [
            ("tab-fresh", .fresh, "FFFFFF", 16), ("tab-search", .search, "FFFFFF", 18),
            ("tab-meals", .fork, "FFFFFF", 16), ("tab-cart", .basket, "FFFFFF", 19.3),
            ("add", .basket, "070707", 18), ("add-compact", .basket, "070707", 14.7),
            ("favorite", .heart, "CCD1D6", 18), ("favorite-active", .heart, "FE5C52", 18),
            ("rating", .star, "FFA800", 12), ("rating-muted", .star, "606265", 12),
            ("reviews", .message, "606265", 11), ("hot", .fire, "FE5C52", 12),
            ("discount-card", .card, "36CD69", 15), ("address", .chevron, "A4A6A7", 8),
            ("combo", .fork, "FFD540", 10.67), ("fresh", .fresh, "00D3D3", 10.67),
            ("ozon", .ozon, "FFFFFF", 72)
        ]

        for (name, shape, color, width) in entries {
            let isLogo = shape == .ozon
            let size = isLogo ? CGSize(width: 216, height: 84) : shape.bounds
            let rect = CGRect(x: (size.width - shape.bounds.width) / 2, y: (size.height - shape.bounds.height) / 2,
                              width: shape.bounds.width, height: shape.bounds.height)
            let path = shape.path(in: rect)
            let box = path.boundingBoxOfPath.union(CGRect(origin: .zero, size: size))
            let viewBox = [box.minX, box.minY, box.width, box.height].map(number).joined(separator: " ")
            let pill = isLogo ? ##"<rect width="216" height="84" rx="42" fill="#005BFF"/>"## : ""
            let svg = """
            <svg xmlns="http://www.w3.org/2000/svg" width="\(number(width))" height="\(number(width * size.height / size.width))" viewBox="\(viewBox)">
              \(pill)<path fill="#\(color)" fill-rule="evenodd" d="\(svgPath(path))"/>
            </svg>

            """
            try svg.write(toFile: "Icons/\(name).svg", atomically: true, encoding: .utf8)
        }
        print("Exported \(entries.count) SVGs")
    }
}
