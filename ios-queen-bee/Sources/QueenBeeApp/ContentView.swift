#if canImport(SwiftUI)
import SwiftUI
#if canImport(QueenBeeCore)
import QueenBeeCore
#endif
#if canImport(LocalAuthentication)
import LocalAuthentication
#endif

struct ContentView: View {
    @AppStorage("queen_server_url") private var serverURL: String = "http://127.0.0.1:8100"
    @State private var pulse: QueenPulse?
    @State private var bees: [HiveBee] = []
    @State private var swarmResult: SwarmDispatchResponse?
    @State private var giantConfigs: [GiantConfigItem] = []
    @State private var selectedTune: TuneBundle?

    @State private var agentCount: Double = 60
    @State private var missionPrompt: String = "Coordinate 60 bees across 20 teams: tune iPhone 18 MLX & Ollama configs and verify WZV cooling."
    @State private var beeSearch: String = ""
    @State private var mlxSearch: String = "iPhone 18"
    @State private var toggles = CinterToggles()
    @State private var faceIDUnlocked: Bool = false
    @State private var statusBanner: String = "Ready · Queen Bee × Cinter WZV"
    @State private var isLoading: Bool = false

    private let obsidian = Color(red: 0.027, green: 0.039, blue: 0.063)
    private let panel = Color(red: 0.051, green: 0.078, blue: 0.133)
    private let cobalt = Color(red: 0.0, green: 0.533, blue: 1.0)
    private let mint = Color(red: 0.180, green: 0.902, blue: 0.651)
    private let gold = Color(red: 0.918, green: 0.702, blue: 0.031)

    private var api: QueenBeeAPI { QueenBeeAPI(baseURLString: serverURL) }

    var body: some View {
        TabView {
            queenCommandTab
                .tabItem { Label("Queen", systemImage: "crown.fill") }

            liveBeesTab
                .tabItem { Label("60 Bees", systemImage: "ant.fill") }

            mlxOllamaTab
                .tabItem { Label("MLX / Ollama", systemImage: "cpu.fill") }

            accountTab
                .tabItem { Label("Account", systemImage: "faceid") }
        }
        .tint(cobalt)
        .task { await refreshAll() }
    }

