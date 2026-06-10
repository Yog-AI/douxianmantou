<script setup lang="ts">
import { onLoad } from '@dcloudio/uni-app'
import { computed, ref } from 'vue'
import { createSession, getSession, resetSession, sendChatMessage } from '@/services/api'
import { getStoredSessionId, setStoredSessionId } from '@/services/storage'
import type { ChatMessage } from '@/types/chat'

const sessionId = ref('')
const messages = ref<ChatMessage[]>([])
const input = ref('')
const slots = ref<Record<string, unknown>>({})
const missingSlots = ref<string[]>([])
const loading = ref(false)
const resetting = ref(false)
const error = ref('')

const slotHint = computed(() => {
  if (missingSlots.value.length > 0) {
    return `还差：${missingSlots.value.join('、')}`
  }
  if (Object.keys(slots.value).length > 0) {
    return '信息基本够了，可以开始做方向分析'
  }
  return '先说省份、分数或位次、选科和核心诉求'
})

onLoad(async (query) => {
  await ensureSession()
  const preset = typeof query?.q === 'string' ? decodeURIComponent(query.q) : ''
  if (preset) {
    input.value = preset
  }
})

async function ensureSession() {
  const stored = getStoredSessionId()
  if (stored) {
    sessionId.value = stored
    try {
      const session = await getSession(stored)
      messages.value = session.messages
      slots.value = session.slots
      return
    } catch {
      sessionId.value = ''
    }
  }

  const created = await createSession()
  sessionId.value = created.session_id
  setStoredSessionId(created.session_id)
}

async function send() {
  const content = input.value.trim()
  if (!content || loading.value || !sessionId.value) return

  error.value = ''
  input.value = ''
  messages.value.push({ role: 'user', content })
  loading.value = true

  try {
    const response = await sendChatMessage(sessionId.value, content)
    messages.value.push({ role: 'assistant', content: response.reply })
    slots.value = response.slots
    missingSlots.value = response.missing_slots
  } catch (err) {
    error.value = err instanceof Error ? err.message : '发送失败'
  } finally {
    loading.value = false
  }
}

async function reset() {
  if (!sessionId.value || resetting.value) return
  resetting.value = true
  try {
    await resetSession(sessionId.value)
    messages.value = []
    slots.value = {}
    missingSlots.value = []
    input.value = ''
    error.value = ''
  } finally {
    resetting.value = false
  }
}
</script>

<template>
  <view class="page chat-page">
    <view class="slot-bar">
      <text>{{ slotHint }}</text>
    </view>

    <scroll-view class="message-list" scroll-y>
      <view
        v-for="(message, index) in messages"
        :key="`${message.role}-${index}`"
        class="message"
        :class="message.role"
      >
        <text>{{ message.content }}</text>
      </view>
      <view v-if="loading" class="message assistant">
        <text>正在分析...</text>
      </view>
      <view v-if="error" class="error">
        <text>{{ error }}</text>
      </view>
    </scroll-view>

    <view class="composer">
      <textarea
        v-model="input"
        class="input"
        auto-height
        maxlength="2000"
        placeholder="把你的情况发过来..."
      />
      <button class="primary-button send-button" :disabled="loading" @click="send">发送</button>
    </view>

    <button class="secondary-button reset-button" :disabled="resetting" @click="reset">重新开始</button>
  </view>
</template>

<style scoped lang="scss">
.chat-page {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.slot-bar {
  min-height: 72rpx;
  box-sizing: border-box;
  padding: 18rpx 22rpx;
  border-radius: 8rpx;
  background: #e3efec;
  color: #176b62;
  font-size: 26rpx;
  line-height: 1.35;
}

.message-list {
  height: 61vh;
}

.message {
  max-width: 82%;
  box-sizing: border-box;
  margin-bottom: 18rpx;
  padding: 20rpx;
  border-radius: 8rpx;
  line-height: 1.62;
  font-size: 30rpx;
  word-break: break-word;
}

.message.user {
  margin-left: auto;
  background: #176b62;
  color: #ffffff;
}

.message.assistant {
  margin-right: auto;
  background: #ffffff;
  color: #172026;
  border: 1rpx solid #d8e2df;
}

.composer {
  display: flex;
  gap: 16rpx;
  align-items: flex-end;
}

.input {
  flex: 1;
  min-height: 92rpx;
  max-height: 220rpx;
  box-sizing: border-box;
  padding: 18rpx;
  border-radius: 8rpx;
  background: #ffffff;
  font-size: 30rpx;
  line-height: 1.45;
}

.send-button {
  width: 148rpx;
  height: 92rpx;
  line-height: 92rpx;
  font-size: 30rpx;
}

.reset-button {
  width: 100%;
  height: 82rpx;
  line-height: 82rpx;
  font-size: 28rpx;
}

.error {
  color: #b42318;
  font-size: 26rpx;
}
</style>
