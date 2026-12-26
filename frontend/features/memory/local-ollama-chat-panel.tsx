"use client";

import * as React from "react";
import { Cpu, PaperPlaneTilt, Trash } from "@phosphor-icons/react";

import { ErrorBanner } from "@/components/error-banner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { memoryApi } from "@/lib/api/endpoints";
import type { LocalChatTurn } from "@/types/api";

interface ChatEntry extends LocalChatTurn {
  meta?: string;
}

const QUICK_PROMPTS = [
  "What dead ends should I skip?",
  "Summarize verified fixes & next steps",
];

function renderInlineFormatting(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      parts.push(
        <strong key={key++} className="font-semibold text-foreground">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith("`") && token.endsWith("`")) {
      parts.push(
        <code
          key={key++}
          className="rounded bg-muted px-1.5 py-0.5 font-mono text-[12px] text-foreground"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith("*") && token.endsWith("*")) {
      parts.push(
        <em key={key++} className="italic">
          {token.slice(1, -1)}
        </em>
      );
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

function FormattedReply({ content }: { content: string }) {
  const lines = content.split(/\r?\n/);
  const blocks: React.ReactNode[] = [];
  let listItems: string[] = [];
  let key = 0;

  const flushList = () => {
    if (listItems.length === 0) return;
    blocks.push(
      <ul key={key++} className="list-disc space-y-1.5 pl-5 text-[13.5px] leading-relaxed">
        {listItems.map((item, idx) => (
          <li key={idx}>{renderInlineFormatting(item)}</li>
        ))}
      </ul>
    );
    listItems = [];
  };

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushList();
      continue;
    }
    const bulletMatch = trimmed.match(/^(?:[-*•]|\d+\.)\s+(.*)$/);
    if (bulletMatch) {
      listItems.push(bulletMatch[1] ?? "");
      continue;
    }
    flushList();
    const headingMatch = trimmed.match(/^#{1,4}\s+(.*)$/);
    if (headingMatch) {
      blocks.push(
        <p key={key++} className="font-semibold text-foreground text-[13.5px]">
          {renderInlineFormatting(headingMatch[1] ?? "")}
        </p>
      );
      continue;
    }
    blocks.push(
      <p key={key++} className="text-[13.5px] leading-relaxed">
        {renderInlineFormatting(trimmed)}
      </p>
    );
  }
  flushList();

  return <div className="space-y-2">{blocks}</div>;
}

export function LocalOllamaChatPanel({ projectId }: { projectId: string }) {
  const [input, setInput] = React.useState("");
  const [messages, setMessages] = React.useState<ChatEntry[]>([]);
  const [sending, setSending] = React.useState(false);
  const [error, setError] = React.useState<unknown>(null);
  const scrollRef = React.useRef<HTMLDivElement | null>(null);

  React.useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length, sending]);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (trimmed.length < 2 || sending) return;
    setError(null);
    const history: LocalChatTurn[] = messages.map(({ role, content }) => ({ role, content }));
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setSending(true);
    try {
      const res = await memoryApi.localChat(projectId, {
        message: trimmed,
        history,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          meta: `${res.model} · ${res.latency_ms.toFixed(0)}ms · ${res.context_chars} ctx chars · 0 cloud LLM tokens`,
        },
      ]);
    } catch (err) {
      setError(err);
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    void sendMessage(input);
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-accent" weight="duotone" />
              Local Ollama Memory Chat
            </CardTitle>
            <CardDescription>
              On-device <span className="font-mono">qwen2.5-coder:7b-instruct</span> chatting over live Geniffy memory (0 cloud tokens).
            </CardDescription>
          </div>
          {messages.length > 0 ? (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              aria-label="Clear local chat"
              onClick={() => {
                setMessages([]);
                setError(null);
              }}
            >
              <Trash className="h-3.5 w-3.5" />
            </Button>
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={sending}
              onClick={() => void sendMessage(q)}
              className="rounded-full border border-border bg-surface-2 px-3 py-1 text-xs text-muted-foreground transition-colors hover:border-border-strong hover:text-foreground disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>

        <div
          ref={scrollRef}
          className="min-h-[240px] max-h-[440px] space-y-3 overflow-y-auto rounded-lg border border-border bg-surface-2 p-4 text-xs"
        >
          {messages.length === 0 ? (
            <div className="flex h-[200px] items-center justify-center text-center text-xs text-muted-foreground">
              Ask a question or click a prompt above to chat with your local Qwen steward over live project memory.
            </div>
          ) : (
            messages.map((m, idx) => (
              <div
                key={idx}
                className={
                  m.role === "user"
                    ? "ml-auto max-w-[85%] rounded-lg bg-accent/10 p-3 text-foreground"
                    : "mr-auto max-w-[92%] rounded-lg border border-border bg-background/80 p-3.5 text-foreground"
                }
              >
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <Badge
                    variant={m.role === "user" ? "default" : "success"}
                    className="shrink-0 whitespace-nowrap"
                  >
                    {m.role === "user" ? "You" : "Local Qwen"}
                  </Badge>
                  {m.meta ? (
                    <span className="font-mono text-[10.5px] text-muted-foreground">{m.meta}</span>
                  ) : null}
                </div>
                {m.role === "user" ? (
                  <p className="whitespace-pre-wrap text-[13.5px] leading-relaxed">{m.content}</p>
                ) : (
                  <FormattedReply content={m.content} />
                )}
              </div>
            ))
          )}
        </div>

        {error ? <ErrorBanner error={error} title="Local Ollama chat failed" /> : null}

        <form onSubmit={handleSubmit} className="flex gap-2">
          <Input
            aria-label="Chat with local Ollama memory"
            placeholder="Ask local Qwen about dead ends, fixes, or paste an error..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <Button type="submit" size="sm" disabled={sending || input.trim().length < 2}>
            <PaperPlaneTilt className="h-3.5 w-3.5" />
            {sending ? "Thinking..." : "Send"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
