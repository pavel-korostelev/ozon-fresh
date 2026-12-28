import SwiftUI

@main
struct IkorskPlayerApp: App {
    var body: some Scene {
        WindowGroup {
            PlayerScreen().preferredColorScheme(.dark)
        }
    }
}

private struct Movie: UIViewRepresentable {
    let surface: MovieView
    func makeUIView(context: Context) -> MovieView { surface }
    func updateUIView(_ uiView: MovieView, context: Context) {}
}

struct PlayerScreen: View {
    @State private var round = RoundPlayer()
    @State private var details = false
    @Environment(\.scenePhase) private var scene

    private var accent: Color {
        switch round.phase {
        case .win: .yellow
        case .spinning: .cyan
        case .failed: .red
        default: .mint
        }
    }

    var body: some View {
        GeometryReader { geo in
            let size = CGSize(width: geo.size.width,
                              height: geo.size.height + geo.safeAreaInsets.top + geo.safeAreaInsets.bottom)
            let width = min(size.width, (size.height - 160) / 1.425)
            let height = width * 1.425
            let top = max(geo.safeAreaInsets.top + 52,
                          size.height * 0.448 - width * 810 / 1200)
            let bottom = top + height
            ZStack(alignment: .top) {
                Color(red: 0.045, green: 0.064, blue: 0.091)
                Movie(surface: round.surface)
                    .frame(width: width, height: height)
                    .overlay(alignment: .topLeading) {
                        if round.phase == .idle {
                            Button(action: round.pull) {
                                Color.clear.frame(width: width * 0.18, height: height * 0.36)
                                    .contentShape(Rectangle())
                            }
                            .accessibilityLabel("Рычаг")
                            .accessibilityIdentifier("lever")
                            .offset(x: width * 0.80, y: height * 0.225)
                        }
                    }
                    .offset(y: top)
                header
                    .frame(height: top - geo.safeAreaInsets.top)
                    .offset(y: geo.safeAreaInsets.top)
                controls
                    .frame(width: min(size.width - 48, 350),
                           height: max(66, size.height - bottom - geo.safeAreaInsets.bottom))
                    .offset(y: bottom)
            }
            .frame(width: size.width, height: size.height)
            .offset(y: -geo.safeAreaInsets.top)
        }
        .background(Color(red: 0.045, green: 0.064, blue: 0.091).ignoresSafeArea())
        .task { await round.prepare() }
        .onChange(of: scene) { _, value in round.active(value == .active) }
        .sheet(isPresented: $details) {
            Measurements(reports: round.reports)
                .presentationDetents([.medium, .large])
        }
    }

    private var header: some View {
        HStack(spacing: 10) {
            Circle().fill(accent).frame(width: 9, height: 9)
            Text(round.phase.rawValue)
                .font(.system(size: 19, weight: .semibold, design: .rounded))
                .accessibilityIdentifier("phase")
            Spacer()
            Button { details = true } label: {
                Image(systemName: "chart.bar.xaxis")
                    .font(.system(size: 18, weight: .medium))
                    .frame(width: 44, height: 44).background(.white.opacity(0.09), in: Circle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel("Статистика воспроизведения")
            .disabled(round.running || round.phase == .resetting)
        }
        .padding(.leading, 24).padding(.trailing, 18)
    }

    @ViewBuilder private var controls: some View {
        if let message = round.error {
            Text(message).font(.footnote).foregroundStyle(.secondary)
        } else if round.running {
            HStack(spacing: 16) {
                ForEach(0..<3) { index in
                    let landed = index < round.stopped
                    ZStack {
                        Image(systemName: "star").foregroundStyle(.white.opacity(0.4))
                        Image(systemName: "star.fill").foregroundStyle(.yellow)
                            .opacity(landed ? 1 : 0)
                    }
                    .font(.system(size: 26, weight: .semibold))
                }
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("Остановлено барабанов \(round.stopped) из 3")
        } else if round.phase == .loading || round.phase == .resetting {
            ProgressView().tint(.white)
        } else {
            let win = round.phase == .win
            Button {
                if win { round.reset() } else { round.pull() }
            } label: {
                Label(win ? "К началу" : "Дёрнуть рычаг",
                      systemImage: win ? "arrow.counterclockwise" : "arrow.down")
                    .font(.system(size: 18, weight: .semibold))
                    .frame(maxWidth: .infinity).frame(height: 58)
                    .foregroundStyle(.black).background(.white, in: Capsule())
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier(win ? "reset" : "pull")
        }
    }
}

private struct Measurements: View {
    let reports: [RoundReport]
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List {
                LabeledContent("Видео", value: "1200 × 1710 · 60 кадр/с")
                if let result = reports.last {
                    Section {
                        LabeledContent("Частота вызовов", value: String(format: "%.2f Гц", result.hertz))
                        LabeledContent("Интервал p95", value: String(format: "%.2f мс", result.p95))
                        LabeledContent("Интервалы > 25 мс", value: "\(result.longIntervals)")
                        LabeledContent("Ожидание после старта, тиков", value: "\(result.waitPositions.count)")
                        if let ms = result.firstAdvanceMS {
                            LabeledContent("До хода плеера", value: String(format: "%.1f мс", ms))
                        }
                    } header: {
                        Text("Прогон \(reports.count)" + (result.interrupted ? " · прерывался" : ""))
                    } footer: {
                        Text("CADisplayLink измеряет ритм обновления интерфейса. Число показанных видеокадров может отличаться.")
                    }
                } else {
                    Text("После первого вращения здесь появятся замеры.").foregroundStyle(.secondary)
                }
            }
            .navigationTitle("Воспроизведение")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar { Button("Готово") { dismiss() } }
        }
    }
}

#Preview {
    PlayerScreen().preferredColorScheme(.dark)
}
