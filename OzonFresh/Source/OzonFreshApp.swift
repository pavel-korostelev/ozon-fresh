import SwiftUI

@main
struct OzonFreshApp: App {
    var body: some Scene {
        WindowGroup {
            FreshRoot()
                .preferredColorScheme(.dark)
        }
    }
}

struct FreshRoot: View {
    @State private var fridgeOrigin: CGPoint?

    var body: some View {
        GeometryReader { bounds in
            ZStack(alignment: .bottom) {
                Fresh.panel
                ZStack(alignment: .bottom) {
                    CartScreen(topInset: max(0, bounds.safeAreaInsets.top - 62), fridgeOrigin: $fridgeOrigin)
                    BottomBar()
                }
                .allowsHitTesting(fridgeOrigin == nil)
                .accessibilityHidden(fridgeOrigin != nil)

                if let fridgeOrigin {
                    FridgeGame(origin: fridgeOrigin, safeArea: bounds.safeAreaInsets) {
                        self.fridgeOrigin = nil
                    }
                    .transition(.identity)
                }
            }
            .coordinateSpace(name: CartSpace.screen)
            .ignoresSafeArea()
        }
        .foregroundStyle(Fresh.primary)
    }
}

#Preview("Корзина") {
    FreshRoot().preferredColorScheme(.dark)
}
