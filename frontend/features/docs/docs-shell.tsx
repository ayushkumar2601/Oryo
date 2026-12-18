"use client";

import * as React from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CaretRight,
  Check,
  ClockCounterClockwise,
  Copy,
  Desktop,
  FileCode,
  GitBranch,
  Key,
  List,
  MagnifyingGlass,
  Moon,
  PlugsConnected,
  RocketLaunch,
  ShieldCheck,
  Stack,
  Sun,
  TerminalWindow,
  Wrench,
  X,
} from "@phosphor-icons/react";

import { OryoLogo } from "@/components/oryo-logo";
import {
  DOC_GROUPS,
  DOC_PAGES,
  TOP_TABS,
  pageToMarkdown,
  type DocBlock,
  type DocPage,
  type DocTabId,
} from "./docs-data";

const DOCS_THEMES = {
  dark: {
    shell: "bg-[#090a0d] text-[#f3f4f6]",
    header: "border-[#181b22] bg-[#090a0d]/95",
    subBorder: "border-[#14171e]",
    border: "border-[#181b22]",
    sidebarBg: "bg-[#090a0d]",
    heading: "text-white",
    subheading: "text-[#e5e7eb]",
    body: "text-[#a1a8b4]",
    muted: "text-[#8b919d]",
    activeNav: "bg-[#171a22] font-medium text-white",
    inactiveNav: "text-[#8b919d] hover:bg-[#111319] hover:text-[#e5e7eb]",
    controlBtn:
      "border-[#222631] bg-[#111319] text-[#d1d5db] hover:border-[#2b8bf2] hover:text-white",
    searchBtn:
      "border-[#1f232c] bg-[#101218] text-[#7c8391] hover:border-[#2e3442] hover:text-[#cbd5e1]",
    kbd: "border-[#262b36] bg-[#161922] text-[#8b919d]",
    card: "border-[#1d212a] bg-[#0e1015] hover:border-[#2b8bf2]",
    codeWrap: "border-[#1e222b] bg-[#0e1015]",
    codeHead: "border-[#1b1f27] bg-[#13161d]",
    codeText: "text-[#e5e7eb]",
    tableBorder: "border-[#1d212a]",
    tableHead: "bg-[#12151c] text-[#d1d5db]",
    tableBody: "divide-[#171a22] bg-[#0b0d12]",
    tableCell0: "text-white",
    tableCell: "text-[#9ca3af]",
    calloutInfo: "border-[#1d4ed8]/40 bg-[#172554]/25",
    calloutWarn: "border-[#7f1d1d]/60 bg-[#450a0a]/25",
    calloutText: "text-[#cbd5e1]",
    tocTrack: "border-[#1c2029]",
    tocActive: "font-medium text-white",
    tocIdle: "text-[#8b919d] hover:text-[#d1d5db]",
    modalOverlay: "bg-black/70",
    modalBox: "border-[#242936] bg-[#0f1218]",
    modalBorder: "border-[#1d212a]",
    modalHover: "hover:bg-[#171b24]",
    gridLine: "rgba(255,255,255,0.04)",
    badgeTag: "border-[#222631] bg-[#12151c] text-[#8b919d]",
    kicker: "text-[#38bdf8]",
  },
  light: {
    shell: "bg-white text-[#14161c]",
    header: "border-[#e6e7ea] bg-white/95",
    subBorder: "border-[#eceef2]",
    border: "border-[#e6e7ea]",
    sidebarBg: "bg-white",
    heading: "text-[#14161c]",
    subheading: "text-[#1f2937]",
    body: "text-[#4b5563]",
    muted: "text-[#6b7280]",
    activeNav: "bg-[#eff6ff] font-medium text-[#14161c]",
    inactiveNav: "text-[#6b7280] hover:bg-[#f4f5f7] hover:text-[#14161c]",
    controlBtn:
      "border-[#e6e7ea] bg-[#fafafa] text-[#14161c] hover:border-[#2b8bf2] hover:text-[#2b8bf2]",
    searchBtn:
      "border-[#e6e7ea] bg-[#f8f9fa] text-[#6b7280] hover:border-[#cfd4dc] hover:text-[#14161c]",
    kbd: "border-[#e5e7eb] bg-white text-[#6b7280]",
    card: "border-[#e6e7ea] bg-[#fafafa] hover:border-[#2b8bf2]",
    codeWrap: "border-[#e6e7ea] bg-[#f8f9fb]",
    codeHead: "border-[#e6e7ea] bg-[#f1f3f5]",
    codeText: "text-[#14161c]",
    tableBorder: "border-[#e6e7ea]",
    tableHead: "bg-[#f4f5f7] text-[#14161c]",
    tableBody: "divide-[#eceef2] bg-white",
    tableCell0: "text-[#14161c]",
    tableCell: "text-[#4b5563]",
    calloutInfo: "border-[#93c5fd] bg-[#eff6ff]",
    calloutWarn: "border-[#fca5a5] bg-[#fef2f2]",
    calloutText: "text-[#374151]",
    tocTrack: "border-[#e6e7ea]",
    tocActive: "font-medium text-[#14161c]",
    tocIdle: "text-[#6b7280] hover:text-[#14161c]",
    modalOverlay: "bg-[#14161c]/40",
    modalBox: "border-[#e6e7ea] bg-white",
    modalBorder: "border-[#e6e7ea]",
    modalHover: "hover:bg-[#f4f5f7]",
    gridLine: "rgba(20,22,28,0.04)",
    badgeTag: "border-[#e6e7ea] bg-[#f4f5f7] text-[#6b7280]",
    kicker: "text-[#2b8bf2]",
  },
} as const;

