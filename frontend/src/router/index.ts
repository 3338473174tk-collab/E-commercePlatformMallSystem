import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes: RouteRecordRaw[] = [
  // 用户端
  {
    path: '/',
    component: () => import('@/layouts/UserLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/views/user/Home.vue') },
      { path: 'products', name: 'products', component: () => import('@/views/user/ProductList.vue') },
      { path: 'product/:id', name: 'product-detail', component: () => import('@/views/user/ProductDetail.vue') },
      { path: 'search', name: 'search', component: () => import('@/views/user/Search.vue') },
      { path: 'seckill', name: 'seckill', component: () => import('@/views/user/Seckill.vue') },
      { path: 'cart', name: 'cart', component: () => import('@/views/user/Cart.vue'), meta: { requiresAuth: true } },
      { path: 'order/confirm', name: 'order-confirm', component: () => import('@/views/user/OrderConfirm.vue'), meta: { requiresAuth: true } },
      { path: 'orders', name: 'orders', component: () => import('@/views/user/Orders.vue'), meta: { requiresAuth: true } },
      { path: 'orders/:id', name: 'order-detail', component: () => import('@/views/user/OrderDetail.vue'), meta: { requiresAuth: true } },
      {
        path: 'user',
        component: () => import('@/views/user/UserCenter.vue'),
        meta: { requiresAuth: true },
        children: [
          { path: '', name: 'user-profile', component: () => import('@/views/user/Profile.vue') },
          { path: 'orders', name: 'user-orders', component: () => import('@/views/user/Orders.vue') },
          { path: 'address', name: 'user-address', component: () => import('@/views/user/Address.vue') },
        ],
      },
    ],
  },
  { path: '/login', name: 'login', component: () => import('@/views/user/Login.vue') },
  { path: '/register', name: 'register', component: () => import('@/views/user/Register.vue') },

  // 管理端
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'admin-dashboard', component: () => import('@/views/admin/Dashboard.vue') },
      { path: 'users', name: 'admin-users', component: () => import('@/views/admin/Users.vue') },
      { path: 'roles', name: 'admin-roles', component: () => import('@/views/admin/Roles.vue') },
      { path: 'products', name: 'admin-products', component: () => import('@/views/admin/Products.vue') },
      { path: 'categories', name: 'admin-categories', component: () => import('@/views/admin/Categories.vue') },
      { path: 'inventory', name: 'admin-inventory', component: () => import('@/views/admin/Inventory.vue') },
      { path: 'orders', name: 'admin-orders', component: () => import('@/views/admin/Orders.vue') },
      { path: 'seckill', name: 'admin-seckill', component: () => import('@/views/admin/Seckill.vue') },
      { path: 'reviews', name: 'admin-reviews', component: () => import('@/views/admin/Reviews.vue') },
      { path: 'logs', name: 'admin-logs', component: () => import('@/views/admin/Logs.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
  } else if (to.meta.requiresAdmin && !userStore.isAdmin) {
    next('/')
  } else {
    next()
  }
})

export default router
