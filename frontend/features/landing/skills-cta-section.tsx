"use client";

import { LANDING_ASSETS } from "./landing-data";

const KEY_ROWS = [
  ["esc", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "del"],
  ["tab", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "\\"],
  ["caps", "A", "S", "D", "F", "G", "H", "J", "K", "L", "ret"],
  ["shift", "Z", "X", "C", "V", "B", "N", "M", ",", ".", "/"],
];

function BackgroundMockupCollage({ side }: { side: "left" | "right" }) {
  return (
    <div
      aria-hidden="true"
      className={`pointer-events-none hidden select-none md:grid grid-cols-2 gap-3 opacity-85 ${
        side === "left" ? "-ml-10 pr-6" : "-mr-10 pl-6"
      }`}
    >
      {/* Top Left Card inside collage */}
      <div className="space-y-3">
        <div className="rounded-xl border border-[#e6e7ea] bg-white p-3.5 shadow-[0_4px_16px_rgba(20,22,28,0.03)]">
          <p className="text-[12px] font-semibold text-[#27272a]">
            {side === "left" ? "Autonomous AI memory" : "IDE skill injection"}
          </p>
          <p className="mt-0.5 text-[9.5px] text-[#8c919c]">
            {side === "left"
              ? "From debugging to handoff, persistently"
              : "Shared rules across coding tools"}
          </p>
          <div className="mt-2.5 rounded-lg border border-[#eceef2] bg-[#fafafa] p-2.5">
            <div className="mb-1.5 flex items-center justify-between">
              <span className="h-2 w-12 rounded bg-[#e5e7eb]" />
              <span className="h-2 w-6 rounded bg-[#dbeafe]" />
            </div>
            <div className="space-y-1.5">
              <div className="h-4 rounded border border-[#e5e7eb] bg-white" />
              <div className="h-4 rounded border border-[#e5e7eb] bg-white" />
              <div className="h-4 rounded bg-[#18181b]" />
            </div>
          </div>
          <div className="mt-2.5 space-y-1">
            <div className="h-1.5 w-4/5 rounded bg-[#eceef2]" />
            <div className="h-1.5 w-3/5 rounded bg-[#f1f3f5]" />
          </div>
        </div>

        {/* Lower Left Card peeking cleanly */}
        <div className="rounded-xl border border-[#e6e7ea] bg-[#fafafa] p-3.5">
          <p className="text-[11px] font-medium text-[#27272a]">Build faster with Oryo</p>
          <p className="mt-1 text-[9px] text-[#9ca3af]">
            Zero repeated dead ends across agent sessions.
          </p>
          <div className="mt-2.5 grid grid-cols-2 gap-2">
            <div className="h-12 rounded-lg border border-[#e6e7ea] bg-white" />
            <div className="h-12 rounded-lg border border-[#e6e7ea] bg-white" />
          </div>
        </div>
      </div>

      {/* Right Sub-column inside collage */}
      <div className="space-y-3 pt-4">
        {/* Global nodes / security card */}
        <div className="rounded-xl border border-[#e6e7ea] bg-white p-3.5 shadow-[0_4px_16px_rgba(20,22,28,0.03)]">
          <p className="text-[11px] font-medium text-[#27272a]">Shared everywhere</p>
          <p className="mt-0.5 text-[9px] text-[#9ca3af]">
            One Geniffy space across Kiro, Antigravity &amp; Claude Code.
          </p>
          <div className="relative mt-3 flex h-14 items-center justify-around rounded-lg border border-dashed border-[#e6e7ea] bg-[#fbfcfd] px-2">
            <span className="h-4 w-4 rounded-full border-2 border-white bg-[#9cc2e5] shadow-sm" />
            <span className="h-5 w-5 rounded-full border-2 border-white bg-[#2b8bf2] shadow-sm" />
            <span className="h-4 w-4 rounded-full border-2 border-white bg-[#34d399] shadow-sm" />
          </div>
        </div>

        {/* Minimal Keyboard Card */}
        <div className="rounded-xl border border-[#e6e7ea] bg-white p-3 shadow-[0_4px_16px_rgba(20,22,28,0.03)]">
          <p className="text-[10.5px] font-medium text-[#27272a]">MCP tools ready</p>
          <p className="mt-0.5 text-[8.5px] text-[#9ca3af]">
            Stdio server wired cleanly for every editor.
          </p>
          <div className="mt-2 rounded-lg border border-[#eceef2] bg-[#f8f9fa] p-1.5">
            <div className="space-y-1">
              {KEY_ROWS.map((row, idx) => (
                <div key={idx} className="flex gap-0.5">
                  {row.map((key) => (
                    <span
                      key={key}
                      className="flex h-3.5 flex-1 items-center justify-center rounded-[2px] border border-[#e5e7eb] bg-white text-[6px] text-[#7b7f8a]"
                    >
                      {key}
                    </span>
                  ))}
                </div>
              ))}
            </div>
          </div>
        </div>

        {side === "right" ? (
          <div className="relative h-24 overflow-hidden rounded-xl border border-[#e6e7ea]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={LANDING_ASSETS.nightSky}
              alt=""
              crossOrigin="anonymous"
              className="h-full w-full object-cover opacity-70"
            />
            <div className="absolute inset-0 bg-gradient-to-b from-white/75 via-white/30 to-transparent" />
          </div>
        ) : null}
      </div>
    </div>
  );
}

