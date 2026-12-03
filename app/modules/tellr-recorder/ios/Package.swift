// swift-tools-version: 5.9
// Test harness for Core/ only (no Expo, no AVAudioSession). Run on macOS: `swift test`.
import PackageDescription

let package = Package(
  name: "RecorderCore",
  platforms: [.macOS(.v13), .iOS("16.4")],
  products: [.library(name: "RecorderCore", targets: ["RecorderCore"])],
  targets: [
    .target(name: "RecorderCore", path: "Core"),
    .testTarget(name: "RecorderCoreTests", dependencies: ["RecorderCore"], path: "Tests/RecorderCoreTests"),
  ]
)
