// CodeTrials Production Pilot Runtime SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/pilot/v1/*` API and includes small
// source-free generation helpers for deployment bundles and GitHub App
// manifests. Payloads must contain categories, labels, hashes, decisions, and
// aggregate state only; raw prompts/logs/diffs/source/secrets are rejected by
// the API before persistence.

export type PilotDeployTarget = "docker-compose" | "helm";
export type PilotGitHubProfile =
  | "observe-only"
  | "pr-protection"
  | "adr-monitoring"
  | "trust-evidence";

export interface PilotOptions {
  baseUrl: string;
  token?: string;
}

export interface PilotDeployBundle {
  target: PilotDeployTarget;
  files: Record<string, string>;
}

const observeOnlyPermissions: Record<string, string> = {
  metadata: "read",
  pull_requests: "read",
  issues: "read",
  checks: "read",
  actions: "read",
  statuses: "read",
};

const profilePermissions: Record<PilotGitHubProfile, Record<string, string>> = {
  "observe-only": observeOnlyPermissions,
  "pr-protection": {
    ...observeOnlyPermissions,
    contents: "read",
    pull_requests: "write",
    checks: "write",
  },
  "adr-monitoring": observeOnlyPermissions,
  "trust-evidence": {
    metadata: "read",
    contents: "read",
    checks: "read",
    actions: "read",
    statuses: "read",
  },
};

const profileEvents: Record<PilotGitHubProfile, string[]> = {
  "observe-only": ["pull_request", "check_run", "workflow_run"],
  "pr-protection": ["pull_request", "pull_request_review", "check_run", "check_suite"],
  "adr-monitoring": ["pull_request", "issue_comment", "check_run", "workflow_run"],
  "trust-evidence": ["check_run", "check_suite", "workflow_run"],
};

export class PilotClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: PilotOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.token = options.token;
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    return headers;
  }

  private async get(path: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  private async post(
    path: string,
    payload?: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  initPilot(): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/init");
  }

  getPilotStatus(): Promise<Record<string, unknown>> {
    return this.get("/api/pilot/v1/status");
  }

  generatePilotDeployBundle(target: PilotDeployTarget = "docker-compose"): PilotDeployBundle {
    if (target === "helm") {
      return {
        target,
        files: {
          "Chart.yaml": "apiVersion: v2\nname: codetrials-pilot-runtime\nversion: 0.1.0\n",
          "values.yaml": "mode: observe_only\nprivacyProfile: source-free\n",
          "templates/deployment.yaml": "apiVersion: apps/v1\nkind: Deployment\n",
        },
      };
    }
    return {
      target,
      files: {
        "compose.yaml": [
          "services:",
          "  codetrials-pilot:",
          "    image: codetrials/pilot-runtime:local",
          '    command: ["codetrials", "pilot", "doctor"]',
          '    env_file: [".env.example"]',
        ].join("\n"),
        ".env.example": [
          "CODETRIALS_PILOT_MODE=observe_only",
          "CODETRIALS_PRIVACY_PROFILE=source-free",
        ].join("\n"),
        "README.md": "Source-free CodeTrials Production Pilot Runtime bundle.\n",
      },
    };
  }

  generatePilotGithubManifest(
    profile: PilotGitHubProfile = "observe-only",
    options: {
      name?: string;
      url?: string;
      webhookUrl?: string;
    } = {},
  ): Record<string, unknown> {
    return {
      name: options.name ?? "CodeTrials Pilot Runtime",
      url: options.url ?? "https://github.com/AryanSaini26/CodeTrials",
      hook_attributes: {
        url: options.webhookUrl ?? "https://example.invalid/codetrials/pilot/webhook",
        active: true,
      },
      redirect_url: options.webhookUrl ?? "https://example.invalid/codetrials/pilot/webhook",
      public: false,
      profile,
      source_free: true,
      least_privilege: true,
      private_key_present: false,
      default_permissions: profilePermissions[profile],
      default_events: profileEvents[profile],
      note: "No private key is generated or stored by CodeTrials.",
    };
  }

  ingestPilotGithubEvent(event: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/github/events", { events: [event] });
  }

  ingestPilotMcpEvent(event: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/mcp/events", { events: [event] });
  }

  ingestPilotCiEvent(event: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/ci/events", { events: [event] });
  }

  ingestPilotAgentEvent(event: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/agents/events", { events: [event] });
  }

  normalizePilotTelemetry(): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/telemetry/normalize");
  }

  checkPilotPrivacy(
    telemetry?: Record<string, unknown>,
    profile = "source-free",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/privacy/check", { telemetry, profile });
  }

  runPilotRefresh(): Promise<Record<string, unknown>> {
    return this.post("/api/pilot/v1/refresh");
  }

  getPilotHealth(): Promise<Record<string, unknown>> {
    return this.get("/api/pilot/v1/health");
  }

  getPilotProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/pilot/v1/proofs/${proofId}`);
  }

  verifyPilotProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/pilot/v1/proofs/${proofId}/verify`);
  }

  getPilotMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/pilot/v1/metrics");
  }
}
