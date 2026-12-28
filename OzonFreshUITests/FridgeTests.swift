import XCTest

@MainActor
final class FridgeTests: XCTestCase {
    private let winningRow = "Три банки красной икры"
    private let delivered = "Три банки красной икры. На бутерброде одна икринка"

    private func launch() -> XCUIApplication {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.buttons["fridge"].waitForExistence(timeout: 8))
        return app
    }

    private func capture(_ name: String) {
        let file = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        file.name = name
        file.lifetime = .keepAlways
        add(file)
    }

    private func open(_ app: XCUIApplication) {
        let fridge = app.buttons["fridge"]
        XCTAssertEqual(fridge.value as? String, "Приоткрыт")
        fridge.tap()
        let button = app.buttons["pullLever"]
        XCTAssertTrue(button.waitForExistence(timeout: 6))
        // The button enters the accessibility tree before its fade-in finishes.
        XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 3))
        XCTAssertEqual(button.label, "Дёрнуть рычаг")
        XCTAssertFalse(fridge.exists)
        XCTAssertEqual(app.images["slotMachine"].label, "Игровой автомат Икорск")
        XCTAssertEqual(app.images["slotMachine"].value as? String, "Вишня, лимон, морковь")
    }

    private func assertControls(_ app: XCUIApplication, enabled: Bool) {
        XCTAssertEqual(app.buttons["pullLever"].isEnabled, enabled)
        XCTAssertEqual(app.buttons["sideLever"].isEnabled, enabled)
    }

    private func waitForState(_ expected: String, in app: XCUIApplication) async throws {
        // The row wins before the bead arrives. Observe the actual transition
        // rather than timing a screenshot from the start of the button tap.
        let machine = app.images["slotMachine"]
        let clock = ContinuousClock()
        let deadline = clock.now + .seconds(6)
        while clock.now < deadline {
            if machine.value as? String == expected { return }
            try await Task.sleep(for: .milliseconds(100))
        }
        XCTAssertEqual(machine.value as? String, expected)
    }

    private func close(_ app: XCUIApplication) {
        app.buttons["closeFridge"].tap()
        XCTAssertTrue(app.buttons["fridge"].waitForExistence(timeout: 4))
        XCTAssertFalse(app.buttons["pullLever"].exists)
        XCTAssertEqual(app.buttons["fridge"].value as? String, "Приоткрыт")
    }

    private func waitForPromo(_ app: XCUIApplication) {
        let dismiss = app.buttons["closePromo"]
        XCTAssertTrue(dismiss.waitForExistence(timeout: 7))
        XCTAssertTrue(dismiss.wait(for: \.isHittable, toEqual: true, timeout: 2))
        XCTAssertEqual(app.buttons["copyPromo"].value as? String, "IKOROCHKA")
        XCTAssertFalse(app.images["slotMachine"].exists)
        XCTAssertFalse(app.buttons["sideLever"].exists)
        XCTAssertFalse(app.buttons["closeFridge"].exists)
    }

    private func dismissPromo(_ app: XCUIApplication) {
        app.buttons["closePromo"].tap()
        XCTAssertTrue(app.buttons["closePromo"].waitForNonExistence(timeout: 2))
        XCTAssertEqual(app.images["slotMachine"].value as? String, delivered)
        assertControls(app, enabled: true)
    }

    func testCaviarJackpot() async throws {
        let app = launch()
        capture("01-Cart")
        open(app)
        capture("02-Open")
        app.buttons["pullLever"].tap()
        capture("03-Pull")
        assertControls(app, enabled: false)
        try await Task.sleep(for: .milliseconds(410))
        capture("03-Spin")
        try await waitForState(winningRow, in: app)
        assertControls(app, enabled: false)
        try await Task.sleep(for: .milliseconds(360))
        capture("04-Jackpot")
        try await waitForState(delivered, in: app)
        capture("04-OneBead")
        waitForPromo(app)
        capture("04-Promo")
        let timer = app.descendants(matching: .any)["promoTimer"]
        let initialTime = timer.label
        let copy = app.buttons["copyPromo"]
        copy.tap()
        XCTAssertEqual(copy.label, "Скопировано")
        capture("04-Copied")
        try await Task.sleep(for: .seconds(1.1))
        XCTAssertNotEqual(timer.label, initialTime)
        dismissPromo(app)
        app.buttons["sideLever"].tap()
        assertControls(app, enabled: false)
        try await waitForState(winningRow, in: app)
        assertControls(app, enabled: false)
        try await waitForState(delivered, in: app)
        capture("05-Replay")
        waitForPromo(app)
        dismissPromo(app)
        close(app)
        capture("06-Returned")
    }

    func testJackpotRemainsAfterConfetti() async throws {
        let app = launch()
        open(app)
        try await Task.sleep(for: .milliseconds(920))
        app.buttons["pullLever"].tap()
        waitForPromo(app)
        // Let the burst finish before dismissing the promo and checking the prize.
        try await Task.sleep(for: .seconds(2.3))
        capture("07-PromoField")
        let field = app.buttons["copyPromo"]
        field.coordinate(withNormalizedOffset: CGVector(dx: 0.91, dy: 0.5)).tap()
        XCTAssertEqual(field.label, "Скопировано")
        XCTAssertTrue(field.wait(for: \.label, toEqual: "Скопировать промокод", timeout: 3))
        dismissPromo(app)
        capture("07-Settled")
        close(app)
    }

    func testClosingDuringSpinCancelsTheRound() {
        let app = launch()
        open(app)
        app.buttons["pullLever"].tap()
        close(app)
        open(app)
        assertControls(app, enabled: true)
        close(app)
    }

    func testReplayFromSettledWin() async throws {
        let app = launch()
        open(app)
        // Let the hint and both clips reach their actual end before replaying.
        try await Task.sleep(for: .seconds(1.3))
        for control in ["pullLever", "sideLever"] {
            app.buttons[control].tap()
            assertControls(app, enabled: false)
            try await Task.sleep(for: .seconds(5.55))
            waitForPromo(app)
            dismissPromo(app)
        }
        close(app)
    }

    func testResumeDuringSpin() async throws {
        let app = launch()
        open(app)
        app.buttons["pullLever"].tap()
        XCUIDevice.shared.press(.home)
        try await Task.sleep(for: .seconds(2))
        app.activate()
        try await waitForState(delivered, in: app)
        waitForPromo(app)
        dismissPromo(app)
        close(app)
    }

    func testReopeningAfterImmediateExitAndAfterPayout() async throws {
        let app = launch()
        // On the first visit, leave as soon as the close button responds,
        // without waiting for the lever or starting a round.
        app.buttons["fridge"].tap()
        let exit = app.buttons["closeFridge"]
        XCTAssertTrue(exit.waitForExistence(timeout: 6))
        XCTAssertTrue(exit.wait(for: \.isHittable, toEqual: true, timeout: 3))
        close(app)

        open(app)
        assertControls(app, enabled: true)
        app.buttons["pullLever"].tap()
        try await waitForState(delivered, in: app)
        waitForPromo(app)
        dismissPromo(app)
        close(app)

        open(app)
        assertControls(app, enabled: true)
        close(app)
    }

    func testScrollingPreservesDoorPosition() {
        let app = launch()
        let fridge = app.buttons["fridge"]
        let initialY = fridge.frame.minY
        let start = fridge.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        let end = start.withOffset(CGVector(dx: 0, dy: 124))
        start.press(forDuration: 0.1, thenDragTo: end, withVelocity: .default, thenHoldForDuration: 0.75)
        XCTAssertEqual(fridge.frame.minY, initialY, accuracy: 2)
        XCTAssertEqual(fridge.value as? String, "Приоткрыт")

        let scroll = app.scrollViews["cartScroll"]
        scroll.swipeUp()
        XCTAssertFalse(fridge.isHittable)
        capture("08-Scrolled")
        scroll.swipeDown()
        XCTAssertTrue(fridge.isHittable)
        XCTAssertEqual(fridge.value as? String, "Приоткрыт")
        let finish = start.withOffset(CGVector(dx: 0, dy: -48))
        start.press(forDuration: 0.1, thenDragTo: finish, withVelocity: .slow, thenHoldForDuration: 0.35)
        let partialY = fridge.frame.minY
        XCTAssertLessThan(partialY, initialY - 10)
        open(app)
        close(app)
        XCTAssertEqual(fridge.frame.minY, partialY, accuracy: 2)
    }
}
