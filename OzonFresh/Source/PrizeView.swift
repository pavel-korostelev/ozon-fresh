import SwiftUI

/// Camera-space positions from the Blender scene, sampled once at export.
struct SlotProjection: Decodable {
    let bulbs: [CGPoint]
    let thumbnailBulbs: [CGPoint?] // Same indices, nil behind the door.
    let flight: [Pose]

    struct Pose: Decodable {
        let x, y, width, height: Double
    }

    static let shared: Self = {
        guard let url = Bundle.main.url(forResource: "motion", withExtension: "json", subdirectory: "Fridge"),
              let data = try? Data(contentsOf: url),
              let rig = try? JSONDecoder().decode(Self.self, from: data),
              rig.flight.count == 59 else {
            preconditionFailure("Missing or incomplete Fridge/motion.json. Run Model/render_frames.py.")
        }
        return rig
    }()

    func at(_ frame: Double) -> Pose {
        let i = min(Int(frame), flight.count - 1)
        let a = flight[i]
        guard i + 1 < flight.count else { return a }
        let b = flight[i + 1]
        let t = frame - Double(i)
        func mix(_ x: Double, _ y: Double) -> Double { x + (y - x) * t }
        return Pose(x: mix(a.x,b.x), y: mix(a.y,b.y), width: mix(a.width,b.width), height: mix(a.height,b.height))
    }
}

/// One pearl, drawn in front of the chute and then *behind* the front rail.
struct PrizeView: View {
    let time: Double

    var body: some View {
        let frame = max(0, (time - SlotSpin.release) * 60)
        let rig = SlotProjection.shared
        let bead = rig.at(frame)
        let final = rig.flight[rig.flight.count - 1]
        let sprite = Image(uiImage: BundleArt.image("Fridge/roe.png"))
        Canvas { context, size in
            context.scaleBy(x: size.width / 1200, y: size.width / 1200)
            let proximity = max(0, min(1, 1 - (final.y - bead.y) / 126))
            if proximity > 0 {
                let spot = CGPoint(x: bead.x + 2, y: final.y + 21)
                let glow = Path(ellipseIn: CGRect(x: spot.x - 56, y: spot.y - 56, width: 112, height: 112))
                let gradient = Gradient(colors: [
                    Color(red: 0.79, green: 0.21, blue: 0).opacity(0.7 * proximity),
                    .orange.opacity(0.4 * proximity), .clear
                ])
                var shadow = context
                shadow.translateBy(x: spot.x, y: spot.y)
                shadow.scaleBy(x: 1, y: 0.37)
                shadow.translateBy(x: -spot.x, y: -spot.y)
                shadow.fill(glow,
                            with: .radialGradient(gradient, center: spot, startRadius: 2, endRadius: 56))
            }
            // The camera is fixed at the payline. Leave the horizontal rail
            // untouched for the few frames the sphere passes behind it.
            var mask = Path(CGRect(x: 0, y: 0, width: 1200, height: 3000))
            mask.addRect(CGRect(x: 0, y: 1985, width: 1200, height: 35))
            context.clip(to: mask, style: FillStyle(eoFill: true))
            let width = bead.width * 96 / final.width
            let height = bead.height * 96 / final.height
            context.draw(sprite, in: CGRect(x: bead.x - width/2, y: bead.y - height/2, width: width, height: height))
        }
    }
}
