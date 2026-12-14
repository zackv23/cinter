import Foundation

public enum QueenBeeAPIError: Error, LocalizedError {
    case invalidURL(String)
    case httpError(Int, String)

    public var errorDescription: String? {
        switch self {
        case .invalidURL(let s): return "Invalid Queen Bee server URL: \(s)"
        case .httpError(let code, let body): return "HTTP \(code): \(body)"
        }
    }
}

public actor QueenBeeAPI {
    public var baseURLString: String

    public init(baseURLString: String = "http://127.0.0.1:8100") {
        self.baseURLString = baseURLString.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
    }

    public func setBaseURL(_ raw: String) {
        self.baseURLString = raw.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
    }

    public func endpointURL(_ path: String) throws -> URL {
        let full = "\(baseURLString)\(path.hasPrefix("/") ? path : "/\(path)")"
        guard let url = URL(string: full) else {
            throw QueenBeeAPIError.invalidURL(full)
        }
        return url
    }

    private func decode<T: Decodable>(_ type: T.Type, from request: URLRequest) async throws -> T {
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw QueenBeeAPIError.httpError(0, "Non-HTTP response")
        }
        guard (200..<300).contains(http.statusCode) else {
            let text = String(data: data, encoding: .utf8) ?? ""
            throw QueenBeeAPIError.httpError(http.statusCode, text)
        }
        return try JSONDecoder().decode(T.self, from: data)
    }

    public func fetchPulse() async throws -> QueenPulse {
        let req = URLRequest(url: try endpointURL("/api/queen/pulse"))
        return try await decode(QueenPulse.self, from: req)
    }

    public func fetchBees(search: String = "") async throws -> HiveBeesResponse {
        let q = search.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        let path = q.isEmpty ? "/api/queen/bees?limit=60" : "/api/queen/bees?limit=60&search=\(q)"
        return try await decode(HiveBeesResponse.self, from: URLRequest(url: try endpointURL(path)))
    }

    public func dispatchSwarm(
        prompt: String,
        totalAgents: Int = 60,
        toggles: CinterToggles = CinterToggles()
    ) async throws -> SwarmDispatchResponse {
        struct Payload: Encodable {
            let prompt: String
            let total_agents: Int
            let toggles: CinterToggles
        }
        var req = URLRequest(url: try endpointURL("/api/swarm/dispatch"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONEncoder().encode(Payload(prompt: prompt, total_agents: totalAgents, toggles: toggles))
        return try await decode(SwarmDispatchResponse.self, from: req)
    }

    public func fetchGiantConfigs(search: String = "iPhone 18", engine: String = "all") async throws -> GiantConfigsResponse {
        let q = search.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        let path = "/api/giant/configs?engine=\(engine)&fits_only=1&limit=40&search=\(q)"
        return try await decode(GiantConfigsResponse.self, from: URLRequest(url: try endpointURL(path)))
    }

    public func fetchTuneBundle(configId: String) async throws -> TuneBundle {
        let path = "/api/giant/configs/\(configId)/tune"
        return try await decode(TuneBundle.self, from: URLRequest(url: try endpointURL(path)))
    }
}
