import { apiFetch } from "@/lib/api/client";
import type { ChatMessage, ChatSendResponse, Paginated } from "@/lib/api/types";

const CHAT_LIMIT = 100;

export function listChatMessages(
  projectId: string,
): Promise<Paginated<ChatMessage>> {
  return apiFetch<Paginated<ChatMessage>>(
    `/projects/${projectId}/chat?limit=${CHAT_LIMIT}`,
  );
}

export function sendChatMessage(
  projectId: string,
  message: string,
): Promise<ChatSendResponse> {
  return apiFetch<ChatSendResponse>(`/projects/${projectId}/chat`, {
    body: JSON.stringify({ message }),
    method: "POST",
  });
}
