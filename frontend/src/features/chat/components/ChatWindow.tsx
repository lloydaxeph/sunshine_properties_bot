import { ASSISTANT_NAME, COMPANY_NAME } from "../../../config/assistant";
import { useChat } from "../hooks/useChat";
import { MessageInput } from "./MessageInput";
import { MessageList } from "./MessageList";

export function ChatWindow(): React.JSX.Element {
  const { messages, sendMessage, isTyping, isLoadingHistory, error } = useChat();

  return (
    <div className="mx-auto flex h-dvh w-full flex-col bg-white sm:my-8 sm:h-[85vh] sm:max-w-lg sm:rounded-2xl sm:shadow-xl">
      <header className="flex items-center gap-3 border-b border-gray-200 px-4 py-3 sm:rounded-t-2xl sm:px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-600 text-sm font-semibold text-white">
          {ASSISTANT_NAME.charAt(0)}
        </div>
        <div>
          <p className="text-sm font-semibold text-gray-900">{ASSISTANT_NAME}</p>
          <p className="text-xs text-gray-500">{COMPANY_NAME} Assistant</p>
        </div>
      </header>

      <MessageList messages={messages} isTyping={isTyping} isLoadingHistory={isLoadingHistory} />

      {error && (
        <div className="px-4 pb-2 text-xs text-red-600 sm:px-6" role="alert">
          {error}
        </div>
      )}

      <MessageInput onSend={(text) => void sendMessage(text)} disabled={isTyping} />
    </div>
  );
}
