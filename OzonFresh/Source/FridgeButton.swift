import SwiftUI

struct FridgeButton: View {
    @Binding var origin: CGPoint?
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.accessibilityDimFlashingLights) private var dimFlashes
    @State private var visible = false

    private var blinking: Bool {
        visible && origin == nil && scenePhase == .active && !reduceMotion && !dimFlashes
    }

    var body: some View {
        GeometryReader { geometry in
            Button {
                let box = geometry.frame(in: .named(CartSpace.screen))
                origin = CGPoint(x: box.midX, y: box.midY + 1.5)
            } label: {
                FridgePose(index: 0, height: 138, picture: BundleArt.image("Fridge/camera00.png"), blinking: blinking)
                    .offset(y: 1.5)
                    .frame(width: 200, height: 156)
                    .contentShape(Rectangle())
            }
            .buttonStyle(FridgeButtonStyle())
            .opacity(origin == nil ? 1 : 0)
            .accessibilityIdentifier("fridge")
            .accessibilityLabel("Холодильник")
            .accessibilityValue("Приоткрыт")
            .accessibilityHint("Открыть дверцу и приблизить игровой автомат")
        }
        .frame(width: 200, height: 156)
        .onScrollVisibilityChange(threshold: 0.1) { visible = $0 }
    }
}

/// Keep the rendered frame at full brightness while the finger is down.
private struct FridgeButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
    }
}

private struct FridgePose: View {
    let index: Int
    let height: CGFloat
    let picture: UIImage
    var blinking = false

    var body: some View {
        let scale = height / 138
        ZStack {
            if index < 15 {
                ZStack {
                    Ellipse()
                        .fill(.black.opacity(0.55))
                        .frame(width: 107, height: 14)
                        .blur(radius: 5)
                        .offset(x: 17, y: 50)
                    Ellipse()
                        .fill(.black.opacity(0.6))
                        .frame(width: 82, height: 7)
                        .blur(radius: 2.2)
                        .offset(x: 2, y: 53)
                }
                .scaleEffect(scale)
                .opacity(1 - Double(index) / 15)
            }
            Image(uiImage: picture)
                .resizable()
                .interpolation(.high)
                .frame(width: height * picture.size.width / picture.size.height, height: height)
                .overlay {
                    if blinking { ThumbnailBulbs(sourceSize: picture.size) }
                }
        }
        .transaction { $0.animation = nil }
    }
}

/// Only this overlay redraws on each step. The tiny bulbs are already bright
/// in camera00, so tint the unlit ones to keep the chase visible at cart size.
private struct ThumbnailBulbs: View {
    let sourceSize: CGSize

    var body: some View {
        let bulbs = SlotProjection.shared.thumbnailBulbs
        TimelineView(.periodic(from: .now, by: SlotLight.step)) { clock in
            let time = clock.date.timeIntervalSinceReferenceDate
            Canvas { context, size in
                context.scaleBy(x: size.width / sourceSize.width, y: size.height / sourceSize.height)
                for (i, point) in bulbs.enumerated() {
                    guard let point else { continue }
                    let lit = SlotLight.isLit(i, at: time)
                    let radius: CGFloat = lit ? 8 : 2.6
                    let colors: [Color] = lit
                        ? [.white, .yellow.opacity(0.9), .orange.opacity(0.48), .clear]
                        : [Color(red: 0.71, green: 0.24, blue: 0.02).opacity(0.76), .clear]
                    let spot = CGRect(x: point.x - radius, y: point.y - radius,
                                      width: 2 * radius, height: 2 * radius)
                    context.fill(Path(ellipseIn: spot), with: .radialGradient(
                        Gradient(colors: colors), center: point, startRadius: 1.6, endRadius: radius))
                }
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}

/// The camera travels from the tapped object, even when the cart is partly scrolled.
/// Its vertical field stays constant across the 45 Blender poses.
private struct FridgeCamera: View, Animatable {
    let origin: CGPoint
    let frames: CameraFrames
    var progress: CGFloat

    nonisolated var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        GeometryReader { proxy in
            let p = max(0, min(1, progress))
            let size = proxy.size
            let height = 138 * pow(size.width * 2.5 / 138, p)
            let index = min(44, Int((p * 45).rounded()))
            ZStack {
                Fresh.panel.opacity(min(1, p * 3.4))
                FridgePose(index: index, height: height, picture: frames.image(index))
                    .position(x: origin.x + (size.width * 0.5 - origin.x) * p,
                              y: origin.y + (size.height * FridgeShade.focus - origin.y) * p)
                    .onChange(of: index) { previous, current in
                        frames.prepare(from: current, step: current > previous ? 1 : -1)
                    }
                FridgeShade().opacity(max(0, (p - 0.5) * 2))
            }
            .clipped()
        }
        .accessibilityHidden(true)
    }
}

struct FridgeShade: View {
    static let focus: CGFloat = 0.448

    var body: some View {
        LinearGradient(stops: [
            .init(color: Fresh.panel, location: 0),
            .init(color: Fresh.panel.opacity(0.82), location: 0.111),
            .init(color: .clear, location: 0.221),
            .init(color: .clear, location: 0.744),
            .init(color: Fresh.panel.opacity(0.19), location: 0.777),
            .init(color: Fresh.panel.opacity(0.89), location: 0.834),
            .init(color: Fresh.panel.opacity(0.99), location: 0.898),
            .init(color: Fresh.panel, location: 1)
        ], startPoint: .top, endPoint: .bottom)
        .allowsHitTesting(false)
    }
}

struct FridgeGame: View {
    let origin: CGPoint
    let safeArea: EdgeInsets
    let dismiss: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var near = false
    @State private var playing = false
    @State private var frames = CameraFrames()
    @State private var session = SlotSession()

    var body: some View {
        ZStack {
            FridgeCamera(origin: origin, frames: frames, progress: near ? 1 : 0)
            if session.artwork != nil {
                JackpotView(session: session, active: playing, safeArea: safeArea, close: close)
                    .transition(.identity)
                    .opacity(playing ? 1 : 0)
                    .allowsHitTesting(playing)
                    .accessibilityHidden(!playing)
            }
        }
        .task {
            let prepared = await SlotArtwork.prepare()
            guard !Task.isCancelled else { return }
            session.artwork = prepared
        }
        .onAppear {
            if !reduceMotion { frames.prepare(from: 0, step: 1) }
            // Spread the 45 poses over the flight instead of racing through the middle.
            let flight = Animation.timingCurve(0.14, 0, 0.86, 1, duration: 0.94)
            withAnimation(reduceMotion ? nil : flight, completionCriteria: .removed) {
                near = true
            } completion: {
                playing = true
            }
        }
        .sensoryFeedback(.impact(weight: .light), trigger: near)
    }

    private func close() {
        // Fade the winning row back into the printed camera plate before moving.
        guard playing else { return }
        withAnimation(reduceMotion ? nil : .easeOut(duration: 0.15), completionCriteria: .removed) {
            playing = false
        } completion: {
            session.clear()
            // The final camera pose is still on screen. Prepare the return
            // frames only after the winning layers have faded away.
            if !reduceMotion { frames.prepare(from: 44, step: -1) }
            let flight = Animation.timingCurve(0.10, 0, 0.90, 1, duration: 0.82)
            withAnimation(reduceMotion ? nil : flight, completionCriteria: .removed) {
                near = false
            } completion: {
                dismiss()
            }
        }
    }
}
