#!/usr/bin/env zsh
# Compiles the native SwiftUI Queen Bee iOS app for iPhone 18 Pro Max Simulator,
# installs QueenBee.app, boots the iOS Simulator, and launches it live.
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR="$APP_DIR/build"
APP_BUNDLE="$BUILD_DIR/QueenBee.app"
SIM_UDID="${1:-36E0F844-1492-432E-B254-4E3B563AE7EF}" # iPhone 18 Pro Max (iOS 27.2)

export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
SDK_PATH="$DEVELOPER_DIR/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator.sdk"
SWIFTC="$DEVELOPER_DIR/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"

rm -rf "$APP_BUNDLE"
mkdir -p "$APP_BUNDLE"

echo "1) Compiling native SwiftUI iOS binary (arm64-apple-ios17.0-simulator)..."
"$SWIFTC" \
  -sdk "$SDK_PATH" \
  -target arm64-apple-ios17.0-simulator \
  -parse-as-library \
  -module-name QueenBee \
  -framework SwiftUI \
  -framework Foundation \
  -framework LocalAuthentication \
  -framework UIKit \
  -o "$APP_BUNDLE/QueenBee" \
  "$APP_DIR/Sources/QueenBeeCore/Models.swift" \
  "$APP_DIR/Sources/QueenBeeCore/QueenBeeAPI.swift" \
  "$APP_DIR/Sources/QueenBeeApp/QueenBeeApp.swift" \
  "$APP_DIR/Sources/QueenBeeApp/ContentView.swift"

echo "2) Packaging Info.plist and Cinter WZV AppIcon..."
cp "$APP_DIR/Info.plist" "$APP_BUNDLE/Info.plist"
sips -s format png -z 180 180 /Users/zack/developer/cinter/assets/cinter_logo.jpg --out "$APP_BUNDLE/AppIcon.png" >/dev/null
codesign --force --sign - "$APP_BUNDLE"

echo "3) Booting iPhone 18 Pro Max Simulator ($SIM_UDID)..."
xcrun simctl boot "$SIM_UDID" 2>/dev/null || true
open -a /Applications/Xcode.app/Contents/Developer/Applications/Simulator.app
xcrun simctl bootstatus "$SIM_UDID" -b

echo "4) Installing and launching com.wzv.cinter.queenbee..."
xcrun simctl install "$SIM_UDID" "$APP_BUNDLE"
xcrun simctl launch "$SIM_UDID" com.wzv.cinter.queenbee
echo "DONE! QueenBee.app is running live on iPhone 18 Pro Max Simulator."
