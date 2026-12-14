import Foundation

public struct CinterToggles: Codable, Sendable, Equatable {
    public var tier0_cache: Bool
    public var context_compaction: Bool
    public var tool_dedup: Bool
    public var ecore_cool: Bool

    public init(
        tier0_cache: Bool = true,
        context_compaction: Bool = true,
        tool_dedup: Bool = true,
        ecore_cool: Bool = true
    ) {
        self.tier0_cache = tier0_cache
        self.context_compaction = context_compaction
        self.tool_dedup = tool_dedup
        self.ecore_cool = ecore_cool
    }
}

public struct QueenPulse: Codable, Sendable {
    public let online: Bool
    public let health: String
    public let total_bees: Int
    public let active_bees: Int
    public let teams_count: Int
    public let total_cycles: Int
    public let distinct_pids: Int
    public let freshest_age_s: Double?
    public let wal_kb: Double
    public let log_tail: [String]
}

public struct HiveBee: Codable, Sendable, Identifiable {
    public var id: String { member_id }
    public let member_id: String
    public let team_id: String
    public let venture: String
    public let team_number: Int
    public let category: String
    public let member_role: String
    public let pid: Int
    public let status: String
    public let cycles_completed: Int
    public let last_task_title: String?
    public let last_line: String?
}

public struct HiveBeesResponse: Codable, Sendable {
    public let total: Int
    public let bees: [HiveBee]
}

public struct SwarmTiers: Codable, Sendable {
    public let tier_1: Int
    public let tier_2: Int
    public let tier_3: Int
}

public struct SwarmNode: Codable, Sendable, Identifiable {
    public let id: String
    public let tier: Int
    public let role: String
    public let status: String
    public let cache_hit: Bool?
}

public struct SwarmHierarchy: Codable, Sendable {
    public let tier_1_command: [SwarmNode]
    public let tier_2_leads: [SwarmNode]
    public let tier_3_workers: [SwarmNode]
}

public struct SwarmDispatchResponse: Codable, Sendable {
    public let id: String
    public let total_agents: Int
    public let tiers: SwarmTiers
    public let mode: String
    public let tokens_raw: Int
    public let tokens_effective: Int
    public let tokens_saved_pct: Double
    public let tool_calls_eliminated: Int
    public let tier0_worker_hits: Int
    public let energy_saved_pct: Double
    public let wall_ms: Double
    public let synthesis: String
    public let hierarchy: SwarmHierarchy
}

public struct GiantConfigItem: Codable, Sendable, Identifiable {
    public let id: String
    public let make: String
    public let device_model: String
    public let model_name: String
    public let engine: String
    public let quantization: String
    public let ctx_window: Int
    public let est_tok_per_sec: Double
    public let est_watts: Double
    public let fits_on_device: Bool
}

public struct GiantConfigsResponse: Codable, Sendable {
    public let total_matching: Int
    public let returned: Int
    public let configs: [GiantConfigItem]
}

public struct TuneBundle: Codable, Sendable {
    public let config: GiantConfigItem
    public let ollama_modelfile: String
    public let ollama_command: String
    public let mlx_command: String
    public let json_config: String
}

public struct AuthUser: Codable, Sendable {
    public let id: String
    public let provider: String
    public let email: String
    public let display_name: String
    public let is_pro: Bool
    public let biometric_2fa_enabled: Bool
    public let free_benchmarks_run: Int
}
