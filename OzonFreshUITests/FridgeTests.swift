import XCTest

@MainActor
final class FridgeTests: XCTestCase {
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
        // The button enters the accessibility tree before its fade-in finishes.
        XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 6))
        XCTAssertEqual(button.label, "Дёрнуть рычаг")
        XCTAssertFalse(fridge.exists)
        XCTAssertEqual(app.images["slotMachine"].value as? String, "Вишня, лимон, морковь")
    }

    private func waitForJackpot(_ app: XCUIApplication) {
        let result = app.images["slotMachine"]
        let predicate = NSPredicate(format: "value == %@", "Джекпот! Три банки красной икры")
        let state = XCTNSPredicateExpectation(predicate: predicate, object: result)
        XCTAssertEqual(XCTWaiter.wait(for: [state], timeout: 6), .completed)
        XCTAssertTrue(app.buttons["pullLever"].isEnabled)
    }

    private func close(_ app: XCUIApplication) {
        app.buttons["closeFridge"].tap()
        XCTAssertTrue(app.buttons["fridge"].waitForExistence(timeout: 4))
        XCTAssertFalse(app.buttons["pullLever"].exists)
        XCTAssertEqual(app.buttons["fridge"].value as? String, "Приоткрыт")
    }

    func testCaviarJackpot() async throws {
        let app = launch()
        capture("01-Cart")
        open(app)
        capture("02-Open")
        app.buttons["pullLever"].tap()
        XCTAssertFalse(app.buttons["pullLever"].isEnabled)
        XCTAssertFalse(app.buttons["sideLever"].isEnabled)
        try await Task.sleep(for: .milliseconds(410))
        capture("03-Spin")
        waitForJackpot(app)
        capture("04-Jackpot")
        app.buttons["sideLever"].tap()
        XCTAssertFalse(app.buttons["pullLever"].isEnabled)
        waitForJackpot(app)
        capture("05-Replay")
        close(app)
        capture("06-Returned")
    }

    func testJackpotRemainsAfterConfetti() async throws {
        let app = launch()
        open(app)
        try await Task.sleep(for: .milliseconds(920))
        app.buttons["pullLever"].tap()
        // The effect ends after 4.65 seconds. The winning row must still be
        // displayed when the animation clock has stopped.
        try await Task.sleep(for: .seconds(5))
        XCTAssertEqual(app.images["slotMachine"].value as? String, "Джекпот! Три банки красной икры")
        XCTAssertTrue(app.buttons["pullLever"].isEnabled)
        capture("07-Settled")
        close(app)
    }

    func testClosingDuringSpinCancelsTheRound() {
        let app = launch()
        open(app)
        app.buttons["pullLever"].tap()
        close(app)
        open(app)
        XCTAssertTrue(app.buttons["pullLever"].isEnabled)
        XCTAssertEqual(app.images["slotMachine"].value as? String, "Вишня, лимон, морковь")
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
