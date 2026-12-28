import SwiftUI

private func decoded(_ file: String) -> UIImage {
    autoreleasepool {
        let image = BundleArt.read("Fridge/" + file)
        return image.preparingForDisplay() ?? image
    }
}

/// One visit owns the full-resolution passes and atlases, including any replays.
final class SlotArtwork: Sendable {
    struct Plate: Sendable {
        let room: UIImage
        let machine: UIImage

        init(_ light: SlotLight) {
            room = decoded(light.rawValue + ".jpg")
            machine = decoded(light.rawValue + "-machine.png")
        }
    }

    let idle = Plate(.idle)
    let playing = Plate(.playing)
    let symbols = tiles("Reel.png", columns: 1, rows: 8)
    let poses = tiles("lever.png", columns: 5, rows: 5)
    let roe = Image(uiImage: decoded("roe.png"))

    @concurrent static func prepare() async -> SlotArtwork {
        SlotArtwork()
    }

    @concurrent static func preparePrize() async -> Plate {
        Plate(.prize)
    }

    private static func tiles(_ name: String, columns: Int, rows: Int) -> [Image] {
        // Crop a bitmap, not a file-backed subimage. Otherwise the first Canvas
        // draw can decode the entire PNG again on the rendering thread.
        let source = BundleArt.read("Fridge/" + name).cgImage!
        let format = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        let context = CGContext(data: nil, width: source.width, height: source.height,
                                bitsPerComponent: 8, bytesPerRow: 0,
                                space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: format)!
        context.draw(source, in: CGRect(x: 0, y: 0, width: source.width, height: source.height))
        let bitmap = context.makeImage()!
        let w = bitmap.width / columns, h = bitmap.height / rows
        return (0..<(columns * rows)).map { index in
            let box = CGRect(x: index % columns * w, y: index / columns * h, width: w, height: h)
            return Image(decorative: bitmap.cropping(to: box)!, scale: 1)
        }
    }
}

/// A visit uses either the studio players or the accessible Canvas renderer.
/// Release their resources as soon as the game fades out.
@MainActor @Observable
final class SlotSession {
    var movie: StudioMovie?
    var artwork: SlotArtwork?
    var prize: SlotArtwork.Plate?

    init(artwork: SlotArtwork? = nil) {
        self.artwork = artwork
    }

    func clear() {
        movie?.clear()
        movie = nil
        artwork = nil
        prize = nil
    }
}

/// Keep the current pose and two upcoming poses out of the cart's shared cache.
@MainActor
final class CameraFrames {
    private var images: [Int: UIImage] = [:]
    private var pending: Set<Int> = []
    private var window: Set<Int> = []

    private static nonisolated func file(_ index: Int) -> String {
        String(format: "camera%02d", index) + (index < 15 ? ".png" : ".jpg")
    }

    func image(_ index: Int) -> UIImage {
        if index == 0 { return BundleArt.image("Fridge/camera00.png") }
        // A dropped tick can jump outside the window. Always show the exact pose.
        return images[index] ?? BundleArt.read("Fridge/" + Self.file(index))
    }

    func prepare(from index: Int, step: Int) {
        let poses = [index, index + step, index + 2 * step].filter { (1...44).contains($0) }
        window = Set(poses)
        images = images.filter { window.contains($0.key) }
        for pose in poses where images[pose] == nil && pending.insert(pose).inserted {
            Task { [weak self] in
                let picture = await Self.load(pose)
                guard let self else { return }
                pending.remove(pose)
                if window.contains(pose) { images[pose] = picture }
            }
        }
    }

    @concurrent private static func load(_ index: Int) async -> UIImage {
        decoded(file(index))
    }
}
