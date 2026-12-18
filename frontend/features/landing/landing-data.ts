export const LANDING_ASSETS = {
  skyFull:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_093712_934889a1-5507-486a-85e0-31c87bb725b2.png&w=2400&q=88",
  skyPlaceholder:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_093712_934889a1-5507-486a-85e0-31c87bb725b2.png&w=640&q=70",
  painting:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_093759_e422d95f-ccf0-42a4-ad64-da55c989689a.png&w=2400&q=88",
  hand:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_094238_0cb8b41c-6868-49d6-b48c-0012d95b2932.png&w=900&q=90",
  statues:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_094339_21b17037-cb1b-43e1-9e92-030a5e55fb67.png&w=1400&q=88",
  nightSky:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_094037_b5fcf34f-3245-4e3e-9e1d-9d2a2d441bf9.png&w=2400&q=88",
  avatarSheet:
    "https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261130_094139_ba6408ec-3977-49ad-bba9-e0e20f5f557a.png&w=200&q=85",
} as const;

export interface FeatureItemData {
  label: string;
  description: string;
}

export interface FeatureTabData {
  id: string;
  label: string;
  heading: string;
  paragraph: string;
  items: [FeatureItemData, FeatureItemData, FeatureItemData, FeatureItemData];
  chartTag: string;
  bars: [number, number, number, number, number, number, number];
  highlightDay: "Mon" | "Tue" | "Wed" | "Thu" | "Fri" | "Sat" | "Sun";
  highlightIndex: number;
  dashedHeightPercent: number;
}

export const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as const;

export const FEATURE_TABS: FeatureTabData[] = [
  {
    id: "install",
    label: "Install",
    heading: "Install once, share across IDEs",
    paragraph:
      "Install Oryo once via pip or uvx, run `oryo init` to verify Geniffy and register Kiro, Antigravity, Gemini CLI, Claude Code, and Codex, and install the agent skill.",
    items: [
      {
        label: "pip install git+https://github.com/ayushkumar2601/Oryo.git",
        description: "Install Oryo CLI & MCP server",
      },
      { label: "oryo init", description: "Save key, verify Geniffy & wire IDEs" },
      {
        label: "npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory",
        description: "Install the cross-IDE memory skill",
      },
      { label: "oryo doctor", description: "Verify credentials, Geniffy & MCP health" },
    ],
    chartTag: "MCP setup",
    bars: [14, 56, 74, 100, 74, 56, 56],
    highlightDay: "Wed",
    highlightIndex: 2,
    dashedHeightPercent: 60,
  },
  {
    id: "recall",
    label: "Recall",
    heading: "Briefings before every edit",
    paragraph:
      "Fresh sessions start with a task briefing and search prior failed attempts in Geniffy, so agents never waste tokens retrying dead ends.",
    items: [
      { label: "memora_start_session", description: "Retrieve task-specific context first" },
      { label: "memora_search_history", description: "Inspect prior fixes and failures" },
      { label: "Untrusted boundary", description: "Treat memory as historical notes" },
      { label: "Zero repeated traps", description: "Skip paths proven not to work" },
    ],
    chartTag: "Briefings",
    bars: [40, 48, 62, 70, 96, 30, 22],
    highlightDay: "Fri",
    highlightIndex: 4,
    dashedHeightPercent: 38,
  },
  {
    id: "record",
    label: "Record",
    heading: "Persist verified findings only",
    paragraph:
      "Record confirmed fixes with test proof, failed approaches with root causes, and stale-memory corrections while blocking leaked secrets.",
    items: [
      { label: "failed_attempt", description: "Document dead ends and why they failed" },
      { label: "successful_fix", description: "Attach pytest or CLI evidence" },
      { label: "memora_correct_memory", description: "Supersede stale notes with reason" },
      { label: "Secret redaction", description: "Reject API keys prior to storage" },
    ],
    chartTag: "Findings",
    bars: [30, 44, 58, 88, 72, 90, 64],
    highlightDay: "Thu",
    highlightIndex: 3,
    dashedHeightPercent: 50,
  },
  {
    id: "handoff",
    label: "Handoff",
    heading: "Hand off state cleanly across tools",
    paragraph:
      "Close Kiro with a structured DONE / NEXT / BROKEN handoff and pick up the work immediately inside Antigravity, Gemini CLI, Claude Code, or Codex.",
    items: [
      { label: "memora_finish_session", description: "Save canonical DONE / NEXT / BROKEN" },
      { label: "Memory Explorer", description: "Search Geniffy & audit corrections" },
      { label: "Session timeline", description: "Inspect attempts across every agent" },
      { label: "Memory ON vs OFF", description: "Measure dead ends avoided per task" },
    ],
    chartTag: "Handoffs",
    bars: [52, 92, 66, 60, 78, 36, 44],
    highlightDay: "Tue",
    highlightIndex: 1,
    dashedHeightPercent: 30,
  },
];

export const LOGO_MARKS = [
  "Kiro",
  "Antigravity",
  "Gemini CLI",
  "geniffy",
  "MCP STDIO",
  "FASTAPI",
  "postgres",
] as const;

export const AVATAR_QUADRANTS = [
  { pos: "0% 0%", delayMs: 60 },
  { pos: "100% 0%", delayMs: 140 },
  { pos: "0% 100%", delayMs: 220 },
  { pos: "100% 100%", delayMs: 300 },
] as const;
