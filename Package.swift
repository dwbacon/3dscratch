// swift-tools-version: 5.9

import PackageDescription

let package = Package(
    name: "ScratchCodex",
    platforms: [
        .macOS(.v13)
    ],
    products: [
        .executable(name: "ScratchCodex", targets: ["ScratchCodex"])
    ],
    targets: [
        .executableTarget(
            name: "ScratchCodex",
            path: "Sources/ScratchCodex"
        )
    ]
)
