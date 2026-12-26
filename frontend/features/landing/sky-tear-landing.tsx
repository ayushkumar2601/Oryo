"use client";

import * as React from "react";
import Link from "next/link";

import { OryoLogo } from "@/components/oryo-logo";
import { InstallTerminalSection } from "./apple-terminal";
import { MemoryReplayWidget } from "./memory-replay-widget";
import { SkillsCtaSection } from "./skills-cta-section";
import {
  AntigravityMark,
  ClaudeMark,
  CodexMark,
  KiroMark,
  WordmarkCell,
} from "./brand-wordmarks";
import "./landing.css";
import {
  AGENT_BADGES,
  FEATURE_TABS,
  LANDING_ASSETS,
  LOGO_MARKS,
  WEEKDAYS,
} from "./landing-data";
import { TearShaderCanvas } from "./tear-shader-canvas";

function FeatureLineIcon({ index }: { index: number }) {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
      {index === 0 ? (
        <path d="M2 13L6.5 8.5L10 11.5L16 4.5M16 4.5H12M16 4.5V8.5" stroke="#2b8bf2" strokeWidth="1.6" />
      ) : index === 1 ? (
        <path d="M3 5H15M3 9H12M3 13H9" stroke="#2b8bf2" strokeWidth="1.6" />
      ) : index === 2 ? (
        <path d="M3 15V9M9 15V5M15 15V3" stroke="#2b8bf2" strokeWidth="1.6" />
      ) : (
        <path d="M4 4H14V14H4V4ZM7.5 7.5H10.5V10.5H7.5V7.5Z" stroke="#2b8bf2" strokeWidth="1.5" />
      )}
    </svg>
  );
}

