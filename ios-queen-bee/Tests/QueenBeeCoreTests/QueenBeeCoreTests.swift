import Foundation
import Testing
@testable import QueenBeeCore

@Test func endpointURLBuilding() async throws {
    let api = QueenBeeAPI(baseURLString: "http://192.168.0.106:8100/")
    let url = try await api.endpointURL("/api/queen/pulse")
    #expect(url.absoluteString == "http://192.168.0.106:8100/api/queen/pulse")
}

@Test func decodeSwarmAndPulseJSON() throws {
    let pulseJSON = """
    {
      "online": true,
      "health": "HEALTHY",
      "total_bees": 60,
      "active_bees": 60,
      "teams_count": 20,
      "total_cycles": 4200,
      "distinct_pids": 1,
      "freshest_age_s": 4.2,
      "wal_kb": 128.5,
      "log_tail": ["[ULTRA-HIVE] wave complete in 11ms"]
    }
    """.data(using: .utf8)!
    let pulse = try JSONDecoder().decode(QueenPulse.self, from: pulseJSON)
    #expect(pulse.total_bees == 60)
    #expect(pulse.teams_count == 20)
    #expect(pulse.online == true)

    let swarmJSON = """
    {
      "id": "swarm_ios18",
      "total_agents": 60,
      "tiers": {"tier_1": 3, "tier_2": 12, "tier_3": 45},
      "mode": "CINTER_FULL",
      "tokens_raw": 18215,
      "tokens_effective": 2952,
      "tokens_saved_pct": 83.79,
      "tool_calls_eliminated": 70,
      "tier0_worker_hits": 35,
      "energy_saved_pct": 88.33,
      "wall_ms": 0.18,
      "synthesis": "Swarm executed 60 agents in 1 call",
      "hierarchy": {
        "tier_1_command": [{"id": "T1-1", "tier": 1, "role": "Queen-Orchestrator", "status": "SYNTHESIZED", "cache_hit": null}],
        "tier_2_leads": [{"id": "T2-1", "tier": 2, "role": "Silicon-Lead", "status": "COALESCED", "cache_hit": null}],
        "tier_3_workers": [{"id": "T3-1", "tier": 3, "role": "Context-Pruner-01", "status": "TIER0_HIT", "cache_hit": true}]
      }
    }
    """.data(using: .utf8)!
    let sw = try JSONDecoder().decode(SwarmDispatchResponse.self, from: swarmJSON)
    #expect(sw.total_agents == 60)
    #expect(sw.tiers.tier_3 == 45)
    #expect(sw.energy_saved_pct > 80.0)
}
