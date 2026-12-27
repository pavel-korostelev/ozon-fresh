import SwiftUI

/// Zero-based renders of Blender keyframes 1, 28 (the reference) and 73.
private enum DoorPosition: Int {
    case closed = 0
    case ajar = 27
    case open = 72

    var status: String {
        switch self {
        case .closed: "Закрыт"
        case .ajar: "Приоткрыт"
        case .open: "Открыт"
        }
    }

    var transition: (target: Self, duration: Double, hint: String) {
        switch self {
        case .closed: (.ajar, 0.47, "Приоткрыть дверцу")
        case .ajar: (.open, 0.61, "Открыть дверцу полностью")
        case .open: (.closed, 0.83, "Закрыть дверцу")
        }
    }
}

/// The angles in Blender are uniformly spaced, so SwiftUI can reverse the hinge
/// from any visible frame, including partway through an opening animation.
private struct DoorFrame: View, Animatable {
    var index: Double
    nonisolated var animatableData: Double {
        get { index }
        set { index = newValue }
    }

    var body: some View {
        let number = max(0, min(DoorPosition.open.rawValue, Int(index.rounded())))
        let name = String(format: "Fridge/door%02d.png", number)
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
            Image(uiImage: BundleArt.image(name))
                .resizable()
                .interpolation(.high)
                .frame(width: 230, height: 156)
                .transaction { $0.animation = nil }
        }
    }
}

/// Keep the rendered frame at full brightness while the finger is down.
private struct FridgeButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
    }
}

struct FridgeButton: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var position = DoorPosition.closed
    @State private var isMoving = false

    private var doorStatus: String {
        guard isMoving else { return position.status }
        return position == .closed ? "Закрывается" : "Открывается"
    }

    var body: some View {
        Button {
            let step = position.transition
            let motion = Animation.timingCurve(0.32, 0, 0.24, 1, duration: step.duration)
            isMoving = !reduceMotion
            withAnimation(reduceMotion ? nil : motion, completionCriteria: .removed) {
                position = step.target
            } completion: {
                if position == step.target { isMoving = false }
            }
        } label: {
            DoorFrame(index: Double(position.rawValue))
                .offset(y: 1.5)
                .frame(width: 200, height: 156)
                .contentShape(Rectangle())
        }
        .buttonStyle(FridgeButtonStyle())
        .accessibilityIdentifier("fridge")
        .accessibilityLabel("Холодильник")
        .accessibilityValue(doorStatus)
        .accessibilityHint(position.transition.hint)
        .sensoryFeedback(.impact(weight: .light), trigger: position)
    }
}
