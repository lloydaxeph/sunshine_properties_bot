import { useEffect, useRef } from "react";

import { ASSISTANT_GREETING } from "../../../config/assistant";
import type { Message } from "../types/chat.types";
import { MessageBubble } from "./MessageBubble";
import { TypingIndicator } from "./TypingIndicator";

interface MessageListProps {
  messages: Message[];
  isTyping: boolean;
  isLoadingHistory: boolean;
}

export function MessageList({
  messages,
  isTyping,
  isLoadingHistory,
}: MessageListProps): React.JSX.Element {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-4 sm:px-6">
      {isLoadingHistory ? (
        <div className="flex h-full items-center justify-center text-sm text-gray-400">
          Loading conversation...
        </div>
      ) : messages.length === 0 ? (
        <div className="flex h-full flex-col items-center justify-center gap-2 px-6 text-center text-sm text-gray-400">
          <p className="font-medium text-gray-500">{ASSISTANT_GREETING}</p>
          <p>Ask me about our properties, pricing, financing, or the reservation process.</p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))}
          {isTyping && <TypingIndicator />}
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
