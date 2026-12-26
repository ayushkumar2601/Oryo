"use client";

import * as React from "react";
import { ArrowCounterClockwise, Pause, Play, SkipForward } from "@phosphor-icons/react";

import { REPLAY_STEPS } from "./replay-data";

const STATUS_BADGE: Record<string, { label: string; className: string }> = {
  fail: {
    label: "FAILED",
    className: "border-red-500/30 bg-red-500/10 text-red-700",
  },
  warn: {
    label: "REPEATED TRAP",
    className: "border-amber-500/30 bg-amber-500/10 text-amber-800",
  },
  reset: {
    label: "HARD RESET",
    className: "border-slate-400/40 bg-slate-500/10 text-slate-700",
  },
  ok: {
    label: "VERIFIED",
    className: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700",
  },
  proof: {
    label: "0-LLM RETEST",
    className: "border-sky-500/30 bg-sky-500/10 text-sky-700",
  },
};

export function MemoryReplayWidget() {
  const [stepIdx, setStepIdx] = React.useState(0);
  const [playing, setPlaying] = React.useState(false);

  const current = REPLAY_STEPS[stepIdx] ?? REPLAY_STEPS[0]!;
  const isEnd = stepIdx >= REPLAY_STEPS.length - 1;

  React.useEffect(() => {
    if (!playing) return;
    const id = window.setTimeout(() => {
      setStepIdx((prev) => {
        const next = Math.min(prev + 1, REPLAY_STEPS.length - 1);
        if (next >= REPLAY_STEPS.length - 1) {
          setPlaying(false);
        }
        return next;
      });
    }, 1500);
    return () => window.clearTimeout(id);
  }, [playing, stepIdx]);

  function handlePlayPause() {
    if (isEnd) {
      setStepIdx(0);
      setPlaying(true);
      return;
    }
    setPlaying((prev) => !prev);
  }

  function handleStep() {
    setPlaying(false);
    setStepIdx((prev) => (prev + 1) % REPLAY_STEPS.length);
  }

  function handleReset() {
    setPlaying(false);
    setStepIdx(0);
  }

  const offBadge = STATUS_BADGE[current.withoutOryo.status] ?? STATUS_BADGE.fail!;
  const onBadge = STATUS_BADGE[current.withOryo.status] ?? STATUS_BADGE.ok!;

  return (
    <section
      id="memory-replay"
      aria-label="Before and after shared memory replay"
      className="mx-auto w-full max-w-[1200px] px-4 py-14 md:px-6"
    >
      <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#2b8bf2]">
            Interactive Proof Replay
          </p>
          <h2
            className="ht-serif mt-2 text-[#14161c]"
            style={{ fontSize: "clamp(28px, 3.2vw, 44px)", lineHeight: 1.06, letterSpacing: "-0.03em" }}
          >
            Watch the handoff. Skip every dead end.
          </h2>
          <p className="mt-2 max-w-[600px] text-[14.5px] leading-[1.5] text-[#555a66]">
            Replay the exact <code className="rounded bg-black/[0.05] px-1.5 py-0.5 font-mono text-[12.5px]">oryo-demo-app</code> workflow: Kiro hits a bug, working tree resets, and Antigravity continues with or without shared memory.
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handlePlayPause}
            aria-label={playing ? "Pause replay" : isEnd ? "Replay timeline" : "Play replay"}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#14161c] px-4 py-2 text-[13px] font-medium text-white transition hover:bg-[#272b36]"
          >
            {playing ? <Pause className="h-3.5 w-3.5" weight="fill" /> : <Play className="h-3.5 w-3.5" weight="fill" />}
            {playing ? "Pause" : isEnd ? "Replay" : "Play"}
          </button>
          <button
            type="button"
            onClick={handleStep}
            aria-label="Step forward"
            className="inline-flex items-center gap-1.5 rounded-full border border-black/15 bg-white px-3.5 py-2 text-[13px] font-medium text-[#14161c] transition hover:bg-black/[0.04]"
          >
            <SkipForward className="h-3.5 w-3.5" weight="bold" />
            Step
          </button>
          <button
            type="button"
            onClick={handleReset}
            aria-label="Reset replay"
            className="inline-flex items-center gap-1.5 rounded-full border border-black/15 bg-white px-3.5 py-2 text-[13px] font-medium text-[#555a66] transition hover:bg-black/[0.04]"
          >
            <ArrowCounterClockwise className="h-3.5 w-3.5" weight="bold" />
            Reset
          </button>
        </div>
      </div>

      {/* Step selector scrubber */}
      <div className="mb-5 grid grid-cols-5 gap-2" role="tablist" aria-label="Replay timeline steps">
        {REPLAY_STEPS.map((s, idx) => {
          const active = idx === stepIdx;
          const reached = idx <= stepIdx;
          return (
            <button
              key={s.step}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => {
                setPlaying(false);
                setStepIdx(idx);
              }}
              className={`rounded-xl border px-2.5 py-2 text-left transition ${
                active
                  ? "border-[#2b8bf2] bg-[#2b8bf2]/10 text-[#14161c]"
                  : reached
                    ? "border-black/15 bg-white text-[#14161c]"
                    : "border-black/10 bg-black/[0.02] text-[#7b7f8a]"
              }`}
            >
              <span className="block font-mono text-[10px] uppercase tracking-[0.08em]">
                Step {s.step}
              </span>
              <span className="mt-0.5 block truncate text-[12px] font-medium">{s.phase}</span>
            </button>
          );
        })}
      </div>

      {/* Dual tracks */}
      <div className="grid gap-4 md:grid-cols-2">
        {/* Without Oryo */}
        <div className="rounded-2xl border border-black/10 bg-[#fafaf9] p-5">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.1em] text-[#7b7f8a]">
              Without Oryo · Cold Start
            </span>
            <span className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${offBadge.className}`}>
              {offBadge.label}
            </span>
          </div>
          <p className="mt-3 text-[16px] font-semibold text-[#14161c]">
            {current.withoutOryo.agent}: {current.withoutOryo.label}
          </p>
          <p className="mt-1.5 min-h-[42px] text-[13.5px] leading-[1.5] text-[#555a66]">
            {current.withoutOryo.detail}
          </p>
          <div className="mt-5 grid grid-cols-3 gap-2 border-t border-black/10 pt-3.5 font-mono">
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">Dead Ends</span>
              <span data-testid="off-dead-ends" className="text-[18px] font-semibold text-red-600">
                {current.withoutOryo.deadEndsTotal}
              </span>
            </div>
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">Attempts</span>
              <span className="text-[18px] font-semibold text-[#14161c]">
                {current.withoutOryo.attemptsTotal}
              </span>
            </div>
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">LLM Calls</span>
              <span className="text-[18px] font-semibold text-[#14161c]">
                {current.withoutOryo.llmCallsTotal}
              </span>
            </div>
          </div>
        </div>

        {/* With Oryo */}
        <div className="rounded-2xl border border-[#2b8bf2]/30 bg-white p-5 shadow-[0_8px_30px_rgba(43,139,242,0.08)]">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.1em] text-[#2b8bf2]">
              With Oryo · Shared Memory
            </span>
            <span className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${onBadge.className}`}>
              {onBadge.label}
            </span>
          </div>
          <p className="mt-3 text-[16px] font-semibold text-[#14161c]">
            {current.withOryo.agent}: {current.withOryo.label}
          </p>
          <p className="mt-1.5 min-h-[42px] text-[13.5px] leading-[1.5] text-[#555a66]">
            {current.withOryo.detail}
          </p>
          <div className="mt-5 grid grid-cols-3 gap-2 border-t border-black/10 pt-3.5 font-mono">
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">Dead Ends</span>
              <span data-testid="on-dead-ends" className="text-[18px] font-semibold text-emerald-600">
                {current.withOryo.deadEndsTotal}
              </span>
            </div>
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">Attempts</span>
              <span className="text-[18px] font-semibold text-[#14161c]">
                {current.withOryo.attemptsTotal}
              </span>
            </div>
            <div>
              <span className="block text-[10px] uppercase text-[#7b7f8a]">LLM Calls</span>
              <span className="text-[18px] font-semibold text-[#14161c]">
                {current.withOryo.llmCallsTotal}
              </span>
            </div>
          </div>
        </div>
      </div>

      <p className="mt-3 text-[12px] text-[#7b7f8a]">
        Controlled repo benchmark (<code className="font-mono">demo/synthetic_pool_app</code>, n=3 vs n=3): repeated dead-end failures fell from <strong>3/3</strong> (Memory OFF) to <strong>0/3</strong> (Memory ON) with <strong>18.0</strong> relevant findings recalled per trial.
      </p>
    </section>
  );
}
