// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "QueenBeeiOS",
    platforms: [
        .iOS(.v17),
        .macOS(.v14),
    ],
    products: [
        .library(name: "QueenBeeCore", targets: ["QueenBeeCore"]),
    ],
    targets: [
        .target(
            name: "QueenBeeCore",
            path: "Sources/QueenBeeCore"
        ),
        .testTarget(
            name: "QueenBeeCoreTests",
            dependencies: ["QueenBeeCore"],
            path: "Tests/QueenBeeCoreTests"
        ),
    ]
)
