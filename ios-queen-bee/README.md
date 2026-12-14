# 👑 Queen Bee (Queenie) × Cinter WZV — Native iOS App (SwiftUI)

Native iOS 17+ / iPhone 18 SwiftUI application wrapping **Queen Bee (60 live worker bees across 20 teams)**, **Cinter WZV 60-Agent 3-Tier Swarm**, **20,500 MLX/Ollama Device Configs**, and **Native Face ID / Touch ID (`LocalAuthentication`)**.

## Verify Core Swift Package & Tests
```zsh
cd /Users/zack/developer/cinter/ios-queen-bee
swift test
```

## Open & Run on iPhone Simulator or Physical iPhone
1. Start the Cinter + Queen Bee backend on your Mac:
   ```zsh
   cd /Users/zack/developer/cinter
   .venv/bin/python -m cinter.cli serve --host 0.0.0.0 --port 8100
   ```
2. Generate the Xcode project with `xcodegen generate` (or create an iOS App target in Xcode using `Sources/QueenBeeCore` + `Sources/QueenBeeApp` + `Info.plist`) and press **`Cmd + R`**.
3. On a physical iPhone on the same Wi-Fi, open the **Account** tab and set **Server URL** to `http://<your-mac-lan-ip>:8100`.
4. Instant zero-install option: open `http://<your-mac-lan-ip>:8100/queen` in iPhone Safari → **Share → Add to Home Screen**.
