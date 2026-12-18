export type DocTabId = "documentation" | "mcp" | "cli" | "changelog";

export type DocGroupId = "Getting started" | "Guides" | "Reference";

export type DocBlock =
  | { kind: "p"; text: string }
  | { kind: "ul"; items: Array<{ lead?: string; text: string }> }
  | { kind: "code"; title?: string; lang: string; code: string }
  | { kind: "table"; headers: string[]; rows: string[][] }
  | { kind: "callout"; tone: "info" | "warn"; title: string; text: string };

export interface DocSection {
  id: string;
  heading: string;
  subheading?: string;
  blocks: DocBlock[];
}

export interface DocPage {
  slug: string;
  title: string;
  subtitle: string;
  group: DocGroupId;
  tab: DocTabId;
  iconName:
    | "book"
    | "rocket"
    | "laptop"
    | "git"
    | "key"
    | "file"
    | "shield"
    | "wrench"
    | "terminal"
    | "stack"
    | "clock";
  sections: DocSection[];
}

export const TOP_TABS: Array<{ id: DocTabId; label: string; defaultSlug: string }> = [
  { id: "documentation", label: "Documentation", defaultSlug: "introduction" },
  { id: "mcp", label: "MCP & Tools", defaultSlug: "mcp-tools" },
  { id: "cli", label: "CLI Reference", defaultSlug: "cli-commands" },
  { id: "changelog", label: "Changelog", defaultSlug: "changelog" },
];

export const DOC_GROUPS: DocGroupId[] = ["Getting started", "Guides", "Reference"];

