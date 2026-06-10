const SESSION_KEY = 'douxianmantou_session_id'

export function getStoredSessionId(): string {
  const value = uni.getStorageSync(SESSION_KEY)
  return typeof value === 'string' ? value : ''
}

export function setStoredSessionId(sessionId: string): void {
  uni.setStorageSync(SESSION_KEY, sessionId)
}

export function clearStoredSessionId(): void {
  uni.removeStorageSync(SESSION_KEY)
}
