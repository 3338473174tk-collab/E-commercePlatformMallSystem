<template>
  <div class="orders-page">
    <h2 class="page-title">我的订单</h2>
    <el-tabs v-model="activeTab" @tab-change="fetchOrders">
      <el-tab-pane label="全部" name="all" />
      <el-tab-pane label="待支付" name="1" />
      <el-tab-pane label="待发货" name="2" />
      <el-tab-pane label="待收货" name="4" />
      <el-tab-pane label="已完成" name="6" />
    </el-tabs>
    <div v-loading="loading">
      <div v-for="order in orders" :key="order.id" class="order-card" @click="$router.push(`/orders/${order.id}`)">
        <div class="order-header">
          <span>订单号：{{ order.order_no }}</span>
          <span>{{ formatDate(order.created_at) }}</span>
          <el-tag :type="statusType(order.status)">{{ statusText(order) }}</el-tag>
        </div>
        <div class="order-body">
          <div class="items">
            <div v-for="item in order.items" :key="item.id" class="item">
              <img :src="item.main_image || '/static/images/default.svg'" @error="onImgError" />
              <div class="item-info">
                <div>{{ item.product_name }}</div>
                <el-tag size="small" type="info">{{ formatSpec(item.sku_spec) }}</el-tag>
                <div class="qty">x{{ item.quantity }}</div>
              </div>
            </div>
          </div>
          <div class="order-total">
            <div>共 {{ totalCount(order) }} 件商品</div>
            <div class="amount">实付：<span class="price">¥{{ order.pay_amount ?? order.total_amount }}</span></div>
          </div>
        </div>
      </div>
      <el-empty v-if="!loading && !orders.length" description="暂无订单" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getOrders, formatSpec } from '@/api/modules'

// 订单状态：与后端 app.models.order 常量保持一致
// 1待支付 2已支付 3待发货 4已发货 5运输中 6已完成 7已取消 8退款中 9已退款 10售后中
const STATUS_MAP: Record<number, string> = {
  1: '待支付', 2: '待发货', 3: '待发货', 4: '已发货', 5: '运输中',
  6: '已完成', 7: '已取消', 8: '退款中', 9: '已退款', 10: '售后中',
}
const STATUS_TYPE: Record<number, '' | 'success' | 'warning' | 'info' | 'danger' | 'primary'> = {
  1: 'warning', 2: 'primary', 3: 'primary', 4: 'success', 5: 'success',
  6: 'success', 7: 'info', 8: 'warning', 9: 'danger', 10: 'warning',
}

const orders = ref<any[]>([])
const loading = ref(false)
const activeTab = ref('all')

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

function statusText(row: any) {
  return row.status_text || STATUS_MAP[row.status] || '未知'
}
function statusType(s: number) {
  return STATUS_TYPE[s] ?? ''
}
function totalCount(order: any) {
  return (order.items || []).reduce((s: number, i: any) => s + i.quantity, 0)
}
function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

async function fetchOrders() {
  loading.value = true
  try {
    const params: any = { page: 1, page_size: 20 }
    if (activeTab.value !== 'all') params.status = activeTab.value
    const res: any = await getOrders(params)
    orders.value = res.items
  } finally {
    loading.value = false
  }
}

onMounted(fetchOrders)
</script>

<style scoped lang="scss">
.page-title { margin-bottom: 16px; }
.order-card {
  background: #fff;
  border-radius: var(--radius-md);
  margin-bottom: 12px;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition: box-shadow 0.2s;
  &:hover { box-shadow: var(--shadow-md); }
}
.order-header {
  display: flex;
  gap: 16px;
  padding: 12px 20px;
  background: #fafafa;
  font-size: 13px;
  color: var(--text-secondary);
}
.order-body {
  display: flex;
  justify-content: space-between;
  padding: 16px 20px;
}
.items { display: flex; gap: 16px; }
.item { display: flex; gap: 10px; }
.item img { width: 72px; height: 72px; border-radius: 8px; object-fit: cover; }
.item-info { font-size: 13px; }
.qty { color: var(--text-secondary); }
.order-total { text-align: right; align-self: center; }
.amount { margin-top: 8px; font-size: 16px; }
</style>
