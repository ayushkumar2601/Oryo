"use client";

import * as React from "react";
import { ArrowCounterClockwise, CaretDown, CaretUp, Check, Copy } from "@phosphor-icons/react";

type TerminalLine =
  | {
      id: string;
      kind: "command";
      verb: string;
      rest: string;
    }
  | {
      id: string;
      kind: "output";
      text: string;
    };

const TERMINAL_SEQUENCE: TerminalLine[] = [
  {
    id: "cmd-pip",
    kind: "command",
    verb: "pip",
    rest: " install git+https://github.com/ayushkumar2601/Oryo.git",
  },
  {
    id: "out-pip-1",
    kind: "output",
    text: "✓ Installed oryo 0.1.0 (CLI + oryo-mcp stdio server)",
  },
  {
    id: "cmd-init",
    kind: "command",
    verb: "oryo",
    rest: " init",
  },
  {
    id: "out-init-1",
    kind: "output",
    text: "✓ Verified Geniffy space memora_studio1 -> ~/.config/oryo/credentials.env (0600)",
  },
  {
    id: "out-init-2",
    kind: "output",
    text: "✓ Registered \"oryo\" MCP -> Kiro, Antigravity, Gemini CLI, Claude Code",
  },
  {
    id: "cmd-skill",
    kind: "command",
    verb: "npx",
    rest: " skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y",
  },
  {
    id: "out-skill-1",
    kind: "output",
    text: "✓ Installed oryo-shared-memory SKILL.md across local agents",
  },
  {
    id: "cmd-doctor",
    kind: "command",
    verb: "oryo",
    rest: " doctor",
  },
  {
    id: "out-doctor-1",
    kind: "output",
    text: "✓ Geniffy auth: OK · kiro: oryo:OK · antigravity: oryo:OK · gemini: oryo:OK",
  },
];

interface CopyCommandItem {
  id: string;
  label: string;
  hint: string;
  command: string;
}

const COPYABLE_COMMANDS: CopyCommandItem[] = [
  {
    id: "pip",
    label: "1. Install CLI & MCP",
    hint: "or zero-install: uvx --from git+https://github.com/ayushkumar2601/Oryo.git oryo-setup",
    command: "pip install git+https://github.com/ayushkumar2601/Oryo.git",
  },
  {
    id: "init",
    label: "2. Save Geniffy key & wire IDEs",
    hint: "Writes 0600 credentials and registers \"oryo\" across your local editors",
    command: "oryo init",
  },
  {
    id: "skill",
    label: "3. Install SKILL.md protocol",
    hint: "Teaches agents memora_start_session, dead-end checks & handoffs",
    command: "npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y",
  },
  {
    id: "doctor",
    label: "4. Verify health & auth",
    hint: "Checks ~/.config/oryo/credentials.env, Geniffy /v1/me & MCP JSON/TOML",
    command: "oryo doctor",
  },
];

const MCP_TOOLS = [
  "memora_start_session",
  "memora_search_history",
  "memora_record_finding",
  "memora_correct_memory",
  "memora_finish_session",
];

const ALL_COMMANDS_TEXT = COPYABLE_COMMANDS.map((c) => c.command).join("\n");

function getFullTextLength(): number {
  return TERMINAL_SEQUENCE.reduce((acc, line) => {
    if (line.kind === "command") {
      return acc + line.verb.length + line.rest.length + 1;
    }
    return acc + line.text.length + 1;
  }, 0);
}

const TOTAL_CHARS = getFullTextLength();

