import ReactMarkdown from "react-markdown";
import type { Citation } from "../api/client";
import { useLanguage } from "../i18n/LanguageContext";
import { CitationPill } from "./CitationPill";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  isError?: boolean;
}

export function MessageBubble({ message }: { message: ChatMessage }) {
  const { t } = useLanguage();

  return (
    <div className={`message-row ${message.role}`}>
      <div className="message-bubble-wrap">
        <div className="message-bubble">
          {message.isError && <span className="error-text">{message.content}</span>}
          {!message.isError && message.role === "assistant" && (
            <div className="markdown-content">
              <ReactMarkdown
                components={{
                  a: ({ href, children }) => (
                    <a href={href} target="_blank" rel="noreferrer">
                      {children}
                    </a>
                  ),
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          )}
          {!message.isError && message.role === "user" && message.content}
        </div>
        {message.citations && message.citations.length > 0 && (
          <div className="citations" aria-label={t("sourcesLabel")}>
            {message.citations.map((citation, index) => (
              <CitationPill key={`${citation.source_url}-${index}`} citation={citation} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
