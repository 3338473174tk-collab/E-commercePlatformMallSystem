<template>
  <div class="user-layout">
    <!-- 顶部导航 -->
    <header class="header">
      <div class="header-inner">
        <div class="logo" @click="$router.push('/')">
          <el-icon size="28" color="#e74c3c"><Shop /></el-icon>
          <span class="logo-text">聚宝商城</span>
        </div>
        <nav class="nav">
          <router-link to="/">首页</router-link>
          <router-link to="/products">商品分类</router-link>
          <router-link to="/seckill">秒杀专区</router-link>
          <router-link to="/orders" v-if="userStore.isLoggedIn">我的订单</router-link>
        </nav>
        <div class="header-right">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索商品"
            class="search-input"
            clearable
            @keyup.enter="goSearch"
          >
            <template #append>
              <el-button @click="goSearch">
                <el-icon><Search /></el-icon>
              </el-button>
            </template>
          </el-input>
          <router-link to="/cart" class="cart-link">
            <el-badge :value="cartStore.totalCount" :hidden="cartStore.totalCount === 0">
              <el-icon size="22"><ShoppingCart /></el-icon>
            </el-badge>
          </router-link>
          <div class="user-area" v-if="userStore.isLoggedIn">
            <el-dropdown @command="handleCommand">
              <span class="user-name">
                <el-avatar :size="32" :src="userStore.userInfo?.avatar">
                  {{ userStore.userInfo?.username?.charAt(0) }}
                </el-avatar>
                {{ userStore.userInfo?.username }}
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                  <el-dropdown-item command="orders">我的订单</el-dropdown-item>
                  <el-dropdown-item command="address">收货地址</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin" command="admin">后台管理</el-dropdown-item>
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <div v-else class="login-area">
            <router-link to="/login">登录</router-link>
            <span class="divider">|</span>
            <router-link to="/register">注册</router-link>
          </div>
        </div>
      </div>
    </header>

    <!-- 主体内容 -->
    <main class="main">
      <router-view />
    </main>

    <!-- 页脚 -->
    <footer class="footer">
      <div class="footer-inner">
        <p>© 2026 聚宝商城 全栈电商平台 · 基于 Vue 3 + FastAPI 构建</p>
      </div>
    </footer>

    <!-- AI 客服悬浮挂件 -->
    <ChatWidget />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Service, Search, ShoppingCart, ArrowLeft } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { useCartStore } from '@/stores/cart'
import ChatWidget from '@/components/ChatWidget.vue'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()
const searchKeyword = ref('')

onMounted(() => {
  if (userStore.isLoggedIn) {
    userStore.fetchUserInfo()
    cartStore.fetchCart()
  }
})

function goSearch() {
  if (searchKeyword.value.trim()) {
    router.push({ path: '/search', query: { keyword: searchKeyword.value } })
  }
}

function handleCommand(cmd: string) {
  switch (cmd) {
    case 'profile':
      router.push('/user')
      break
    case 'orders':
      router.push('/orders')
      break
    case 'address':
      router.push('/user/address')
      break
    case 'admin':
      router.push('/admin')
      break
    case 'logout':
      userStore.logout()
      router.push('/')
      break
  }
}
</script>

<style scoped lang="scss">
.user-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: #fff;
  box-shadow: var(--shadow-sm);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 24px;
  height: 64px;
  display: flex;
  align-items: center;
  gap: 32px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  flex-shrink: 0;
}

.logo-text {
  font-size: 20px;
  font-weight: 700;
  background: linear-gradient(135deg, #e74c3c, #d4af37);
  background-clip: text;
  -webkit-text-fill-color: transparent;
  @supports not (background-clip: text) {
    -webkit-background-clip: text;
  }
}

.nav {
  display: flex;
  gap: 24px;

  a {
    color: var(--text-primary);
    font-size: 15px;
    font-weight: 500;
    transition: color 0.2s;

    &:hover {
      color: var(--primary-color);
    }

    // 精确匹配才高亮（不用 router-link-active，它是包含匹配会让首页永远高亮）
    &.router-link-exact-active {
      color: var(--primary-color);
    }
  }
}

.header-right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 20px;
}

.search-input {
  width: 280px;
}

.cart-link {
  display: flex;
  align-items: center;
  color: var(--text-primary);
}

.user-name {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.login-area {
  a {
    color: var(--text-primary);
    &:hover {
      color: var(--primary-color);
    }
  }
  .divider {
    margin: 0 8px;
    color: var(--border-color);
  }
}

.main {
  flex: 1;
  max-width: 1280px;
  width: 100%;
  margin: 0 auto;
  padding: 24px;
}

.footer {
  background: #2c3e50;
  color: #ecf0f1;
  padding: 24px;
  text-align: center;
  margin-top: 40px;
}
</style>
