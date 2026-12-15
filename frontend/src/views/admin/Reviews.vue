<template>
  <div class="admin-page">
    <h2 class="title">评价管理</h2>
    <div class="filter-bar">
      <el-select v-model="status" placeholder="状态" clearable style="width: 130px" @change="fetch">
        <el-option label="待审核" :value="0" />
        <el-option label="已通过" :value="1" />
        <el-option label="已拒绝" :value="2" />
      </el-select>
      <el-button type="primary" @click="fetch">查询</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="product_name" label="商品" show-overflow-tooltip />
      <el-table-column prop="username" label="用户" width="120" />
      <el-table-column label="评分" width="160">
        <template #default="{ row }"><el-rate :model-value="row.rating" disabled /></template>
      </el-table-column>
      <el-table-column prop="content" label="评价内容" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : row.status === 2 ? 'danger' : 'warning'">
            {{ ['待审核', '已通过', '已拒绝'][row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <!-- 待审核：可通过 / 拒绝 -->
          <template v-if="row.status === 0">
            <el-button size="small" type="success" @click="audit(row, 1)">通过</el-button>
            <el-button size="small" type="danger" @click="audit(row, 2)">拒绝</el-button>
          </template>
          <!-- 已通过：可隐藏（下架） -->
          <el-button v-else-if="row.status === 1" size="small" type="warning" @click="audit(row, 0)">隐藏</el-button>
          <!-- 已拒绝：可恢复通过 -->
          <el-button v-else size="small" type="success" @click="audit(row, 1)">恢复通过</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" @current-change="fetch" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api/modules'

const list = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = 15
const total = ref(0)
const status = ref<number | null>(null)

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (status.value !== null) params.status = status.value
    const res: any = await adminApi.getAdminReviews(params)
    list.value = res.items
    total.value = res.total
  } finally { loading.value = false }
}

async function audit(row: any, st: number) {
  await adminApi.updateReviewStatus(row.id, st)
  ElMessage.success({ 0: '已隐藏', 1: '已通过', 2: '已拒绝' }[st] || '操作成功')
  fetch()
}

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
</style>