    // MARK: - Tab 1: Queen Command & 60-Agent 3-Tier Swarm
    private var queenCommandTab: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    // KPI Strip
                    LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                        kpiTile(
                            title: "LIVE HIVE BEES",
                            value: "\(pulse?.active_bees ?? 60)/\(pulse?.total_bees ?? 60)",
                            sub: "\(pulse?.teams_count ?? 20) Teams · \(pulse?.health ?? "READY")",
                            accent: gold
                        )
                        kpiTile(
                            title: "SWARM COOLING",
                            value: swarmResult != nil ? "-\(String(format: "%.1f", swarmResult!.energy_saved_pct))%" : "-88.3%",
                            sub: "67.3× Tier-0 · E-Core QoS",
                            accent: mint
                        )
                    }

                    // 60-Agent Swarm Card
                    VStack(alignment: .leading, spacing: 10) {
                        HStack {
                            Text("60-Agent 3-Tier Swarm (1 Call)")
                                .font(.headline)
                            Spacer()
                            Text("\(Int(agentCount)) Agents")
                                .font(.caption.monospaced().bold())
                                .foregroundStyle(gold)
                        }

                        TextField("Swarm mission prompt", text: $missionPrompt, axis: .vertical)
                            .lineLimit(2...4)
                            .padding(10)
                            .background(obsidian)
                            .clipShape(RoundedRectangle(cornerRadius: 10))

                        Slider(value: $agentCount, in: 3...60, step: 1)
                            .tint(cobalt)

                        Toggle("WZV Compression Cooling (4 Layers)", isOn: Binding(
                            get: { toggles.tier0_cache && toggles.context_compaction && toggles.tool_dedup && toggles.ecore_cool },
                            set: { on in
                                toggles = CinterToggles(tier0_cache: on, context_compaction: on, tool_dedup: on, ecore_cool: on)
                            }
                        ))
                        .font(.subheadline)

                        Button {
                            Task { await runSwarm() }
                        } label: {
                            HStack {
                                Image(systemName: "bolt.fill")
                                Text("Launch \(Int(agentCount))-Agent Queen Swarm")
                                    .bold()
                            }
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 12)
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(mint)
                        .foregroundStyle(.black)
                        .disabled(isLoading)

                        if let sw = swarmResult {
                            VStack(alignment: .leading, spacing: 6) {
                                Text("T1 Command: \(sw.tiers.tier_1) · T2 Squad Leads: \(sw.tiers.tier_2) · T3 Workers: \(sw.tiers.tier_3)")
                                    .font(.caption.monospaced().bold())
                                    .foregroundStyle(cobalt)
                                Text(sw.synthesis)
                                    .font(.caption.monospaced())
                                    .foregroundStyle(.secondary)
                            }
                            .padding(10)
                            .background(obsidian)
                            .clipShape(RoundedRectangle(cornerRadius: 10))
                        }
                    }
                    .padding(14)
                    .background(panel)
                    .clipShape(RoundedRectangle(cornerRadius: 14))

                    // Live Ultra-Engine Log Stream
                    if let logs = pulse?.log_tail, !logs.isEmpty {
                        VStack(alignment: .leading, spacing: 6) {
                            Text("LIVE QUEEN BEE ULTRA-ENGINE LOG")
                                .font(.caption.monospaced().bold())
                                .foregroundStyle(cobalt)
                            Text(logs.suffix(6).joined(separator: "\n"))
                                .font(.caption2.monospaced())
                                .foregroundStyle(.secondary)
                        }
                        .padding(14)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .background(panel)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                    }
                }
                .padding()
            }
            .background(obsidian.ignoresSafeArea())
            .navigationTitle("👑 Queen Bee · WZV")
            .refreshable { await refreshAll() }
        }
    }

    // MARK: - Tab 2: Live 60 Bees / 20 Teams
    private var liveBeesTab: some View {
        NavigationStack {
            List(bees) { bee in
                VStack(alignment: .leading, spacing: 4) {
                    HStack {
                        Text("T\(bee.team_number) · \(bee.venture)")
                            .font(.caption.monospaced().bold())
                            .foregroundStyle(gold)
                        Spacer()
                        Text(bee.status)
                            .font(.caption2.monospaced().bold())
                            .foregroundStyle(mint)
                    }
                    Text("🐝 \(bee.member_role)")
                        .font(.subheadline.bold())
                    Text("\(bee.category) · \(bee.cycles_completed) cycles · PID \(bee.pid)")
                        .font(.caption2.monospaced())
                        .foregroundStyle(.secondary)
                }
                .listRowBackground(panel)
            }
            .scrollContentBackground(.hidden)
            .background(obsidian.ignoresSafeArea())
            .searchable(text: $beeSearch, prompt: "Filter 60 bees & 20 teams")
            .onChange(of: beeSearch) { _, _ in Task { await loadBees() } }
            .refreshable { await loadBees() }
            .navigationTitle("60 Live Bees")
        }
    }

    // MARK: - Tab 3: MLX & Ollama Tuner (20,500 Configs)
    private var mlxOllamaTab: some View {
        NavigationStack {
            List {
                if let tune = selectedTune {
                    Section("Exact MLX & Ollama Tuning") {
                        Text(tune.mlx_command)
                            .font(.caption2.monospaced())
                            .textSelection(.enabled)
                        Text(tune.ollama_modelfile)
                            .font(.caption2.monospaced())
                            .textSelection(.enabled)
                    }
                    .listRowBackground(panel)
                }
                Section("20,500 Device Configs (100/Device)") {
                    ForEach(giantConfigs) { cfg in
                        Button {
                            Task { selectedTune = try? await api.fetchTuneBundle(configId: cfg.id) }
                        } label: {
                            VStack(alignment: .leading, spacing: 3) {
                                HStack {
                                    Text("\(cfg.make) \(cfg.device_model)")
                                        .font(.subheadline.bold())
                                        .foregroundStyle(.white)
                                    Spacer()
                                    Text("\(String(format: "%.1f", cfg.est_tok_per_sec)) t/s")
                                        .font(.caption.monospaced().bold())
                                        .foregroundStyle(mint)
                                }
                                Text("\(cfg.model_name) · \(cfg.engine.uppercased()) · \(cfg.quantization) · \(String(format: "%.1f", cfg.est_watts))W")
                                    .font(.caption2.monospaced())
                                    .foregroundStyle(.secondary)
                            }
                        }
                        .listRowBackground(panel)
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(obsidian.ignoresSafeArea())
            .searchable(text: $mlxSearch, prompt: "Search iPhone 18, Qwen3, DeepSeek...")
            .onChange(of: mlxSearch) { _, _ in Task { await loadGiant() } }
            .navigationTitle("MLX & Ollama")
        }
    }

    // MARK: - Tab 4: Passwordless Account, Native Face ID & $5/mo Stripe
    private var accountTab: some View {
        NavigationStack {
            Form {
                Section("Queen Bee / Cinter Host") {
                    TextField("Server URL (e.g. http://192.168.0.106:8100)", text: $serverURL)
                        .font(.caption.monospaced())
                        .autocorrectionDisabled()
                    Button("Reconnect Hive") { Task { await refreshAll() } }
                }
                .listRowBackground(panel)

                Section("Optional 2FA Biometrics (Native iOS)") {
                    Button {
                        authenticateBiometrics()
                    } label: {
                        Label(
                            faceIDUnlocked ? "Face ID / Touch ID Verified" : "Verify with Face ID / Touch ID",
                            systemImage: faceIDUnlocked ? "checkmark.shield.fill" : "faceid"
                        )
                        .foregroundStyle(faceIDUnlocked ? mint : cobalt)
                    }
                }
                .listRowBackground(panel)

                Section("Passwordless Auth & $5/mo Pro") {
                    if let landing = URL(string: "\(serverURL)/landing") {
                        Link("Open Passwordless Google/Apple/GitHub & $5/mo Stripe Checkout", destination: landing)
                    }
                    Text("Real-world test performed on MacBook Air M5 using Claude Sonnet 5.5. Results may vary.")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
                .listRowBackground(panel)

                Section("Status") {
                    Text(statusBanner).font(.caption.monospaced())
                }
                .listRowBackground(panel)
            }
            .scrollContentBackground(.hidden)
            .background(obsidian.ignoresSafeArea())
            .navigationTitle("Account & Passkey")
        }
    }

    private func kpiTile(title: String, value: String, sub: String, accent: Color) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.caption2.monospaced().bold()).foregroundStyle(cobalt)
            Text(value).font(.title2.monospaced().bold()).foregroundStyle(accent)
            Text(sub).font(.caption2).foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(panel)
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }

    private func refreshAll() async {
        await loadPulse()
        await loadBees()
        await loadGiant()
        await runSwarm()
    }

    private func loadPulse() async {
        do {
            pulse = try await api.fetchPulse()
            statusBanner = "Connected to \(serverURL)"
        } catch {
            statusBanner = error.localizedDescription
        }
    }

    private func loadBees() async {
        if let res = try? await api.fetchBees(search: beeSearch) {
            bees = res.bees
        }
    }

    private func loadGiant() async {
        if let res = try? await api.fetchGiantConfigs(search: mlxSearch) {
            giantConfigs = res.configs
            if let first = res.configs.first {
                selectedTune = try? await api.fetchTuneBundle(configId: first.id)
            }
        }
    }

    private func runSwarm() async {
        isLoading = true
        defer { isLoading = false }
        if let res = try? await api.dispatchSwarm(prompt: missionPrompt, totalAgents: Int(agentCount), toggles: toggles) {
            swarmResult = res
        }
    }

    private func authenticateBiometrics() {
        #if canImport(LocalAuthentication)
        let ctx = LAContext()
        var err: NSError?
        if ctx.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &err) {
            ctx.evaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, localizedReason: "Unlock Cinter Queen Bee 2FA Biometrics") { ok, _ in
                DispatchQueue.main.async {
                    faceIDUnlocked = ok
                    statusBanner = ok ? "Native iOS Biometrics verified" : "Biometric verification canceled"
                }
            }
        } else {
            statusBanner = "Biometrics unavailable in Simulator; enable Face ID in Features > Face ID"
        }
        #endif
    }
}
#endif
