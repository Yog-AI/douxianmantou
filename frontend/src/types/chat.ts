export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  created_at?: string
}

export interface SessionCreateResponse {
  session_id: string
  created_at: string
}

export interface SessionDTO {
  session_id: string
  slots: Record<string, unknown>
  messages: ChatMessage[]
}

export interface ChatSendResponse {
  reply: string
  slots: Record<string, unknown>
  missing_slots: string[]
  ready_for_analysis: boolean
}