type ThemeTokens = (typeof DOCS_THEMES)["dark"] | (typeof DOCS_THEMES)["light"];

function PageGlyph({ name }: { name: DocPage["iconName"] }) {
  const props = { size: 15, className: "shrink-0" };
  switch (name) {
    case "book":
      return <BookOpen {...props} />;
    case "rocket":
      return <RocketLaunch {...props} />;
    case "laptop":
      return <Desktop {...props} />;
    case "git":
      return <GitBranch {...props} />;
    case "key":
      return <Key {...props} />;
    case "file":
      return <FileCode {...props} />;
    case "shield":
      return <ShieldCheck {...props} />;
    case "wrench":
      return <Wrench {...props} />;
    case "terminal":
      return <TerminalWindow {...props} />;
    case "stack":
      return <Stack {...props} />;
    case "clock":
      return <ClockCounterClockwise {...props} />;
  }
}

function TabGlyph({ id }: { id: DocTabId }) {
  const props = { size: 15, className: "shrink-0" };
  switch (id) {
    case "documentation":
      return <BookOpen {...props} />;
    case "mcp":
      return <PlugsConnected {...props} />;
    case "cli":
      return <TerminalWindow {...props} />;
    case "changelog":
      return <ClockCounterClockwise {...props} />;
  }
}

