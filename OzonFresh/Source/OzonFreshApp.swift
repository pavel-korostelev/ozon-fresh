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
    var body: some View {
        GeometryReader { bounds in
            ZStack(alignment: .bottom) {
                Fresh.panel
                CartScreen(topInset: max(0, bounds.safeAreaInsets.top - 62))
                BottomBar()
            }
            .ignoresSafeArea()
        }
        .foregroundStyle(Fresh.primary)
    }
}

#Preview("Корзина") {
    FreshRoot().preferredColorScheme(.dark)
}