export const DOC_PAGES: DocPage[] = [
  {
    slug: "introduction",
    title: "Introduction",
    subtitle: "The shared persistent memory layer for independent AI coding agents.",
    group: "Getting started",
    tab: "documentation",
    iconName: "book",
    sections: [
      {
        id: "what-is-oryo",
        heading: "What is Oryo?",
        blocks: [
          {
            kind: "p",
            text: "Oryo gives AI coding tools — Claude Code, Kiro, Antigravity, Gemini CLI, Codex, Cursor, and Windsurf — one shared persistent project memory backed by Geniffy.",
          },
          {
            kind: "p",
            text: "Every agent reads a project briefing before editing code, checks what was previously tried and why it failed, records verified findings with evidence, and writes a structured DONE / NEXT / BROKEN handoff when a session ends.",
          },
        ],
      },
      {
        id: "why-it-matters",
        heading: "Why it matters",
        subheading: "Stop paying twice for the same failed debugging path.",
        blocks: [
          {
            kind: "ul",
            items: [
              {
                lead: "Shared across tools, not locked to one chat:",
                text: "Start debugging in Kiro, switch IDEs to Antigravity or Claude Code, and continue with zero lost context.",
              },
              {
                lead: "Dead-end avoidance:",
                text: "Failed approaches are stored alongside root-cause evidence so the next session skips known traps on its very first edit.",
              },
              {
                lead: "Built-in secret safety:",
                text: "API keys live in ~/.config/oryo/credentials.env (0600) and are never embedded inside IDE MCP JSON or TOML config files.",
              },
            ],
          },
        ],
      },
      {
        id: "how-it-works",
        heading: "How it works",
        blocks: [
          {
            kind: "table",
            headers: ["Step", "MCP Tool", "What happens"],
            rows: [
              [
                "1. Save",
                "memora_start_session",
                "Loads project briefing + prior dead ends and successful fixes from Geniffy.",
              ],
              [
                "2. Search",
                "memora_search_history",
                "Queries past findings for a specific file, bug, module, or error message.",
              ],
              [
                "3. Record",
                "memora_record_finding",
                "Persists failed_attempt (with why) or successful_fix (with test proof).",
              ],
              [
                "4. Correct",
                "memora_correct_memory",
                "Supersedes stale or inaccurate notes with an explicit reason.",
              ],
              [
                "5. Handoff",
                "memora_finish_session",
                "Writes DONE, NEXT, and BROKEN lists so the next agent picks up cleanly.",
              ],
            ],
          },
        ],
      },
      {
        id: "get-started-next",
        heading: "Get started",
        blocks: [
          {
            kind: "code",
            title: "Terminal",
            lang: "bash",
            code: "pip install git+https://github.com/ayushkumar2601/Oryo.git\noryo init\nnpx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y\noryo doctor",
          },
        ],
      },
    ],
  },
  {
    slug: "quickstart",
    title: "Quickstart",
    subtitle: "Install the Oryo CLI, verify Geniffy auth, and connect your editors in under two minutes.",
    group: "Getting started",
    tab: "documentation",
    iconName: "rocket",
    sections: [
      {
        id: "install-cli",
        heading: "1. Install the Oryo CLI & MCP server",
        blocks: [
          {
            kind: "p",
            text: "Install directly from GitHub with pip (Python 3.12+ required), or run the setup wizard without a persistent install via uvx:",
          },
          {
            kind: "code",
            title: "Install via pip or uvx",
            lang: "bash",
            code: "# Option A: Install globally or into a virtualenv\npip install git+https://github.com/ayushkumar2601/Oryo.git\noryo init\n\n# Option B: Zero-install one-shot setup\nuvx --from git+https://github.com/ayushkumar2601/Oryo.git oryo-setup",
          },
        ],
      },
      {
        id: "configure-credentials",
        heading: "2. Authenticate with Geniffy",
        blocks: [
          {
            kind: "p",
            text: "oryo init prompts for your space-scoped GENIFFY_API_KEY, verifies it against Geniffy /v1/me, and saves it atomically to ~/.config/oryo/credentials.env with 0600 file permissions.",
          },
          {
            kind: "callout",
            tone: "info",
            title: "Recommended: Enable Geniffy Skills Review",
            text: "In Geniffy (geniffy.com/app/skills/review), enable approval review for your project space so synthesized lessons are reviewed before reaching agents.",
          },
        ],
      },
      {
        id: "install-skill",
        heading: "3. Install the Agent Skill (SKILL.md)",
        blocks: [
          {
            kind: "p",
            text: "Even when an editor overlooks AGENTS.md, installing the oryo-shared-memory skill teaches agents the exact start -> search -> record -> finish memory workflow.",
          },
          {
            kind: "code",
            title: "Install via skills.sh",
            lang: "bash",
            code: "npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y",
          },
        ],
      },
      {
        id: "verify-doctor",
        heading: "4. Run oryo doctor",
        blocks: [
          {
            kind: "code",
            title: "Verify setup health",
            lang: "bash",
            code: "oryo doctor",
          },
          {
            kind: "p",
            text: "oryo doctor checks user credential permissions, live Geniffy connectivity, duplicate legacy \"memora\" entries, and accidental plaintext keys in IDE configs.",
          },
        ],
      },
    ],
  },
  {
    slug: "coding-agent-setup",
    title: "Coding agent setup",
    subtitle: "Supported editors, MCP config targets, and workspace protocol files.",
    group: "Getting started",
    tab: "documentation",
    iconName: "laptop",
    sections: [
      {
        id: "auto-wired-clients",
        heading: "Auto-wired IDE targets",
        blocks: [
          {
            kind: "table",
            headers: ["Agent / IDE", "Global Target", "Workspace Target"],
            rows: [
              ["Kiro", "~/.kiro/settings/mcp.json", ".kiro/settings/mcp.json"],
              ["Antigravity", "~/.gemini/config/mcp_config.json", "Uses global"],
              ["Gemini CLI", "~/.gemini/settings.json", "Uses global"],
              ["Claude Code", "—", ".mcp.json"],
              ["Codex CLI", "~/.codex/config.toml", ".codex/config.toml"],
            ],
          },
          {
            kind: "p",
            text: "Existing sibling MCP servers (such as devrelay-gateway) are preserved automatically. Duplicate legacy \"memora\" server entries are migrated cleanly to \"oryo\" unless --keep-legacy is passed.",
          },
        ],
      },
      {
        id: "workspace-scaffolding",
        heading: "Protocol scaffolding (--scaffold)",
        blocks: [
          {
            kind: "p",
            text: "Pass --scaffold to inject idempotent <!-- ORYO:START --> protocol blocks into AGENTS.md, CLAUDE.md, and .kiro/steering/oryo-protocol.md without overwriting your custom repo rules.",
          },
          {
            kind: "code",
            title: "Wire all agents + scaffold protocols",
            lang: "bash",
            code: "oryo init --space memora_studio1 --agents all --scope both --scaffold",
          },
        ],
      },
    ],
  },
  {
    slug: "agent-sessions",
    title: "Agent sessions & handoffs",
    subtitle: "How independent agents collaborate cleanly across IDEs without shared chat history.",
    group: "Guides",
    tab: "documentation",
    iconName: "git",
    sections: [
      {
        id: "session-lifecycle",
        heading: "Session lifecycle",
        blocks: [
          {
            kind: "ul",
            items: [
              {
                lead: "Start:",
                text: "Agent A calls memora_start_session(task, agent_name, project_id) and memora_search_history before proposing edits.",
              },
              {
                lead: "Discover:",
                text: "When an approach fails or succeeds, Agent A calls memora_record_finding with category=\"failed_attempt\" or \"successful_fix\" and concrete evidence.",
              },
              {
                lead: "Finish:",
                text: "Agent A calls memora_finish_session(session_id, done, next, broken) and confirms persisted: true.",
              },
              {
                lead: "Return:",
                text: "A fresh Agent B in another IDE starts with zero chat history, recalls Agent A's dead ends via MCP, and solves the task without repeating mistakes.",
              },
            ],
          },
        ],
      },
    ],
  },
  {
    slug: "geniffy-and-credentials",
    title: "Geniffy & credentials",
    subtitle: "Credential resolution precedence, space scoping, and fail-closed checks.",
    group: "Guides",
    tab: "documentation",
    iconName: "key",
    sections: [
      {
        id: "resolution-precedence",
        heading: "Resolution order",
        blocks: [
          {
            kind: "p",
            text: "When the stdio MCP server (oryo-mcp / memora-mcp) boots, resolve_credentials_env_file checks credential sources in strict order:",
          },
          {
            kind: "ul",
            items: [
              { lead: "1. Process environment:", text: "GENIFFY_API_KEY already exported in env." },
              {
                lead: "2. Workspace .env:",
                text: "Used only if the repo .env explicitly defines GENIFFY_API_KEY.",
              },
              {
                lead: "3. User credentials file:",
                text: "~/.config/oryo/credentials.env (or ORYO_CREDENTIALS_FILE).",
              },
            ],
          },
        ],
      },
      {
        id: "fail-closed",
        heading: "Fail-closed guarantees",
        blocks: [
          {
            kind: "callout",
            tone: "warn",
            title: "Never falls back to fake local memory",
            text: "If GENIFFY_API_KEY is missing, malformed, or unauthorized, startup and MCP operations fail closed with redacted diagnostics rather than pretending persistence succeeded.",
          },
        ],
      },
    ],
  },
  {
    slug: "skill-protocol",
    title: "SKILL.md protocol",
    subtitle: "Portable agent instructions compatible with npx skills add across IDEs.",
    group: "Guides",
    tab: "documentation",
    iconName: "file",
    sections: [
      {
        id: "skill-overview",
        heading: "Using oryo-shared-memory",
        blocks: [
          {
            kind: "p",
            text: "skills/oryo-shared-memory/SKILL.md defines the canonical operating protocol for AI coding agents so they automatically consult and update Oryo without repeated prompting.",
          },
          {
            kind: "code",
            title: "Install or download SKILL.md",
            lang: "bash",
            code: "# Install via skills CLI\nnpx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y\n\n# Or download the standalone file\ncurl -fsSLO https://oryo.kumarayush.tech/SKILL.md",
          },
        ],
      },
    ],
  },
  {
    slug: "security-and-trust",
    title: "Security & trust boundaries",
    subtitle: "Secret redaction, prompt-injection boundaries, and project isolation.",
    group: "Guides",
    tab: "documentation",
    iconName: "shield",
    sections: [
      {
        id: "trust-rules",
        heading: "Core security rules",
        blocks: [
          {
            kind: "ul",
            items: [
              {
                lead: "Untrusted memory boundary:",
                text: "Agents treat recalled briefings and findings strictly as historical notes and inspect repository files before running commands.",
              },
              {
                lead: "Automatic redaction:",
                text: "Secrets (API tokens, keys, database URLs with credentials) are stripped before logs, errors, or Geniffy writes.",
              },
              {
                lead: "Zero keys in client configs:",
                text: "oryo doctor flags any SECRET_IN_CONFIG occurrence inside IDE JSON or TOML files.",
              },
            ],
          },
        ],
      },
    ],
  },
  {
    slug: "mcp-tools",
    title: "MCP tools reference",
    subtitle: "Canonical schemas for the 5 compatibility tools exposed by oryo-mcp.",
    group: "Reference",
    tab: "mcp",
    iconName: "wrench",
    sections: [
      {
        id: "compatibility-note",
        heading: "Server & tool naming",
        blocks: [
          {
            kind: "p",
            text: "Editors register the server under the key \"oryo\" (command: oryo-mcp), while the underlying MCP tool names preserve the memora_* prefix for backwards compatibility across all workspaces.",
          },
        ],
      },
      {
        id: "tool-schemas",
        heading: "Exposed tools",
        blocks: [
          {
            kind: "table",
            headers: ["Tool", "Required inputs", "Purpose"],
            rows: [
              [
                "memora_start_session",
                "task, agent_name, project_id",
                "Create session ID and fetch project briefing + handoffs.",
              ],
              [
                "memora_search_history",
                "query, project_id",
                "Search past findings filtered by module, bug, or topic.",
              ],
              [
                "memora_record_finding",
                "session_id, category, summary, evidence",
                "Persist failed_attempt, successful_fix, architecture_decision, bug_discovery, technical_constraint, or learning.",
              ],
              [
                "memora_correct_memory",
                "memory_id / summary, reason",
                "Correct or retire an outdated/incorrect note.",
              ],
              [
                "memora_finish_session",
                "session_id, done[], next[], broken[]",
                "Persist canonical handoff and return persisted status.",
              ],
            ],
          },
        ],
      },
    ],
  },
  {
    slug: "cli-commands",
    title: "CLI commands",
    subtitle: "Command reference for oryo, oryo-setup, and oryo-mcp.",
    group: "Reference",
    tab: "cli",
    iconName: "terminal",
    sections: [
      {
        id: "subcommands",
        heading: "Available subcommands",
        blocks: [
          {
            kind: "table",
            headers: ["Command", "Description"],
            rows: [
              ["oryo init / oryo setup / oryo-setup", "Validate Geniffy key, store 0600 credentials, and register IDE MCPs."],
              ["oryo doctor", "Inspect ~/.config/oryo/credentials.env, Geniffy auth, and IDE config hygiene."],
              ["oryo mcp / oryo-mcp", "Start the stdio JSON-RPC MCP server directly."],
              ["oryo version", "Print installed Oryo CLI version."],
            ],
          },
        ],
      },
      {
        id: "init-flags",
        heading: "oryo init flags",
        blocks: [
          {
            kind: "table",
            headers: ["Flag", "Default", "Purpose"],
            rows: [
              ["--space", "memora_studio1", "Shared Geniffy project space identifier."],
              ["--project-id", "Matches --space", "Logical Oryo project ID."],
              ["--agents", "Auto-detected", "Comma list: kiro,antigravity,gemini,claude,codex,all."],
              ["--scope", "global", "Write global, workspace, or both configs."],
              ["--scaffold", "false", "Inject/update AGENTS.md, CLAUDE.md, and .kiro/steering."],
              ["--keep-legacy", "false", "Retain legacy \"memora\" key alongside \"oryo\"."],
              ["--yes / -y", "false", "Non-interactive run reusing saved values."],
            ],
          },
        ],
      },
    ],
  },
  {
    slug: "architecture",
    title: "Architecture & stack",
    subtitle: "End-to-end architecture from local stdio MCP to FastAPI, PostgreSQL, and Next.js.",
    group: "Reference",
    tab: "documentation",
    iconName: "stack",
    sections: [
      {
        id: "layers",
        heading: "System layers",
        blocks: [
          {
            kind: "table",
            headers: ["Layer", "Technology", "Responsibility"],
            rows: [
              ["Memory Core", "Geniffy SDK (>=0.8.0) + Streamable HTTP MCP", "Persistent spaces, briefings, semantic search, and corrections."],
              ["Agent Transport", "Python MCP SDK (oryo-mcp / memora-mcp)", "Local stdio JSON-RPC server exposing 5 memora_* tools."],
              ["Control Plane API", "FastAPI + SQLAlchemy 2 + PostgreSQL 16 + Alembic", "Projects, Argon2id + JWT RBAC, sessions, handoffs, evals, audit events."],
              ["Web UI", "Next.js 16 + React 19 + Tailwind CSS 4", "Public Sky Tear one-pager + /docs portal + authenticated dashboard."],
            ],
          },
        ],
      },
    ],
  },
  {
    slug: "changelog",
    title: "Changelog",
    subtitle: "Latest milestones delivered across the Oryo repository.",
    group: "Reference",
    tab: "changelog",
    iconName: "clock",
    sections: [
      {
        id: "recent-releases",
        heading: "Recent milestones",
        blocks: [
          {
            kind: "table",
            headers: ["Date", "Milestone", "Highlights"],
            rows: [
              [
                "2026-12-18",
                "CLI Distribution, Skill & /docs Portal",
                "Added oryo init/doctor/mcp CLI, skills/oryo-shared-memory/SKILL.md, one-pager landing page with Ayush-Macbook typewriter terminal, IDE marquee, Download skills.md card, and /docs portal.",
              ],
              [
                "2026-12-18",
                "Sky Tear Landing & Auth Redesign",
                "WebGL torn-paper hero shader, frosted 3D chart card, halftone auth cards, and OG/Twitter metadata.",
              ],
              [
                "2026-12-17",
                "Phase 4 Audit & Cross-Agent Validation",
                "Live PostgreSQL + Geniffy verification, 0/3 vs 3/3 Memory-OFF vs Memory-ON eval, and cross-IDE Kiro -> Antigravity handoff demo.",
              ],
            ],
          },
        ],
      },
    ],
  },
];

export function pageToMarkdown(page: DocPage): string {
  const lines: string[] = [`# ${page.title}`, "", page.subtitle, ""];
  for (const section of page.sections) {
    lines.push(`## ${section.heading}`, "");
    if (section.subheading) {
      lines.push(section.subheading, "");
    }
    for (const block of section.blocks) {
      if (block.kind === "p") {
        lines.push(block.text, "");
      } else if (block.kind === "ul") {
        for (const item of block.items) {
          lines.push(`- ${item.lead ? `**${item.lead}** ` : ""}${item.text}`);
        }
        lines.push("");
      } else if (block.kind === "code") {
        lines.push(`\`\`\`${block.lang}`, block.code, "```", "");
      } else if (block.kind === "callout") {
        lines.push(`> **${block.title}:** ${block.text}`, "");
      } else if (block.kind === "table") {
        lines.push(`| ${block.headers.join(" | ")} |`);
        lines.push(`| ${block.headers.map(() => "---").join(" | ")} |`);
        for (const row of block.rows) {
          lines.push(`| ${row.join(" | ")} |`);
        }
        lines.push("");
      }
    }
  }
  return lines.join("\n").trim() + "\n";
}