export function SkyTearLanding() {
  const [hintHidden, setHintHidden] = React.useState(false);
  const [menuOpen, setMenuOpen] = React.useState(false);
  const [activeTabIdx, setActiveTabIdx] = React.useState(0);
  const [displayTabIdx, setDisplayTabIdx] = React.useState(0);
  const [isSwapping, setIsSwapping] = React.useState(false);
  const [autoPaused, setAutoPaused] = React.useState(false);
  const [autoStopped, setAutoStopped] = React.useState(false);
  const [featuresVisible, setFeaturesVisible] = React.useState(false);
  const [cardMotion, setCardMotion] = React.useState({
    imgX: 0,
    imgY: 0,
    glassX: 0,
    glassY: 0,
    rotX: 0,
    rotY: 0,
  });

  const featuresSectionRef = React.useRef<HTMLElement | null>(null);

  const selectTab = React.useCallback(
    (idx: number, manual: boolean) => {
      if (manual) setAutoStopped(true);
      if (idx === activeTabIdx) return;
      setActiveTabIdx(idx);
      setIsSwapping(true);
      window.setTimeout(() => {
        setDisplayTabIdx(idx);
        setIsSwapping(false);
      }, 220);
    },
    [activeTabIdx]
  );

  React.useEffect(() => {
    if (autoStopped || autoPaused) return;
    const id = window.setTimeout(() => {
      selectTab((activeTabIdx + 1) % FEATURE_TABS.length, false);
    }, 4200);
    return () => window.clearTimeout(id);
  }, [activeTabIdx, autoPaused, autoStopped, selectTab]);

  React.useEffect(() => {
    const el = featuresSectionRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setFeaturesVisible(true);
          obs.disconnect();
        }
      },
      { threshold: 0.14 }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  const handleImageCardMove = React.useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
    const ny = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    setCardMotion({
      imgX: -nx * 10,
      imgY: -ny * 10,
      glassX: nx * 14,
      glassY: ny * 14,
      rotY: nx * 4,
      rotX: -ny * 4,
    });
  }, []);

  const resetImageCardMove = React.useCallback(() => {
    setCardMotion({ imgX: 0, imgY: 0, glassX: 0, glassY: 0, rotX: 0, rotY: 0 });
  }, []);

  const currentTab = FEATURE_TABS[displayTabIdx] ?? FEATURE_TABS[0]!;

  return (
    <div id="top" className="ht-backdrop">
      <div className="ht-sheet">
        {/* Hero */}
        <section className="w-full">
          <TearShaderCanvas
            mode="hero"
            topTextureUrl={LANDING_ASSETS.skyFull}
            underTextureUrl={LANDING_ASSETS.painting}
            handTextureUrl={LANDING_ASSETS.hand}
            placeholderUrl={LANDING_ASSETS.skyPlaceholder}
            onFirstInteract={() => setHintHidden(true)}
            className="ht-hero"
          >
            <nav className="ht-nav" aria-label="Primary navigation">
              <div className="ht-brand-box">
                <a href="#top" className="ht-brand-link">
                  <OryoLogo size={33} />
                  <span className="ht-brand-word">Oryo</span>
                </a>
                <button
                  type="button"
                  aria-label="Toggle navigation menu"
                  aria-expanded={menuOpen}
                  onClick={() => setMenuOpen((o) => !o)}
                  className="ht-menu-btn"
                >
                  <span className="ht-menu-line ht-menu-line-top" />
                  <span className="ht-menu-line ht-menu-line-bot" />
                </button>
              </div>

              <div className="ht-nav-right">
                <Link href="/docs" className="ht-signin-link">
                  Docs
                </Link>
                <a
                  href="https://github.com/ayushkumar2601/Oryo"
                  target="_blank"
                  rel="noreferrer"
                  className="ht-signin-link"
                >
                  GitHub
                </a>
                <Link href="/login" className="ht-signin-link">
                  Sign in
                </Link>
                <a
                  href="#install-terminal"
                  className="ht-cta-blue ht-sharp"
                >
                  Install Guide
                </a>
              </div>
            </nav>

            {menuOpen ? (
              <div
                className="ht-sharp absolute top-[74px] left-[14px] z-20 flex w-[min(344px,56vw)] flex-col border border-[#e6e7ea] bg-white p-4 shadow-lg"
                role="menu"
              >
                <a
                  href="#features"
                  onClick={() => {
                    selectTab(0, true);
                    setMenuOpen(false);
                  }}
                  className="py-2 text-sm font-medium text-[#14161c] hover:text-[#2b8bf2]"
                >
                  Workflow &amp; Tabs
                </a>
                <a
                  href="#handoff-band"
                  onClick={() => setMenuOpen(false)}
                  className="py-2 text-sm font-medium text-[#14161c] hover:text-[#2b8bf2]"
                >
                  Cross-Agent Handoff
                </a>
                <a
                  href="#install-terminal"
                  onClick={() => setMenuOpen(false)}
                  className="py-2 text-sm font-medium text-[#14161c] hover:text-[#2b8bf2]"
                >
                  CLI, MCP &amp; SKILL.md
                </a>
                <Link
                  href="/docs"
                  onClick={() => setMenuOpen(false)}
                  className="py-2 text-sm font-medium text-[#14161c] hover:text-[#2b8bf2]"
                >
                  Docs
                </Link>
                <Link
                  href="/login"
                  onClick={() => setMenuOpen(false)}
                  className="py-2 text-sm font-medium text-[#14161c] hover:text-[#2b8bf2]"
                >
                  Sign in
                </Link>
                <a
                  href="https://github.com/ayushkumar2601/Oryo"
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => setMenuOpen(false)}
                  className="border-t border-[#e6e7ea] pt-2 text-sm font-medium text-[#2b8bf2]"
                >
                  GitHub Repository
                </a>
              </div>
            ) : null}

            <div className={`ht-hint ${hintHidden ? "ht-hint-hidden" : ""}`}>
              Move to tear the sky
            </div>

            <a
              href="https://youtu.be/wI4nxGEnOBI"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Watch demo on YouTube"
              className="ht-demo-card"
            >
              <div className="ht-demo-thumb">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/landingss/l4.png" alt="Watch Oryo demo preview" />
                <span className="ht-demo-play" aria-hidden="true">
                  <svg
                    width="13"
                    height="14"
                    viewBox="0 0 13 14"
                    fill="none"
                    style={{ marginLeft: 1.5 }}
                  >
                    <path d="M1.5 1.2L11.5 7L1.5 12.8V1.2Z" fill="currentColor" />
                  </svg>
                </span>
              </div>
              <div className="ht-demo-meta">
                <div className="ht-demo-title">Watch demo</div>
                <div className="ht-demo-sub">03:30 · YouTube</div>
              </div>
            </a>
          </TearShaderCanvas>
        </section>

        {/* Intro and ecosystem strip */}
        <section className="pt-16 pb-4">
          <div className="mx-auto flex max-w-[1160px] items-center justify-center gap-4 px-4">
            <div className="h-px flex-1 bg-gradient-to-r from-transparent to-[#e6e7ea]" />
            <div className="flex items-center gap-3">
              <div className="flex items-center -space-x-1.5">
                {AGENT_BADGES.map((badge) => (
                  <span
                    key={badge.id}
                    title={badge.label}
                    aria-label={badge.label}
                    className="ht-avatar"
                    style={{ animationDelay: `${badge.delayMs}ms` }}
                  >
                    {badge.id === "claude" ? (
                      <ClaudeMark style={{ width: 13, height: 13 }} />
                    ) : badge.id === "kiro" ? (
                      <KiroMark style={{ width: 14, height: 14 }} />
                    ) : badge.id === "antigravity" ? (
                      <AntigravityMark style={{ width: 13, height: 13 }} />
                    ) : (
                      <CodexMark style={{ width: 13, height: 13 }} />
                    )}
                  </span>
                ))}
              </div>
              <span className="h-4 w-px bg-[#e6e7ea]" aria-hidden="true" />
              <span className="text-[17px] text-[#7b7f8a]">
                One shared memory across Claude Code, Kiro, Antigravity &amp; Codex
              </span>
            </div>
            <div className="h-px flex-1 bg-gradient-to-l from-transparent to-[#e6e7ea]" />
          </div>

          <h1
            className="ht-serif mx-auto mt-10 px-4 text-center text-[#14161c]"
            style={{
              fontSize: "clamp(40px, 4.7vw, 68px)",
              lineHeight: 0.96,
              letterSpacing: "-0.045em",
            }}
          >
            <span className="ht-line-mask">
              <span className="ht-line-inner">Shared Memory</span>
            </span>
            <span className="ht-line-mask">
              <span className="ht-line-inner ht-line-inner-delay">for Coding Agents</span>
            </span>
          </h1>

          {/* Stack / Agent Strip */}
          <div className="ht-marquee-wrap mt-14 overflow-hidden border-y border-[#e6e7ea]">
            <div className="ht-marquee-track">
              {[0, 1, 2].map((copy) =>
                LOGO_MARKS.map((mark) => (
                  <div key={`${copy}-${mark}`} className="ht-logo-cell">
                    <WordmarkCell name={mark} />
                  </div>
                ))
              )}
            </div>
          </div>
        </section>

        {/* Features: Install -> Recall -> Record -> Handoff */}
        <section
          id="features"
          ref={featuresSectionRef}
          className="px-4 md:px-10"
          style={{
            paddingTop: "clamp(70px, 10.4vw, 150px)",
            paddingBottom: "clamp(70px, 8vw, 120px)",
          }}
        >
          <div className="ht-features-grid grid grid-cols-1 items-stretch gap-12 lg:grid-cols-[1fr_43.5%]">
            <div className="flex flex-col justify-between">
              <div>
                <div
                  onMouseEnter={() => setAutoPaused(true)}
                  onMouseLeave={() => setAutoPaused(false)}
                  className={`ht-reveal relative grid h-[52px] w-full max-w-[580px] grid-cols-4 bg-[#2b8bf2] p-[6px] ${featuresVisible ? "ht-reveal-visible" : ""
                    }`}
                >
                  <div
                    aria-hidden="true"
                    className="pointer-events-none absolute top-[6px] bottom-[6px] left-[6px] bg-white transition-transform duration-[550ms]"
                    style={{
                      width: "calc((100% - 12px) / 4)",
                      transform: `translateX(${activeTabIdx * 100}%)`,
                      transitionTimingFunction: "cubic-bezier(0.2, 0.8, 0.2, 1)",
                    }}
                  />
                  {FEATURE_TABS.map((tab, idx) => {
                    const isActive = idx === activeTabIdx;
                    return (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => selectTab(idx, true)}
                        className={`relative z-10 flex cursor-pointer items-center justify-center text-[14px] font-medium transition-colors duration-300 ${isActive ? "text-[#14161c]" : "text-white"
                          }`}
                      >
                        {tab.label}
                        {isActive && !autoStopped ? (
                          <span
                            key={`prog-${activeTabIdx}`}
                            className={`ht-tab-progress absolute right-3 bottom-[3px] left-3 h-[2px] bg-[#2b8bf2] ${autoPaused ? "ht-tab-progress-paused" : ""
                              }`}
                          />
                        ) : null}
                      </button>
                    );
                  })}
                </div>

                <div
                  className={`ht-reveal mt-10 ${featuresVisible ? "ht-reveal-visible" : ""}`}
                  style={{ transitionDelay: "70ms" }}
                >
                  <div className={`ht-tab-copy ${isSwapping ? "ht-tab-copy-swapping" : ""}`}>
                    <h2
                      className="ht-serif max-w-[8.7em] text-[#14161c]"
                      style={{
                        fontSize: "clamp(34px, 3.75vw, 54px)",
                        lineHeight: 1.02,
                        letterSpacing: "-0.03em",
                      }}
                    >
                      {currentTab.heading}
                    </h2>
                    <p className="mt-5 max-w-[27.5em] text-[17.5px] leading-[1.48] text-[#7b7f8a]">
                      {currentTab.paragraph}
                    </p>
                  </div>
                </div>
              </div>

              <div
                className={`ht-reveal ht-feature-items-grid mt-12 grid max-w-[560px] grid-cols-2 gap-x-8 gap-y-7 pt-6 ${featuresVisible ? "ht-reveal-visible" : ""
                  }`}
                style={{ transitionDelay: "140ms" }}
              >
                {currentTab.items.map((item, idx) => (
                  <div
                    key={item.label}
                    className={`ht-tab-copy min-w-0 space-y-1.5 break-words ${isSwapping ? "ht-tab-copy-swapping" : ""}`}
                  >
                    <FeatureLineIcon index={idx} />
                    <p className="break-words text-[16.5px] font-medium text-[#14161c]">
                      {item.label}
                    </p>
                    <p className="text-[14px] text-[#7b7f8a]">{item.description}</p>
                  </div>
                ))}
              </div>
            </div>

            <div
              className={`ht-reveal relative overflow-hidden ${featuresVisible ? "ht-reveal-visible" : ""
                }`}
              style={{
                minHeight: "clamp(340px, 37.5vw, 540px)",
                transitionDelay: "210ms",
                perspective: "900px",
              }}
              onPointerMove={handleImageCardMove}
              onPointerLeave={resetImageCardMove}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={LANDING_ASSETS.statues}
                alt="Classical sandstone statues against cumulus clouds"
                crossOrigin="anonymous"
                className="pointer-events-none absolute -inset-3 h-[calc(100%+24px)] w-[calc(100%+24px)] max-w-none object-cover transition-transform duration-300"
                style={{
                  transform: `translate3d(${cardMotion.imgX}px, ${cardMotion.imgY}px, 0) scale(1.04)`,
                  transitionTimingFunction: "cubic-bezier(0.2, 0.8, 0.2, 1)",
                }}
              />

              <div
                className="ht-glass-wrap ht-glass-panel absolute top-6 right-6 z-10 w-[54%] max-w-[340px] transition-transform duration-200"
                style={{
                  transform: `translate3d(${cardMotion.glassX}px, ${cardMotion.glassY}px, 0) rotateX(${cardMotion.rotX}deg) rotateY(${cardMotion.rotY}deg)`,
                  transitionTimingFunction: "cubic-bezier(0.2, 0.8, 0.2, 1)",
                }}
              >
                <div className="relative bg-white p-4">
                  <div
                    className="pointer-events-none absolute right-4 left-4 z-10 flex items-center"
                    style={{ bottom: `calc(28px + ${currentTab.dashedHeightPercent * 1.15}px)` }}
                  >
                    <span className="ht-sharp bg-[#2b8bf2] px-2 py-0.5 text-[11px] font-medium text-white">
                      {currentTab.chartTag}
                    </span>
                    <div className="ml-1.5 h-px flex-1 border-t border-dashed border-white shadow-[0_0_0_1px_rgba(20,22,28,0.12)]" />
                  </div>

                  <div className="grid h-[126px] grid-cols-7 items-end gap-2 pt-3">
                    {currentTab.bars.map((pct, i) => {
                      const isHi = i === currentTab.highlightIndex;
                      return (
                        <div key={WEEKDAYS[i] ?? i} className="relative flex h-full items-end justify-center">
                          <div
                            className="ht-chart-bar relative flex w-full flex-col items-center pt-2"
                            style={{
                              height: `${pct}%`,
                              backgroundColor: isHi ? "#2b8bf2" : "#eceef2",
                              transitionDelay: `${i * 45}ms`,
                            }}
                          >
                            {isHi ? (
                              <>
                                <span className="h-1.5 w-1.5 rounded-full bg-white" />
                                <span className="mt-1 h-2.5 w-[1.5px] bg-white/90" />
                              </>
                            ) : null}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  <div className="mt-2 grid grid-cols-7 gap-2 text-center text-[11px] text-[#7b7f8a]">
                    {WEEKDAYS.map((day, i) => (
                      <span
                        key={day}
                        className={
                          i === currentTab.highlightIndex ? "font-semibold text-[#14161c]" : ""
                        }
                      >
                        {day}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Before vs After Replay */}
        <MemoryReplayWidget />

        {/* Terminal & MCP Setup */}
        <InstallTerminalSection />

        {/* Skills.md Download CTA */}
        <SkillsCtaSection />

        {/* Night Split Band (right above footer) */}
        <section id="handoff-band" className="w-full">
          <TearShaderCanvas
            mode="night"
            topTextureUrl={LANDING_ASSETS.skyFull}
            underTextureUrl={LANDING_ASSETS.nightSky}
            placeholderUrl={LANDING_ASSETS.skyPlaceholder}
            className="relative w-full cursor-crosshair select-none overflow-hidden"
          >
            <div
              className="relative z-10 flex w-full flex-col justify-between p-6 md:p-10"
              style={{ height: "clamp(300px, 31vw, 460px)" }}
            >
              <h2
                className="ht-serif text-white"
                style={{
                  fontSize: "clamp(36px, 4.4vw, 64px)",
                  lineHeight: 1.02,
                  letterSpacing: "-0.035em",
                }}
              >
                <span className="ht-line-mask">
                  <span className="ht-line-inner">Stop Re-Explaining</span>
                </span>
                <span className="ht-line-mask">
                  <span className="ht-line-inner ht-line-inner-delay">Your Codebase</span>
                </span>
              </h2>

              <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
                <p className="max-w-[360px] text-[15.5px] leading-[1.45] text-white">
                  Save findings in Kiro, switch tools without losing state, and continue cleanly in Antigravity — backed by Geniffy.
                </p>
                <a href="#install-terminal" className="ht-cta-white">
                  Install &amp; Setup
                </a>
              </div>
            </div>
          </TearShaderCanvas>
        </section>

        {/* Footer */}
        <footer className="flex flex-wrap items-center justify-between gap-2 px-4 py-5 text-[13.5px] text-[#7b7f8a]">
          <span>© 2026 Oryo · Shared Memory Infrastructure (PS-05)</span>
          <div className="flex items-center gap-3">
            <a
              href="#features"
              onClick={() => selectTab(0, true)}
              className="hover:text-[#14161c]"
            >
              Workflow
            </a>
            <span>·</span>
            <a href="#install-terminal" className="hover:text-[#14161c]">
              Terminal Setup
            </a>
            <span>·</span>
            <Link href="/docs" className="hover:text-[#14161c]">
              Docs
            </Link>
            <span>·</span>
            <a
              href="https://github.com/ayushkumar2601/Oryo"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#14161c]"
            >
              GitHub
            </a>
          </div>
        </footer>
      </div>
    </div>
  );
}
