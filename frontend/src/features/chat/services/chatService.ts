import { ApiError, type ApiErrorBody } from "../../../shared/types/api.types";
import type { ChatResponse, ConversationHistoryResponse } from "../types/chat.types";

const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function parseErrorResponse(response: Response): Promise<never> {
  let detail = "Something went wrong. Please try again.";
  try {
    const body = (await response.json()) as ApiErrorBody;
    detail = body.detail || detail;
  } catch {
    // response body wasn't valid JSON; fall back to the default message
  }
  throw new ApiError(response.status, detail);
}

export async function sendMessage(sessionId: string, message: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    await parseErrorResponse(response);
  }

  return (await response.json()) as ChatResponse;
}

export async function getHistory(sessionId: string): Promise<ConversationHistoryResponse> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${sessionId}/messages`);

  if (!response.ok) {
    await parseErrorResponse(response);
  }

  return (await response.json()) as ConversationHistoryResponse;
}
