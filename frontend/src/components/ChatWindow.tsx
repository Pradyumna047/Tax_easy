import { useEffect, useRef, useState } from "react";
import { sendChatMessage, type HistoryMessage } from "../api/client";
import { useLanguage } from "../i18n/LanguageContext";
import { exampleQuestions } from "../i18n/translations";
import { useProfile } from "../profile/ProfileContext";
import { MessageBubble, type ChatMessage } from "./MessageBubble";

let idCounter = 0;
function nextId(): string {
  idCounter += 1;
  return `msg-${idCounter}`;
}

export function ChatWindow() {
  const { lang, t } = useLanguage();
  const { profile } = useProfile();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isLoading]);

  async function handleSend(overrideText?: string) {
    const text = (overrideText ?? input).trim();
    if (!text || isLoading) return;

    const history: HistoryMessage[] = messages
      .filter((m) => !m.isError)
      .map((m) => ({ role: m.role, content: m.content }));

    setInput("");
    setMessages((prev) => [...prev, { id: nextId(), role: "user", content: text }]);
    setIsLoading(true);

    try {
      const response = await sendChatMessage(text, lang, history, profile);
      setMessages((prev) => [
        ...prev,
        { id: nextId(), role: "assistant", content: response.answer, citations: response.citations },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { id: nextId(), role: "assistant", content: t("errorMessage"), isError: true },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <>
      <div className="chat-window" ref={scrollRef}>
        <div className="chat-inner">
          {messages.length === 0 && (
            <div className="welcome-card">
              <span className="hero-badge">
                <span className="hero-badge-dot" />
                {t("heroBadge")}
              </span>
              <h2 className="gradient-text">{t("welcomeTitle")}</h2>
              <p>{t("welcomeBody")}</p>
              <div className="example-chips">
                {exampleQuestions[lang].map((question) => (
                  <button
                    key={question}
                    type="button"
                    className="example-chip"
                    onClick={() => handleSend(question)}
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))}

          {isLoading && (
            <div className="thinking-row">
              <span className="thinking-dot" />
              <span className="thinking-dot" />
              <span className="thinking-dot" />
              {t("thinking")}
            </div>
          )}
        </div>
      </div>

      <div className="composer">
        <div className="composer-inner">
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                handleSend();
              }
            }}
            placeholder={t("inputPlaceholder")}
            disabled={isLoading}
          />
          <button type="button" onClick={() => handleSend()} disabled={isLoading || !input.trim()}>
            {t("send")}
          </button>
        </div>
      </div>
    </>
  );
}
