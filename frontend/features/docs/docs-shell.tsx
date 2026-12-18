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
  PlugsConnected,
  RocketLaunch,
  ShieldCheck,
  Stack,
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
}: {
  title?: string;
  lang: string;
  code: string;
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
    <div className="my-4 overflow-hidden rounded-lg border border-[#1e222b] bg-[#0e1015]">
      <div className="flex items-center justify-between border-b border-[#1b1f27] bg-[#13161d] px-3.5 py-2">
        <span className="font-mono text-[11.5px] text-[#8b919d]">{title ?? lang}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex cursor-pointer items-center gap-1 rounded border border-[#252a35] bg-[#181c25] px-2 py-0.5 text-[11px] font-medium text-[#d1d5db] transition-colors hover:border-[#2b8bf2] hover:text-white"
        >
          {copied ? (
            <>
              <Check size={12} className="text-[#34d399]" />
              <span className="text-[#34d399]">Copied</span>
            </>
          ) : (
            <>
              <Copy size={12} />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre className="overflow-x-auto p-4 font-mono text-[13px] leading-[1.65] text-[#e5e7eb]">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function BlockRenderer({ block }: { block: DocBlock }) {
  if (block.kind === "p") {
    return <p className="mt-3.5 text-[15.5px] leading-[1.7] text-[#a1a8b4]">{block.text}</p>;
  }

  if (block.kind === "ul") {
    return (
      <ul className="mt-3.5 space-y-2.5 pl-5 text-[15.5px] leading-[1.65] text-[#a1a8b4] list-disc marker:text-[#2b8bf2]">
        {block.items.map((item, idx) => (
          <li key={idx}>
            {item.lead ? <strong className="font-medium text-white">{item.lead} </strong> : null}
            <span>{item.text}</span>
          </li>
        ))}
      </ul>
    );
  }

  if (block.kind === "code") {
    return <CodeBlock title={block.title} lang={block.lang} code={block.code} />;
  }

  if (block.kind === "callout") {
    const isWarn = block.tone === "warn";
    return (
      <div
        className={`my-5 rounded-lg border p-4 ${
          isWarn
            ? "border-[#7f1d1d]/60 bg-[#450a0a]/25 text-[#fecaca]"
            : "border-[#1d4ed8]/40 bg-[#172554]/25 text-[#dbeafe]"
        }`}
      >
        <p className="text-[13.5px] font-semibold text-white">{block.title}</p>
        <p className="mt-1 text-[13.5px] leading-[1.6] text-[#cbd5e1]">{block.text}</p>
      </div>
    );
  }

  return (
    <div className="my-4 overflow-x-auto rounded-lg border border-[#1d212a]">
      <table className="w-full border-collapse text-left text-[13.5px]">
        <thead className="bg-[#12151c] text-[#d1d5db]">
          <tr>
            {block.headers.map((header) => (
              <th
                key={header}
                className="border-b border-[#1d212a] px-3.5 py-2.5 font-medium"
              >
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#171a22] bg-[#0b0d12]">
          {block.rows.map((row, rowIdx) => (
            <tr key={rowIdx}>
              {row.map((cell, cellIdx) => (
                <td
                  key={cellIdx}
                  className={`px-3.5 py-2.5 align-top ${
                    cellIdx === 0 ? "font-mono text-[12.5px] text-white" : "text-[#9ca3af]"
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
  const [activeSlug, setActiveSlug] = React.useState<string>("introduction");
  const [activeHeading, setActiveHeading] = React.useState<string>("");
  const [pageCopied, setPageCopied] = React.useState(false);
  const [searchOpen, setSearchOpen] = React.useState(false);
  const [searchQuery, setSearchQuery] = React.useState("");
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);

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
      window.setTimeout(() => {
        document.getElementById(sectionId)?.scrollIntoView({ behavior: "smooth" });
        setActiveHeading(sectionId);
      }, 60);
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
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
      className="min-h-screen bg-[#090a0d] text-[#f3f4f6] selection:bg-[#2b8bf2]/30"
      style={{ fontFamily: 'var(--font-inter-tight), "Helvetica Neue", Arial, sans-serif' }}
    >
      {/* Sticky Top Header */}
      <header className="sticky top-0 z-30 border-b border-[#181b22] bg-[#090a0d]/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between gap-4 px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen((prev) => !prev)}
              aria-label="Toggle docs navigation"
              className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-[#222631] text-[#a1a8b4] hover:text-white lg:hidden"
            >
              {mobileNavOpen ? <X size={16} /> : <List size={16} />}
            </button>
            <Link href="/" className="inline-flex items-center gap-2 text-[17px] font-semibold">
              <OryoLogo size={26} className="brightness-0 invert" />
              <span className="tracking-[-0.02em] text-white">Oryo</span>
              <span className="rounded border border-[#222631] bg-[#12151c] px-1.5 py-0.5 text-[11px] font-medium text-[#8b919d]">
                docs
              </span>
            </Link>
          </div>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            aria-label="Search documentation"
            className="hidden w-full max-w-[340px] cursor-pointer items-center justify-between rounded-lg border border-[#1f232c] bg-[#101218] px-3 py-1.5 text-[13px] text-[#7c8391] transition-colors hover:border-[#2e3442] hover:text-[#cbd5e1] sm:flex"
          >
            <span className="inline-flex items-center gap-2">
              <MagnifyingGlass size={14} />
              <span>Search...</span>
            </span>
            <kbd className="rounded border border-[#262b36] bg-[#161922] px-1.5 py-0.5 font-mono text-[10.5px] text-[#8b919d]">
              ⌘K
            </kbd>
          </button>

          <div className="flex items-center gap-2.5">
            <a
              href="/SKILL.md"
              download="SKILL.md"
              className="hidden rounded-md border border-[#222631] bg-[#111319] px-3 py-1.5 text-[12.5px] font-medium text-[#d1d5db] transition-colors hover:border-[#303646] hover:text-white md:inline-flex"
            >
              Download skills.md
            </a>
            <a
              href="https://github.com/ayushkumar2601/Oryo"
              target="_blank"
              rel="noreferrer"
              className="rounded-md border border-[#222631] px-3 py-1.5 text-[12.5px] font-medium text-[#d1d5db] transition-colors hover:border-[#303646] hover:text-white"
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
        <div className="mx-auto flex max-w-[1440px] items-center gap-6 overflow-x-auto border-t border-[#14171e] px-4 lg:px-6">
          {TOP_TABS.map((tab) => {
            const isActive = currentPage.tab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => handleSelectPage(tab.defaultSlug)}
                className={`inline-flex shrink-0 cursor-pointer items-center gap-2 border-b-2 py-2.5 text-[13.5px] font-medium transition-colors ${
                  isActive
                    ? "border-[#2b8bf2] text-white"
                    : "border-transparent text-[#8b919d] hover:text-[#d1d5db]"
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
          } border-b border-[#181b22] bg-[#090a0d] px-4 py-6 lg:sticky lg:top-[101px] lg:block lg:h-[calc(100vh-101px)] lg:overflow-y-auto lg:border-r lg:border-b-0`}
        >
          <nav aria-label="Documentation sidebar" className="space-y-6">
            {DOC_GROUPS.map((group) => {
              const items = DOC_PAGES.filter((p) => p.group === group);
              return (
                <div key={group}>
                  <p className="px-2.5 text-[12px] font-semibold text-white">{group}</p>
                  <ul className="mt-2 space-y-1">
                    {items.map((item) => {
                      const active = item.slug === currentPage.slug;
                      return (
                        <li key={item.slug}>
                          <button
                            type="button"
                            onClick={() => handleSelectPage(item.slug)}
                            className={`flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13.5px] transition-colors ${
                              active
                                ? "bg-[#171a22] font-medium text-white"
                                : "text-[#8b919d] hover:bg-[#111319] hover:text-[#e5e7eb]"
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
            className="pointer-events-none absolute inset-x-0 top-0 h-56 opacity-40"
            style={{
              backgroundImage:
                "linear-gradient(to right, rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.04) 1px, transparent 1px)",
              backgroundSize: "34px 34px",
              maskImage: "linear-gradient(to bottom, black 30%, transparent 100%)",
              WebkitMaskImage: "linear-gradient(to bottom, black 30%, transparent 100%)",
            }}
          />

          <div className="relative mx-auto max-w-[760px]">
            <p className="text-[13px] font-medium text-[#38bdf8]">{currentPage.group}</p>

            <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
              <h1 className="text-[32px] font-semibold tracking-[-0.03em] text-white md:text-[36px]">
                {currentPage.title}
              </h1>

              <button
                type="button"
                onClick={handleCopyPage}
                className="inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-lg border border-[#222631] bg-[#111319] px-3 py-1.5 text-[12.5px] font-medium text-[#e5e7eb] transition-colors hover:border-[#2b8bf2] hover:text-white"
              >
                {pageCopied ? (
                  <>
                    <Check size={14} className="text-[#34d399]" />
                    <span className="text-[#34d399]">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy size={14} />
                    <span>Copy page</span>
                  </>
                )}
              </button>
            </div>

            <p className="mt-3 text-[16.5px] leading-[1.6] text-[#9ca3af]">
              {currentPage.subtitle}
            </p>

            <div className="mt-8 space-y-10 border-t border-[#181b22] pt-8">
              {currentPage.sections.map((section) => (
                <section key={section.id} id={section.id} className="scroll-mt-28">
                  <h2 className="text-[22px] font-semibold tracking-[-0.02em] text-white">
                    {section.heading}
                  </h2>
                  {section.subheading ? (
                    <h3 className="mt-3 text-[16px] font-semibold text-[#e5e7eb]">
                      {section.subheading}
                    </h3>
                  ) : null}
                  {section.blocks.map((block, bIdx) => (
                    <BlockRenderer key={bIdx} block={block} />
                  ))}
                </section>
              ))}
            </div>

            {/* Previous / Next Navigation */}
            <div className="mt-14 grid grid-cols-1 gap-3 border-t border-[#181b22] pt-6 sm:grid-cols-2">
              {prevPage ? (
                <button
                  type="button"
                  onClick={() => handleSelectPage(prevPage.slug)}
                  className="flex cursor-pointer flex-col items-start rounded-lg border border-[#1d212a] bg-[#0e1015] p-4 text-left transition-colors hover:border-[#2b8bf2]"
                >
                  <span className="inline-flex items-center gap-1 text-[12px] text-[#8b919d]">
                    <ArrowLeft size={12} />
                    Previous
                  </span>
                  <span className="mt-1 text-[14.5px] font-medium text-white">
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
                  className="flex cursor-pointer flex-col items-end rounded-lg border border-[#1d212a] bg-[#0e1015] p-4 text-right transition-colors hover:border-[#2b8bf2]"
                >
                  <span className="inline-flex items-center gap-1 text-[12px] text-[#8b919d]">
                    Next
                    <ArrowRight size={12} />
                  </span>
                  <span className="mt-1 text-[14.5px] font-medium text-white">
                    {nextPage.title}
                  </span>
                </button>
              ) : null}
            </div>
          </div>
        </main>

        {/* Right Sticky Table of Contents */}
        <aside className="hidden xl:sticky xl:top-[101px] xl:block xl:h-[calc(100vh-101px)] xl:overflow-y-auto xl:px-5 xl:py-10">
          <div className="flex items-center gap-2 text-[12.5px] font-medium text-[#e5e7eb]">
            <List size={14} />
            <span>On this page</span>
          </div>
          <ul className="mt-3 space-y-2 border-l border-[#1c2029]">
            {currentPage.sections.map((section) => {
              const isCurrent = resolvedHeading === section.id;
              return (
                <li key={section.id}>
                  <a
                    href={`#${section.id}`}
                    onClick={() => setActiveHeading(section.id)}
                    className={`block border-l-2 -ml-px pl-3 text-[13px] transition-colors ${
                      isCurrent
                        ? "border-[#2b8bf2] font-medium text-white"
                        : "border-transparent text-[#8b919d] hover:text-[#d1d5db]"
                    }`}
                  >
                    {section.heading}
                  </a>
                </li>
              );
            })}
          </ul>
        </aside>
      </div>

      {/* Search Modal */}
      {searchOpen ? (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 px-4 pt-24 backdrop-blur-xs"
          onClick={() => setSearchOpen(false)}
        >
          <div
            className="w-full max-w-[540px] overflow-hidden rounded-xl border border-[#242936] bg-[#0f1218] shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2.5 border-b border-[#1d212a] px-4 py-3">
              <MagnifyingGlass size={16} className="text-[#8b919d]" />
              <input
                type="text"
                autoFocus
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search documentation, CLI flags, MCP tools..."
                className="w-full bg-transparent text-[14px] text-white placeholder-[#6b7280] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setSearchOpen(false)}
                aria-label="Close search"
                className="rounded border border-[#262b36] px-1.5 py-0.5 font-mono text-[10.5px] text-[#8b919d] hover:text-white"
              >
                ESC
              </button>
            </div>
            <div className="max-h-[340px] overflow-y-auto p-2">
              {searchResults.length === 0 ? (
                <p className="px-3 py-6 text-center text-[13px] text-[#8b919d]">
                  No matching docs found.
                </p>
              ) : (
                searchResults.map((page) => (
                  <button
                    key={page.slug}
                    type="button"
                    onClick={() => handleSelectPage(page.slug)}
                    className="flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left transition-colors hover:bg-[#171b24]"
                  >
                    <div className="mt-0.5 text-[#38bdf8]">
                      <PageGlyph name={page.iconName} />
                    </div>
                    <div>
                      <p className="text-[13.5px] font-medium text-white">{page.title}</p>
                      <p className="text-[12px] text-[#8b919d]">{page.subtitle}</p>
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
