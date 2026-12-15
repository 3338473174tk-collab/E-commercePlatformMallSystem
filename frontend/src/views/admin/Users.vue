<template>
  <div class="admin-page">
    <h2 class="title">用户管理</h2>
    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="搜索用户名/邮箱/手机号" style="width: 260px" clearable @keyup.enter="fetch" />
      <el-select v-model="status" placeholder="状态" clearable style="width: 120px" @change="fetch">
        <el-option label="正常" :value="1" />
        <el-option label="禁用" :value="0" />
      </el-select>
      <el-button type="primary" @click="fetch">查询</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column prop="phone" label="手机号" />
      <el-table-column label="角色">
        <template #default="{ row }">
          <template v-if="row.roles && row.roles.length">
            <el-tag
              v-for="r in row.roles"
              :key="r.code"
              size="small"
              :type="r.code === 'SUPER_ADMIN' ? 'danger' : r.code === 'CUSTOMER' ? 'info' : 'primary'"
              style="margin-right: 4px"
            >{{ r.name }}</el-tag>
          </template>
          <!-- 兜底：未分配任何角色时显示普通用户 -->
          <el-tag v-else size="small" type="info">普通用户</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">{{ row.status === 1 ? '正常' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120">
        <template #default="{ row }">
          <el-button size="small" :type="row.status === 1 ? 'danger' : 'success'" @click="toggle(row)">
            {{ row.status === 1 ? '禁用' : '启用' }}
          </el-button>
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
const keyword = ref('')
const status = ref<number | null>(null)

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (keyword.value) params.keyword = keyword.value
    if (status.value !== null) params.status = status.value
    const res: any = await adminApi.getUsers(params)
    list.value = res.items
    total.value = res.total
  } finally { loading.value = false }
}

async function toggle(row: any) {
  await adminApi.toggleUserStatus(row.id, row.status === 1 ? 0 : 1)
  ElMessage.success('操作成功')
  fetch()
}

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
</style>
