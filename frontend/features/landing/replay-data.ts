export interface ReplayTrackStep {
  label: string;
  agent: string;
  detail: string;
  status: "fail" | "warn" | "reset" | "ok" | "proof";
  deadEndsTotal: number;
  attemptsTotal: number;
  llmCallsTotal: number;
}

export interface ReplayStepPair {
  step: number;
  phase: string;
  withoutOryo: ReplayTrackStep;
  withOryo: ReplayTrackStep;
}

export const REPLAY_STEPS: ReplayStepPair[] = [
  {
    step: 1,
    phase: "Kiro hits bug",
    withoutOryo: {
      label: "Failing pytest (3 failed, 2 passed)",
      agent: "Kiro",
      detail: "Floating-point paise truncation & TOCTOU webhook race discovered.",
      status: "fail",
      deadEndsTotal: 0,
      attemptsTotal: 1,
      llmCallsTotal: 2,
    },
    withOryo: {
      label: "memora_start_session + record findings",
      agent: "Kiro",
      detail: "Logs failed_attempt traps & proof-gated fix (exit_code=0) to Geniffy.",
      status: "ok",
      deadEndsTotal: 0,
      attemptsTotal: 1,
      llmCallsTotal: 2,
    },
  },
  {
    step: 2,
    phase: "Dead end #1",
    withoutOryo: {
      label: "Tries int(float(x) * 100)",
      agent: "Kiro",
      detail: "Breaks on \"19.99\" -> 1998 paise. Knowledge trapped in chat history.",
      status: "fail",
      deadEndsTotal: 1,
      attemptsTotal: 2,
      llmCallsTotal: 4,
    },
    withOryo: {
      label: "memora_finish_session",
      agent: "Kiro",
      detail: "Saves canonical DONE / NEXT / BROKEN handoff tagged for the repo.",
      status: "ok",
      deadEndsTotal: 0,
      attemptsTotal: 1,
      llmCallsTotal: 3,
    },
  },
  {
    step: 3,
    phase: "Hard reset",
    withoutOryo: {
      label: "git checkout -- . && git clean -fd",
      agent: "Reset",
      detail: "Working tree wiped. Antigravity starts completely blind.",
      status: "reset",
      deadEndsTotal: 1,
      attemptsTotal: 2,
      llmCallsTotal: 4,
    },
    withOryo: {
      label: "git checkout -- . && git clean -fd",
      agent: "Reset",
      detail: "Working tree wiped. Shared Geniffy memory remains intact.",
      status: "reset",
      deadEndsTotal: 0,
      attemptsTotal: 1,
      llmCallsTotal: 3,
    },
  },
  {
    step: 4,
    phase: "Antigravity continues",
    withoutOryo: {
      label: "Repeats both dead ends",
      agent: "Antigravity",
      detail: "Retries float truncation & naive lock before finding root cause.",
      status: "warn",
      deadEndsTotal: 3,
      attemptsTotal: 4,
      llmCallsTotal: 9,
    },
    withOryo: {
      label: "Recalls 18 findings & skips dead ends",
      agent: "Antigravity",
      detail: "Applies Decimal + atomic UNIQUE constraint fix on first edit (5 passed).",
      status: "ok",
      deadEndsTotal: 0,
      attemptsTotal: 2,
      llmCallsTotal: 4,
    },
  },
  {
    step: 5,
    phase: "Regression check",
    withoutOryo: {
      label: "Manual re-investigation needed",
      agent: "None",
      detail: "No saved verification command; next agent pays the token cost again.",
      status: "fail",
      deadEndsTotal: 3,
      attemptsTotal: 5,
      llmCallsTotal: 11,
    },
    withOryo: {
      label: "oryo retest — 0 LLM calls",
      agent: "CLI",
      detail: "Replays saved proof command locally. oryo check blocks dead-end diffs.",
      status: "proof",
      deadEndsTotal: 0,
      attemptsTotal: 2,
      llmCallsTotal: 4,
    },
  },
];
