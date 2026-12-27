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

    private func tap(_ fridge: XCUIElement, expecting value: String) {
        fridge.tap()
        let state = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", value), object: fridge)
        XCTAssertEqual(XCTWaiter.wait(for: [state], timeout: 4), .completed)
    }

    func testDoorCycle() {
        let app = launch()
        let fridge = app.buttons["fridge"]
        XCTAssertEqual(app.buttons.count, 1)
        XCTAssertTrue(fridge.isHittable)
        XCTAssertEqual(fridge.value as? String, "Закрыт")
        capture("01-Cart")
        tap(fridge, expecting: "Приоткрыт")
        capture("02-Ajar")
        tap(fridge, expecting: "Открыт")
        capture("03-Open")
        tap(fridge, expecting: "Закрыт")
        capture("04-Closed")
        tap(fridge, expecting: "Приоткрыт")
    }

    func testScrollingPreservesDoorPosition() {
        let app = launch()
        let fridge = app.buttons["fridge"]
        tap(fridge, expecting: "Приоткрыт")
        let initialY = fridge.frame.minY
        let start = fridge.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        let end = start.withOffset(CGVector(dx: 0, dy: 124))
        start.press(forDuration: 0.1, thenDragTo: end, withVelocity: .default, thenHoldForDuration: 0.75)
        XCTAssertEqual(fridge.frame.minY, initialY, accuracy: 2)
        XCTAssertEqual(fridge.value as? String, "Приоткрыт")

        let scroll = app.scrollViews["cartScroll"]
        scroll.swipeUp()
        XCTAssertFalse(fridge.isHittable)
        capture("05-Scrolled")
        scroll.swipeDown()
        XCTAssertTrue(fridge.isHittable)
        XCTAssertEqual(fridge.value as? String, "Приоткрыт")
        tap(fridge, expecting: "Открыт")
    }
}