export function InstallTerminalSection() {
  const sectionRef = React.useRef<HTMLElement | null>(null);
  const [hasStarted, setHasStarted] = React.useState(false);
  const [typedChars, setTypedChars] = React.useState(0);
  const [copiedId, setCopiedId] = React.useState<string | null>(null);
  const [expanded, setExpanded] = React.useState(false);

  React.useEffect(() => {
    if (typeof window === "undefined") return;
    const el = sectionRef.current;
    if (!el || typeof IntersectionObserver === "undefined") {
      const id = window.setTimeout(() => {
        setHasStarted(true);
        setTypedChars(TOTAL_CHARS);
      }, 0);
      return () => window.clearTimeout(id);
    }

    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
          setHasStarted(true);
          if (reduced) setTypedChars(TOTAL_CHARS);
          obs.disconnect();
        }
      },
      { threshold: 0.16 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  React.useEffect(() => {
    if (!hasStarted || typedChars >= TOTAL_CHARS) return;

    // Advance fast on output lines and naturally on typed commands.
    let cursor = 0;
    let currentLine: TerminalLine | undefined;
    for (const line of TERMINAL_SEQUENCE) {
      const len =
        line.kind === "command"
          ? line.verb.length + line.rest.length + 1
          : line.text.length + 1;
      if (typedChars < cursor + len) {
        currentLine = line;
        break;
      }
      cursor += len;
    }

    const step = currentLine?.kind === "output" ? 6 : 2;
    const delay = currentLine?.kind === "output" ? 14 : 26;

    const timer = window.setTimeout(() => {
      setTypedChars((prev) => Math.min(TOTAL_CHARS, prev + step));
    }, delay);

    return () => window.clearTimeout(timer);
  }, [hasStarted, typedChars]);

  const handleCopy = React.useCallback(async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Clipboard may be unavailable in non-HTTPS or test environments.
    }
    setCopiedId(id);
    window.setTimeout(() => {
      setCopiedId((current) => (current === id ? null : current));
    }, 1800);
  }, []);

  const handleReplay = React.useCallback(() => {
    setHasStarted(true);
    setTypedChars(0);
  }, []);

  // Compute partially revealed lines from typedChars.
  const renderedLines: Array<{
    line: TerminalLine;
    visibleText: string;
    isTypingHere: boolean;
  }> = [];
  let offset = 0;
  for (const line of TERMINAL_SEQUENCE) {
    const full = line.kind === "command" ? `${line.verb}${line.rest}` : line.text;
    const lineBudget = full.length + 1;
    if (typedChars <= offset) break;
    const charsHere = Math.min(full.length, typedChars - offset);
    renderedLines.push({
      line,
      visibleText: full.slice(0, charsHere),
      isTypingHere: typedChars < offset + lineBudget,
    });
    offset += lineBudget;
  }

  const finishedTyping = typedChars >= TOTAL_CHARS;

  const visibleCommands = expanded ? COPYABLE_COMMANDS : COPYABLE_COMMANDS.slice(0, 2);

  return (
    <section
      id="install-terminal"
      ref={sectionRef}
      className="border-t border-[#e6e7ea] px-4 md:px-10"
      style={{
        paddingTop: "clamp(64px, 8vw, 112px)",
        paddingBottom: "clamp(64px, 8vw, 112px)",
      }}
    >
      <div className="grid grid-cols-1 items-start gap-10 lg:grid-cols-[1.12fr_0.88fr] lg:gap-12">
        {/* Left: Apple macOS Terminal Window */}
        <div className="min-w-0 overflow-hidden rounded-xl border border-[#27272b] bg-[#111215] shadow-[0_24px_60px_rgba(20,22,28,0.16)]">
          {/* Terminal Window Chrome */}
          <div className="flex items-center justify-between border-b border-[#25262b] bg-[#1c1d21] px-4 py-3">
            <div className="flex items-center gap-2" aria-hidden="true">
              <span className="h-3 w-3 rounded-full bg-[#ff5f56]" />
              <span className="h-3 w-3 rounded-full bg-[#ffbd2e]" />
              <span className="h-3 w-3 rounded-full bg-[#27c93f]" />
            </div>

            <span className="font-mono text-[12.5px] font-medium text-[#a1a1aa]">
              Ayush-Macbook — zsh
            </span>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={handleReplay}
                aria-label="Replay terminal animation"
                className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-[#30323a] bg-[#24252b] px-2 py-1 text-[11.5px] font-medium text-[#d4d4d8] transition-colors hover:border-[#3f424d] hover:text-white"
              >
                <ArrowCounterClockwise size={13} />
                <span className="hidden sm:inline">Replay</span>
              </button>
              <button
                type="button"
                onClick={() => handleCopy("all", ALL_COMMANDS_TEXT)}
                aria-label="Copy all setup commands"
                className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-[#30323a] bg-[#24252b] px-2.5 py-1 text-[11.5px] font-medium text-[#e4e4e7] transition-colors hover:border-[#2b8bf2] hover:text-white"
              >
                {copiedId === "all" ? (
                  <>
                    <Check size={13} className="text-[#34d399]" />
                    <span className="text-[#34d399]">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy size={13} />
                    <span>Copy all</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Terminal Body */}
          <div className="min-h-[370px] overflow-x-auto p-5 font-mono text-[13px] leading-[1.72] text-[#e4e4e7]">
            <div className="space-y-1">
              {renderedLines.map(({ line, visibleText, isTypingHere }) => {
                if (line.kind === "output") {
                  return (
                    <div key={line.id} className="text-[#a1a1aa]">
                      {visibleText}
                      {isTypingHere ? (
                        <span className="ml-0.5 inline-block h-[14px] w-[7px] bg-[#e4e4e7] align-middle" />
                      ) : null}
                    </div>
                  );
                }

                const verbPart = visibleText.slice(0, line.verb.length);
                const restPart = visibleText.slice(line.verb.length);

                return (
                  <div
                    key={line.id}
                    className="group flex items-start justify-between gap-3 pt-1 first:pt-0"
                  >
                    <div className="min-w-0 break-all sm:break-normal">
                      <span className="text-[#4fa3ff]">Ayush-Macbook</span>
                      <span className="text-[#a1a1aa]">:~</span>
                      <span className="text-[#e4e4e7]">$ </span>
                      <span className="text-[#34d399]">{verbPart}</span>
                      <span className="text-[#f4f4f5]">{restPart}</span>
                      {isTypingHere ? (
                        <span className="ml-0.5 inline-block h-[14px] w-[7px] bg-[#e4e4e7] align-middle" />
                      ) : null}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleCopy(line.id, `${line.verb}${line.rest}`)}
                      aria-label={`Copy ${line.verb}${line.rest}`}
                      className="shrink-0 cursor-pointer rounded border border-transparent p-1 text-[#71717a] opacity-70 transition-all group-hover:border-[#2e3038] group-hover:bg-[#1e1f24] group-hover:text-[#e4e4e7] group-hover:opacity-100"
                    >
                      {copiedId === line.id ? (
                        <Check size={13} className="text-[#34d399]" />
                      ) : (
                        <Copy size={13} />
                      )}
                    </button>
                  </div>
                );
              })}

              {finishedTyping || typedChars === 0 ? (
                <div className="pt-1">
                  <span className="text-[#4fa3ff]">Ayush-Macbook</span>
                  <span className="text-[#a1a1aa]">:~</span>
                  <span className="text-[#e4e4e7]">$ </span>
                  <span className="inline-block h-[15px] w-[8px] animate-pulse bg-[#e4e4e7] align-middle" />
                </div>
              ) : null}
            </div>
          </div>
        </div>

        {/* Right: Quick Copy Commands + Collapsible MCP Server & SKILL.md Details */}
        <div className="min-w-0 space-y-4">
          <div>
            <p className="text-[12px] font-medium uppercase tracking-[0.12em] text-[#2b8bf2]">
              Terminal &amp; MCP Setup
            </p>
            <h2
              className="mt-1.5 font-semibold text-[#14161c]"
              style={{
                fontSize: "clamp(28px, 2.8vw, 40px)",
                lineHeight: 1.08,
                letterSpacing: "-0.03em",
              }}
            >
              Install CLI, MCP &amp; SKILL.md
            </h2>
            <p className="mt-2 text-[14.5px] leading-[1.48] text-[#7b7f8a]">
              Keys stay in{" "}
              <code className="bg-[#f4f5f7] px-1.5 py-0.5 font-mono text-[12.5px] text-[#14161c]">
                ~/.config/oryo/credentials.env
              </code>{" "}
              (<code className="font-mono text-[12.5px] text-[#14161c]">0600</code>) and never enter
              IDE MCP files.
            </p>
          </div>

          {/* Copyable Command List */}
          <div className="space-y-2">
            {visibleCommands.map((item) => (
              <div
                key={item.id}
                className="border border-[#e6e7ea] bg-white p-2.5 transition-colors hover:border-[#cfd4dc]"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[12.5px] font-medium text-[#14161c]">{item.label}</span>
                  <button
                    type="button"
                    onClick={() => handleCopy(`row-${item.id}`, item.command)}
                    className="inline-flex shrink-0 cursor-pointer items-center gap-1 border border-[#e6e7ea] bg-[#fafafa] px-2 py-0.5 text-[11.5px] font-medium text-[#14161c] transition-colors hover:border-[#2b8bf2] hover:text-[#2b8bf2]"
                  >
                    {copiedId === `row-${item.id}` ? (
                      <>
                        <Check size={12} className="text-[#16a34a]" />
                        <span className="text-[#16a34a]">Copied</span>
                      </>
                    ) : (
                      <>
                        <Copy size={12} />
                        <span>Copy</span>
                      </>
                    )}
                  </button>
                </div>
                <pre className="mt-1 overflow-x-auto bg-[#f6f7f9] px-2.5 py-1.5 font-mono text-[12px] text-[#14161c]">
                  <code>{item.command}</code>
                </pre>
                <p className="mt-1 text-[11.5px] text-[#7b7f8a]">{item.hint}</p>
              </div>
            ))}
          </div>

          {expanded ? (
            /* MCP Architecture Summary */
            <div className="border border-[#e6e7ea] bg-[#fafafa] p-4">
              <div className="flex items-center justify-between gap-2 border-b border-[#e6e7ea] pb-2.5">
                <span className="text-[13px] font-medium text-[#14161c]">
                  Oryo MCP Server Details
                </span>
                <span className="bg-[#2b8bf2] px-2 py-0.5 font-mono text-[11px] font-medium text-white">
                  stdio · oryo-mcp
                </span>
              </div>

              <dl className="mt-3 space-y-2.5 text-[13px]">
                <div>
                  <dt className="font-medium text-[#14161c]">5 Exposed MCP Tools</dt>
                  <dd className="mt-1 flex flex-wrap gap-1.5">
                    {MCP_TOOLS.map((tool) => (
                      <code
                        key={tool}
                        className="border border-[#e6e7ea] bg-white px-1.5 py-0.5 font-mono text-[11.5px] text-[#14161c]"
                      >
                        {tool}
                      </code>
                    ))}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-[#14161c]">Supported Coding Agents</dt>
                  <dd className="text-[#7b7f8a]">
                    Kiro, Antigravity, Gemini CLI, Claude Code &amp; Codex (registered under{" "}
                    <code className="font-mono text-[12px] text-[#14161c]">&quot;oryo&quot;</code>)
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-[#14161c]">Shared Geniffy Space &amp; Skill</dt>
                  <dd className="text-[#7b7f8a]">
                    Connects to{" "}
                    <code className="font-mono text-[12px] text-[#14161c]">memora_studio1</code> with{" "}
                    <code className="font-mono text-[12px] text-[#14161c]">
                      skills/oryo-shared-memory/SKILL.md
                    </code>
                  </dd>
                </div>
              </dl>
            </div>
          ) : null}

          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((prev) => !prev)}
            className="flex w-full cursor-pointer items-center justify-between border border-[#e6e7ea] bg-[#fafafa] px-3.5 py-2.5 text-[13px] font-medium text-[#14161c] transition-colors hover:border-[#2b8bf2] hover:text-[#2b8bf2]"
          >
            <span>
              {expanded ? "Show less" : "Show more · SKILL.md, oryo doctor & MCP details"}
            </span>
            {expanded ? <CaretUp size={15} /> : <CaretDown size={15} />}
          </button>
        </div>
      </div>
    </section>
  );
}
