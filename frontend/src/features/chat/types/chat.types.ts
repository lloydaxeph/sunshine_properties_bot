export type MessageRole = "user" | "assistant";

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  createdAt: string;
}

export interface RetrievedSource {
  title: string;
  similarity: number;
}

export interface ChatResponse {
  reply: string;
  conversation_id: string;
  retrieved_sources: RetrievedSource[];
}

export interface ConversationHistoryMessage {
  role: MessageRole;
  content: string;
  created_at: string;
}

export interface ConversationHistoryResponse {
  session_id: string;
  messages: ConversationHistoryMessage[];
}
