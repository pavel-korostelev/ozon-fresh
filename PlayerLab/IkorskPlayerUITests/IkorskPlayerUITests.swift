import XCTest

@MainActor
final class IkorskPlayerUITests: XCTestCase {
    func testPlaybackAndReplay() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launch()

        let phase = app.staticTexts["phase"]
        let pull = app.buttons["pull"]
        let reset = app.buttons["reset"]
        XCTAssertTrue(phase.waitForExistence(timeout: 10))

        for round in 1...2 {
            if round == 2 { reset.tap() }
            XCTAssertTrue(phase.wait(for: \.label, toEqual: "Ожидание", timeout: 5))
            XCTAssertTrue(pull.wait(for: \.isHittable, toEqual: true, timeout: 5))
            XCTAssertTrue(pull.wait(for: \.isEnabled, toEqual: true, timeout: 5))
            if round == 1 {
                pull.tap()
            } else {
                let lever = app.buttons["lever"]
                XCTAssertTrue(lever.wait(for: \.isHittable, toEqual: true, timeout: 3))
                lever.tap()
            }
            XCTAssertTrue(phase.wait(for: \.label, toEqual: "Вращение", timeout: 5))
            XCTAssertFalse(pull.exists)
            XCTAssertFalse(reset.exists)
            XCTAssertTrue(phase.wait(for: \.label, toEqual: "Выигрыш", timeout: 10))
            XCTAssertTrue(reset.wait(for: \.isHittable, toEqual: true, timeout: 8))
            XCTAssertTrue(reset.wait(for: \.isEnabled, toEqual: true, timeout: 5))
        }
    }
}
