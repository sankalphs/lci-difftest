import XCTest
@testable import Calc

final class PlantedTests: XCTestCase {
    func testPlanted() { XCTAssertEqual(add(2, 2), 5) }
}