function CodeBlock({
  title,
  lang,
  code,
  theme,
}: {
  title?: string;
  lang: string;
  code: string;
  theme: ThemeTokens;
}) {
  const [copied, setCopied] = React.useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      // Ignore clipboard permission errors in restricted contexts.
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  };

  return (
    <div className={`my-4 overflow-hidden rounded-lg border ${theme.codeWrap}`}>
      <div
        className={`flex items-center justify-between border-b px-3.5 py-2 ${theme.codeHead}`}
      >
        <span className={`font-mono text-[11.5px] ${theme.muted}`}>{title ?? lang}</span>
        <button
          type="button"
          onClick={handleCopy}
          className={`inline-flex cursor-pointer items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium transition-colors ${theme.controlBtn}`}
        >
          {copied ? (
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
      <pre className={`overflow-x-auto p-4 font-mono text-[13px] leading-[1.65] ${theme.codeText}`}>
        <code>{code}</code>
      </pre>
    </div>
  );
}

function BlockRenderer({ block, theme }: { block: DocBlock; theme: ThemeTokens }) {
  if (block.kind === "p") {
    return <p className={`mt-3.5 text-[15.5px] leading-[1.7] ${theme.body}`}>{block.text}</p>;
  }

  if (block.kind === "ul") {
    return (
      <ul
        className={`mt-3.5 list-disc space-y-2.5 pl-5 text-[15.5px] leading-[1.65] marker:text-[#2b8bf2] ${theme.body}`}
      >
        {block.items.map((item, idx) => (
          <li key={idx}>
            {item.lead ? <strong className={`font-medium ${theme.heading}`}>{item.lead} </strong> : null}
            <span>{item.text}</span>
          </li>
        ))}
      </ul>
    );
  }

  if (block.kind === "code") {
    return <CodeBlock title={block.title} lang={block.lang} code={block.code} theme={theme} />;
  }

  if (block.kind === "callout") {
    const toneClass = block.tone === "warn" ? theme.calloutWarn : theme.calloutInfo;
    return (
      <div className={`my-5 rounded-lg border p-4 ${toneClass}`}>
        <p className={`text-[13.5px] font-semibold ${theme.heading}`}>{block.title}</p>
        <p className={`mt-1 text-[13.5px] leading-[1.6] ${theme.calloutText}`}>{block.text}</p>
      </div>
    );
  }

  return (
    <div className={`my-4 overflow-x-auto rounded-lg border ${theme.tableBorder}`}>
      <table className="w-full border-collapse text-left text-[13.5px]">
        <thead className={theme.tableHead}>
          <tr>
            {block.headers.map((header) => (
              <th
                key={header}
                className={`border-b px-3.5 py-2.5 font-medium ${theme.tableBorder}`}
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className={`divide-y ${theme.tableBody}`}>
          {block.rows.map((row, rowIdx) => (
            <tr key={rowIdx}>
              {row.map((cell, cellIdx) => (
                <td
                  key={cellIdx}
                  className={`px-3.5 py-2.5 align-top ${
                    cellIdx === 0 ? `font-mono text-[12.5px] ${theme.tableCell0}` : theme.tableCell
                  }`}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function DocsShell() {
  const [isLight, setIsLight] = React.useState(false);
  const [activeSlug, setActiveSlug] = React.useState<string>("introduction");
  const [activeHeading, setActiveHeading] = React.useState<string>("");
  const [pageCopied, setPageCopied] = React.useState(false);
  const [searchOpen, setSearchOpen] = React.useState(false);
  const [searchQuery, setSearchQuery] = React.useState("");
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);

  const isManualScrollingRef = React.useRef<boolean>(false);
  const manualLockTimerRef = React.useRef<number | null>(null);
  const tocLinkRefs = React.useRef<Record<string, HTMLAnchorElement | null>>({});
  const tocIndicatorRef = React.useRef<HTMLSpanElement | null>(null);

  const lockScrollspyBriefly = React.useCallback(() => {
    isManualScrollingRef.current = true;
    if (manualLockTimerRef.current !== null) {
      window.clearTimeout(manualLockTimerRef.current);
    }
    manualLockTimerRef.current = window.setTimeout(() => {
      isManualScrollingRef.current = false;
    }, 700);
  }, []);

  const theme = isLight ? DOCS_THEMES.light : DOCS_THEMES.dark;

  const currentIdx = Math.max(
    0,
    DOC_PAGES.findIndex((p) => p.slug === activeSlug)
  );
  const currentPage = DOC_PAGES[currentIdx] ?? DOC_PAGES[0]!;
  const prevPage = currentIdx > 0 ? DOC_PAGES[currentIdx - 1] : null;
  const nextPage = currentIdx < DOC_PAGES.length - 1 ? DOC_PAGES[currentIdx + 1] : null;

  const resolvedHeading = activeHeading || (currentPage.sections[0]?.id ?? "");

  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setSearchOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  // Live scrollspy updating the active heading in "On this page" while scrolling.
  React.useEffect(() => {
    const sections = currentPage.sections;
    if (sections.length === 0) return;

    const updateFromScroll = () => {
      if (isManualScrollingRef.current) return;

      const atBottom =
        window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 28;
      if (atBottom && sections.length > 1) {
        const lastId = sections[sections.length - 1]!.id;
        setActiveHeading((prev) => (prev === lastId ? prev : lastId));
        return;
      }

      let currentId = sections[0]!.id;
      for (const sec of sections) {
        const el = document.getElementById(sec.id);
        if (!el) continue;
        const rect = el.getBoundingClientRect();
        if (rect.top <= 165) {
          currentId = sec.id;
        }
      }
      setActiveHeading((prev) => (prev === currentId ? prev : currentId));
    };

    window.addEventListener("scroll", updateFromScroll, { passive: true });
    return () => window.removeEventListener("scroll", updateFromScroll);
  }, [currentPage]);

  // Smoothly slide the active blue bar inside "On this page" directly via DOM transform.
  React.useEffect(() => {
    const linkEl = tocLinkRefs.current[resolvedHeading];
    const barEl = tocIndicatorRef.current;
    if (!linkEl || !barEl) return;
    barEl.style.transform = `translateY(${linkEl.offsetTop}px)`;
    barEl.style.height = `${linkEl.offsetHeight}px`;
  }, [resolvedHeading, currentPage]);

  const searchResults = React.useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return DOC_PAGES.slice(0, 6);
    return DOC_PAGES.filter(
      (page) =>
        page.title.toLowerCase().includes(q) ||
        page.subtitle.toLowerCase().includes(q) ||
        page.sections.some(
          (sec) =>
            sec.heading.toLowerCase().includes(q) ||
            sec.blocks.some((b) =>
              b.kind === "p"
                ? b.text.toLowerCase().includes(q)
                : b.kind === "code"
                  ? b.code.toLowerCase().includes(q)
                  : false
            )
        )
    );
  }, [searchQuery]);

  const handleSelectPage = (slug: string, sectionId?: string) => {
    const targetPage = DOC_PAGES.find((p) => p.slug === slug) ?? DOC_PAGES[0]!;
    setActiveSlug(slug);
    setActiveHeading(sectionId ?? (targetPage.sections[0]?.id ?? ""));
    setMobileNavOpen(false);
    setSearchOpen(false);
    setSearchQuery("");
    if (sectionId) {
      lockScrollspyBriefly();
      window.setTimeout(() => {
        const el = document.getElementById(sectionId);
        if (el) {
          const y = el.getBoundingClientRect().top + window.scrollY - 118;
          window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
        }
      }, 60);
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const handleTocClick = (e: React.MouseEvent<HTMLAnchorElement>, sectionId: string) => {
    e.preventDefault();
    lockScrollspyBriefly();
    setActiveHeading(sectionId);
    const el = document.getElementById(sectionId);
    if (el) {
      const y = el.getBoundingClientRect().top + window.scrollY - 118;
      window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
    }
  };

  const handleCopyPage = async () => {
    try {
      await navigator.clipboard.writeText(pageToMarkdown(currentPage));
    } catch {
      // Ignore clipboard failures in headless browsers.
    }
    setPageCopied(true);
    window.setTimeout(() => setPageCopied(false), 1800);
  };

  return (
    <div
      className={`min-h-screen transition-colors duration-200 selection:bg-[#2b8bf2]/30 ${theme.shell}`}
      style={{ fontFamily: 'var(--font-inter-tight), "Helvetica Neue", Arial, sans-serif' }}
    >
      {/* Sticky Top Header */}
      <header className={`sticky top-0 z-30 border-b backdrop-blur transition-colors ${theme.header}`}>
        <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between gap-4 px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen((prev) => !prev)}
              aria-label="Toggle docs navigation"
              className={`inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md border transition-colors lg:hidden ${theme.controlBtn}`}
            >
              {mobileNavOpen ? <X size={16} /> : <List size={16} />}
            </button>
            <Link href="/" className="inline-flex items-center gap-2 text-[17px] font-semibold">
              <OryoLogo size={26} className={isLight ? "" : "brightness-0 invert"} />
              <span className={`tracking-[-0.02em] ${theme.heading}`}>Oryo</span>
              <span
                className={`rounded border px-1.5 py-0.5 text-[11px] font-medium ${theme.badgeTag}`}
              >
                docs
              </span>
            </Link>
          </div>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            aria-label="Search documentation"
            className={`hidden w-full max-w-[340px] cursor-pointer items-center justify-between rounded-lg border px-3 py-1.5 text-[13px] transition-colors sm:flex ${theme.searchBtn}`}
          >
            <span className="inline-flex items-center gap-2">
              <MagnifyingGlass size={14} />
              <span>Search...</span>
            </span>
            <kbd className={`rounded border px-1.5 py-0.5 font-mono text-[10.5px] ${theme.kbd}`}>
              ⌘K
            </kbd>
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setIsLight((prev) => !prev)}
              aria-label={isLight ? "Switch to dark mode" : "Switch to light mode"}
              title={isLight ? "Switch to dark mode" : "Switch to light mode"}
              className={`inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md border transition-colors ${theme.controlBtn}`}
            >
              {isLight ? <Moon size={15} /> : <Sun size={15} />}
            </button>

            <a
              href="/SKILL.md"
              download="SKILL.md"
              className={`hidden rounded-md border px-3 py-1.5 text-[12.5px] font-medium transition-colors md:inline-flex ${theme.controlBtn}`}
            >
              Download skills.md
            </a>
            <a
              href="https://github.com/ayushkumar2601/Oryo"
              target="_blank"
              rel="noreferrer"
              className={`rounded-md border px-3 py-1.5 text-[12.5px] font-medium transition-colors ${theme.controlBtn}`}
            >
              GitHub
            </a>
            <Link
              href="/#install-terminal"
              className="inline-flex items-center gap-1 rounded-md bg-[#2b8bf2] px-3 py-1.5 text-[12.5px] font-medium text-white transition-colors hover:bg-[#1f78dc]"
            >
              <span>Install CLI</span>
              <CaretRight size={12} />
            </Link>
          </div>
        </div>

        {/* Top Category Tabs */}
        <div
          className={`mx-auto flex max-w-[1440px] items-center gap-6 overflow-x-auto border-t px-4 lg:px-6 ${theme.subBorder}`}
        >
          {TOP_TABS.map((tab) => {
            const isActive = currentPage.tab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => handleSelectPage(tab.defaultSlug)}
                className={`inline-flex shrink-0 cursor-pointer items-center gap-2 border-b-2 py-2.5 text-[13.5px] font-medium transition-colors ${
                  isActive
                    ? `border-[#2b8bf2] ${theme.heading}`
                    : `border-transparent ${theme.muted}`
                }`}
              >
                <TabGlyph id={tab.id} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </header>

      {/* Main 3-Column Documentation Body */}
      <div className="mx-auto grid max-w-[1440px] grid-cols-1 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[260px_minmax(0,1fr)_230px]">
        {/* Left Navigation Sidebar */}
        <aside
          className={`${
            mobileNavOpen ? "block" : "hidden"
          } border-b px-4 py-6 lg:sticky lg:top-[101px] lg:block lg:h-[calc(100vh-101px)] lg:overflow-y-auto lg:border-r lg:border-b-0 ${theme.border} ${theme.sidebarBg}`}
        >
          <nav aria-label="Documentation sidebar" className="space-y-6">
            {DOC_GROUPS.map((group) => {
              const items = DOC_PAGES.filter((p) => p.group === group);
              return (
                <div key={group}>
                  <p className={`px-2.5 text-[12px] font-semibold ${theme.heading}`}>{group}</p>
                  <ul className="mt-2 space-y-1">
                    {items.map((item) => {
                      const active = item.slug === currentPage.slug;
                      return (
                        <li key={item.slug}>
                          <button
                            type="button"
                            onClick={() => handleSelectPage(item.slug)}
                            className={`flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13.5px] transition-colors ${
                              active ? theme.activeNav : theme.inactiveNav
                            }`}
                          >
                            <PageGlyph name={item.iconName} />
                            <span>{item.title}</span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              );
            })}
          </nav>
        </aside>

        {/* Center Article Content */}
        <main className="relative min-w-0 px-5 py-8 md:px-12 md:py-10">
          {/* Subtle grid backdrop behind page header */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 top-0 h-56 opacity-60"
            style={{
              backgroundImage: `linear-gradient(to right, ${theme.gridLine} 1px, transparent 1px), linear-gradient(to bottom, ${theme.gridLine} 1px, transparent 1px)`,
              backgroundSize: "34px 34px",
              maskImage: "linear-gradient(to bottom, black 30%, transparent 100%)",
              WebkitMaskImage: "linear-gradient(to bottom, black 30%, transparent 100%)",
            }}
          />

          <div className="relative mx-auto max-w-[760px]">
            <p className={`text-[13px] font-medium ${theme.kicker}`}>{currentPage.group}</p>

            <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
              <h1
                className={`text-[32px] font-semibold tracking-[-0.03em] md:text-[36px] ${theme.heading}`}
              >
                {currentPage.title}
              </h1>

              <button
                type="button"
                onClick={handleCopyPage}
                className={`inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[12.5px] font-medium transition-colors ${theme.controlBtn}`}
              >
                {pageCopied ? (
                  <>
                    <Check size={14} className="text-[#16a34a]" />
                    <span className="text-[#16a34a]">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy size={14} />
                    <span>Copy page</span>
                  </>
                )}
              </button>
            </div>

            <p className={`mt-3 text-[16.5px] leading-[1.6] ${theme.body}`}>
              {currentPage.subtitle}
            </p>

            <div className={`mt-8 space-y-10 border-t pt-8 ${theme.border}`}>
              {currentPage.sections.map((section) => (
                <section key={section.id} id={section.id} className="scroll-mt-28">
                  <h2
                    className={`text-[22px] font-semibold tracking-[-0.02em] ${theme.heading}`}
                  >
                    {section.heading}
                  </h2>
                  {section.subheading ? (
                    <h3 className={`mt-3 text-[16px] font-semibold ${theme.subheading}`}>
                      {section.subheading}
                    </h3>
                  ) : null}
                  {section.blocks.map((block, bIdx) => (
                    <BlockRenderer key={bIdx} block={block} theme={theme} />
                  ))}
                </section>
              ))}
            </div>

            {/* Previous / Next Navigation */}
            <div className={`mt-14 grid grid-cols-1 gap-3 border-t pt-6 sm:grid-cols-2 ${theme.border}`}>
              {prevPage ? (
                <button
                  type="button"
                  onClick={() => handleSelectPage(prevPage.slug)}
                  className={`flex cursor-pointer flex-col items-start rounded-lg border p-4 text-left transition-colors ${theme.card}`}
                >
                  <span className={`inline-flex items-center gap-1 text-[12px] ${theme.muted}`}>
                    <ArrowLeft size={12} />
                    Previous
                  </span>
                  <span className={`mt-1 text-[14.5px] font-medium ${theme.heading}`}>
                    {prevPage.title}
                  </span>
                </button>
              ) : (
                <div />
              )}

              {nextPage ? (
                <button
                  type="button"
                  onClick={() => handleSelectPage(nextPage.slug)}
                  className={`flex cursor-pointer flex-col items-end rounded-lg border p-4 text-right transition-colors ${theme.card}`}
                >
                  <span className={`inline-flex items-center gap-1 text-[12px] ${theme.muted}`}>
                    Next
                    <ArrowRight size={12} />
                  </span>
                  <span className={`mt-1 text-[14.5px] font-medium ${theme.heading}`}>
                    {nextPage.title}
                  </span>
                </button>
              ) : null}
            </div>
          </div>
        </main>

        {/* Right Sticky Table of Contents with Animated Scroll Indicator */}
        <aside className="hidden xl:sticky xl:top-[101px] xl:block xl:h-[calc(100vh-101px)] xl:overflow-y-auto xl:px-5 xl:py-10">
          <div className={`flex items-center gap-2 text-[12.5px] font-medium ${theme.subheading}`}>
            <List size={14} />
            <span>On this page</span>
          </div>
          <div className={`relative mt-3 border-l ${theme.tocTrack}`}>
            <span
              ref={tocIndicatorRef}
              aria-hidden="true"
              className="pointer-events-none absolute top-0 -left-px w-[2px] bg-[#2b8bf2] transition-all duration-300 ease-out"
              style={{ height: 22 }}
            />
            <ul className="space-y-2">
              {currentPage.sections.map((section) => {
                const isCurrent = resolvedHeading === section.id;
                return (
                  <li key={section.id}>
                    <a
                      ref={(el) => {
                        tocLinkRefs.current[section.id] = el;
                      }}
                      href={`#${section.id}`}
                      onClick={(e) => handleTocClick(e, section.id)}
                      className={`block pl-3 text-[13px] leading-[1.45] transition-colors ${
                        isCurrent ? theme.tocActive : theme.tocIdle
                      }`}
                    >
                      {section.heading}
                    </a>
                  </li>
                );
              })}
            </ul>
          </div>
        </aside>
      </div>

      {/* Search Modal */}
      {searchOpen ? (
        <div
          className={`fixed inset-0 z-50 flex items-start justify-center px-4 pt-24 backdrop-blur-xs ${theme.modalOverlay}`}
          onClick={() => setSearchOpen(false)}
        >
          <div
            className={`w-full max-w-[540px] overflow-hidden rounded-xl border shadow-2xl ${theme.modalBox}`}
            onClick={(e) => e.stopPropagation()}
          >
            <div className={`flex items-center gap-2.5 border-b px-4 py-3 ${theme.modalBorder}`}>
              <MagnifyingGlass size={16} className={theme.muted} />
              <input
                type="text"
                autoFocus
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search documentation, CLI flags, MCP tools..."
                className={`w-full bg-transparent text-[14px] focus:outline-none ${theme.heading}`}
              />
              <button
                type="button"
                onClick={() => setSearchOpen(false)}
                aria-label="Close search"
                className={`cursor-pointer rounded border px-1.5 py-0.5 font-mono text-[10.5px] ${theme.kbd}`}
              >
                ESC
              </button>
            </div>
            <div className="max-h-[340px] overflow-y-auto p-2">
              {searchResults.length === 0 ? (
                <p className={`px-3 py-6 text-center text-[13px] ${theme.muted}`}>
                  No matching docs found.
                </p>
              ) : (
                searchResults.map((page) => (
                  <button
                    key={page.slug}
                    type="button"
                    onClick={() => handleSelectPage(page.slug)}
                    className={`flex w-full cursor-pointer items-start gap-3 rounded-lg px-3 py-2.5 text-left transition-colors ${theme.modalHover}`}
                  >
                    <div className={`mt-0.5 ${theme.kicker}`}>
                      <PageGlyph name={page.iconName} />
                    </div>
                    <div>
                      <p className={`text-[13.5px] font-medium ${theme.heading}`}>{page.title}</p>
                      <p className={`text-[12px] ${theme.muted}`}>{page.subtitle}</p>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
