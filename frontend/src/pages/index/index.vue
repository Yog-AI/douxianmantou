<script setup lang="ts">
const examples = [
  '河南理科560，想学金融，怎么看？',
  '湖北物理580，普通家庭，想留武汉好就业。',
  '文科想考公，专业怎么选？',
]

function startChat(content = '') {
  const query = content ? `?q=${encodeURIComponent(content)}` : ''
  uni.navigateTo({ url: `/pages/chat/chat${query}` })
}

function openAbout() {
  uni.navigateTo({ url: '/pages/about/about' })
}
</script>

<template>
  <view class="page home-page">
    <view class="hero">
      <text class="brand">豆馅馒头</text>
      <text class="title">先把情况问明白，再谈方向</text>
      <text class="subtitle">
        直爽派升学顾问，帮你从分数、家庭资源、城市和就业诉求里拎重点。
      </text>
      <button class="primary-button action-button" @click="startChat()">开始咨询</button>
    </view>

    <view class="examples">
      <text class="section-title">可以这样问</text>
      <view v-for="item in examples" :key="item" class="example" @click="startChat(item)">
        <text>{{ item }}</text>
      </view>
    </view>

    <button class="secondary-button action-button" @click="openAbout">关于与免责声明</button>
  </view>
</template>

<style scoped lang="scss">
.home-page {
  display: flex;
  flex-direction: column;
  gap: 32rpx;
}

.hero {
  display: flex;
  flex-direction: column;
  gap: 22rpx;
  padding-top: 16rpx;
}

.brand {
  font-size: 28rpx;
  color: #176b62;
  font-weight: 700;
}

.title {
  font-size: 48rpx;
  line-height: 1.22;
  font-weight: 800;
}

.subtitle {
  font-size: 30rpx;
  line-height: 1.6;
  color: #50616b;
}

.action-button {
  width: 100%;
  height: 92rpx;
  line-height: 92rpx;
  font-size: 30rpx;
}

.examples {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.section-title {
  font-size: 30rpx;
  font-weight: 700;
}

.example {
  padding: 24rpx;
  border-radius: 8rpx;
  background: #ffffff;
  color: #172026;
  border-left: 8rpx solid #c7783b;
  line-height: 1.5;
  font-size: 29rpx;
}
</style>