export function SkillsCtaSection() {
  return (
    <section
      id="skills-download"
      className="px-4 md:px-10"
      style={{
        paddingTop: "clamp(16px, 3vw, 40px)",
        paddingBottom: "clamp(64px, 8vw, 112px)",
      }}
    >
      <div className="relative overflow-hidden rounded-[24px] border border-[#e6e7ea] bg-white shadow-[0_10px_36px_rgba(20,22,28,0.05)]">
        {/* Background Left & Right Mini-UI Showcase Grid */}
        <div className="grid min-h-[380px] grid-cols-1 items-center md:grid-cols-[1fr_minmax(380px,500px)_1fr]">
          <div className="relative h-full overflow-hidden py-5">
            <BackgroundMockupCollage side="left" />
          </div>

          <div className="hidden md:block" />

          <div className="relative h-full overflow-hidden py-5">
            <BackgroundMockupCollage side="right" />
          </div>
        </div>

        {/* Center White Fade Mask */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              "linear-gradient(90deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.92) 24%, rgba(255,255,255,0.99) 50%, rgba(255,255,255,0.92) 76%, rgba(255,255,255,0.08) 100%)",
          }}
        />

        {/* Centered CTA Content */}
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center px-6 text-center">
          <h2
            className="max-w-[460px] font-semibold tracking-[-0.03em] text-[#27272a]"
            style={{
              fontSize: "clamp(30px, 3.3vw, 44px)",
              lineHeight: 1.12,
            }}
          >
            Let&apos;s give your agents infinite memory.
          </h2>

          <div className="mt-7 flex flex-wrap items-center justify-center gap-3.5">
            <a
              href="/SKILL.md"
              download="SKILL.md"
              className="inline-flex h-[46px] items-center justify-center rounded-xl bg-gradient-to-b from-[#3b96ff] to-[#1f78dc] px-6 text-[15px] font-medium text-white shadow-[0_8px_22px_rgba(43,139,242,0.34),inset_0_1px_0_rgba(255,255,255,0.28)] transition-all hover:brightness-105"
            >
              Download skills.md
            </a>

            <a
              href="https://github.com/ayushkumar2601/Oryo#readme"
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-[46px] items-center justify-center rounded-xl border border-[#e6e7ea] bg-white px-6 text-[15px] font-medium text-[#14161c] shadow-[0_2px_10px_rgba(20,22,28,0.06)] transition-colors hover:border-[#cfd4dc] hover:bg-[#fafafa]"
            >
              Read Documentation
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
