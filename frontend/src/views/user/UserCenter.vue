<template>
  <div class="user-center">
    <div class="sidebar">
      <div class="user-info">
        <el-avatar :size="64" :src="userStore.userInfo?.avatar">
          {{ userStore.userInfo?.username?.charAt(0) }}
        </el-avatar>
        <div class="username">{{ userStore.userInfo?.username }}</div>
      </div>
      <el-menu :default-active="$route.path" router>
        <el-menu-item index="/user">个人信息</el-menu-item>
        <el-menu-item index="/user/orders">我的订单</el-menu-item>
        <el-menu-item index="/user/address">收货地址</el-menu-item>
      </el-menu>
    </div>
    <div class="content">
      <router-view />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useUserStore } from '@/stores/user'
const userStore = useUserStore()
</script>

<style scoped lang="scss">
.user-center { display: flex; gap: 20px; }
.sidebar { width: 200px; background: #fff; border-radius: var(--radius-md); padding: 16px; box-shadow: var(--shadow-sm); height: fit-content; }
.user-info { text-align: center; padding: 16px 0; border-bottom: 1px solid var(--border-color); margin-bottom: 12px; }
.username { margin-top: 8px; font-weight: 600; }
.content { flex: 1; min-width: 0; background: #fff; border-radius: var(--radius-md); padding: 24px; box-shadow: var(--shadow-sm); }
</style>
