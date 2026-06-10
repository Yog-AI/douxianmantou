<script setup lang="ts">
import { ref } from 'vue'
import { getStoredSessionId } from '@/services/storage'

const sessionId = ref(getStoredSessionId())

function openCurrentSession() {
  if (sessionId.value) {
    uni.navigateTo({ url: '/pages/chat/chat' })
  }
}
</script>

<template>
  <view class="page history-page">
    <text class="title">历史会话</text>
    <view v-if="sessionId" class="history-card" @click="openCurrentSession">
      <text class="card-title">最近一次咨询</text>
      <text class="muted">{{ sessionId }}</text>
    </view>
    <view v-else class="empty">
      <text>还没有会话，先去首页开始一次咨询。</text>
    </view>
  </view>
</template>

<style scoped lang="scss">
.title {
  font-size: 40rpx;
  font-weight: 800;
}

.history-card,
.empty {
  margin-top: 24rpx;
  padding: 24rpx;
  border-radius: 8rpx;
  background: #ffffff;
  border: 1rpx solid #d8e2df;
}

.card-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
}

.muted {
  display: block;
  margin-top: 10rpx;
  color: #65757c;
  font-size: 24rpx;
  word-break: break-all;
}
</style>
