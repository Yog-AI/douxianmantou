import type { ChatSendResponse, SessionCreateResponse, SessionDTO } from '@/types/chat'

const API_BASE_URL = 'http://127.0.0.1:8000/api'

function request<T>(options: UniApp.RequestOptions): Promise<T> {
  return new Promise((resolve, reject) => {
    uni.request({
      ...options,
      success: (response) => {
        const statusCode = response.statusCode || 0
        if (statusCode >= 200 && statusCode < 300) {
          resolve(response.data as T)
          return
        }
        reject(new Error(`请求失败：${statusCode}`))
      },
      fail: () => reject(new Error('网络连接失败')),
    })
  })
}

export function createSession(): Promise<SessionCreateResponse> {
  return request<SessionCreateResponse>({
    url: `${API_BASE_URL}/sessions`,
    method: 'POST',
  })
}

export function getSession(sessionId: string): Promise<SessionDTO> {
  return request<SessionDTO>({
    url: `${API_BASE_URL}/sessions/${sessionId}`,
    method: 'GET',
  })
}

export function sendChatMessage(sessionId: string, content: string): Promise<ChatSendResponse> {
  return request<ChatSendResponse>({
    url: `${API_BASE_URL}/chat/send`,
    method: 'POST',
    data: { session_id: sessionId, content },
  })
}

export function resetSession(sessionId: string): Promise<{ session_id: string; reset: boolean }> {
  return request<{ session_id: string; reset: boolean }>({
    url: `${API_BASE_URL}/sessions/${sessionId}/reset`,
    method: 'POST',
  })
}
