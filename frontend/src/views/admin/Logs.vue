<template>
  <div class="admin-page">
    <h2 class="title">操作日志</h2>
    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="操作人/模块" style="width: 220px" @keyup.enter="fetch" />
      <el-select v-model="module" placeholder="模块" clearable style="width: 140px" @change="fetch">
        <el-option label="商品" value="products" />
        <el-option label="订单" value="orders" />
        <el-option label="用户" value="users" />
        <el-option label="库存" value="inventory" />
        <el-option label="秒杀" value="seckill" />
        <el-option label="分类" value="categories" />
        <el-option label="评价" value="reviews" />
        <el-option label="角色" value="roles" />
      </el-select>
      <el-button type="primary" @click="fetch">查询</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="操作人" width="110" />
      <el-table-column prop="module" label="模块" width="100">
        <template #default="{ row }"><el-tag size="small">{{ moduleCn(row.module) }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="action" label="操作" width="130" />
      <el-table-column prop="target" label="对象" width="110" />
      <el-table-column prop="description" label="描述" show-overflow-tooltip />
      <el-table-column label="结果" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.result === 'success' ? 'success' : 'danger'">
            {{ row.result === 'success' ? '成功' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="时间" width="160">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" @current-change="fetch" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/modules'

const list = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = 15
const total = ref(0)
const keyword = ref('')
const module = ref('')

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (keyword.value) params.keyword = keyword.value
    if (module.value) params.module = module.value
    const res: any = await adminApi.getLogs(params)
    list.value = res.items
    total.value = res.total
  } finally { loading.value = false }
}

function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

const MODULE_CN: Record<string, string> = {
  products: '商品', categories: '分类', inventory: '库存', orders: '订单',
  users: '用户', roles: '角色', reviews: '评价', logs: '日志',
  seckill: '秒杀', dashboard: '仪表盘', auth: '认证',
}
function moduleCn(m: string) { return MODULE_CN[m] || m || '-' }

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
</style>
