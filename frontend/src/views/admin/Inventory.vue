<template>
  <div class="admin-page">
    <h2 class="title">库存管理</h2>
    <el-alert v-if="warning.length" type="warning" :closable="false" style="margin-bottom: 16px">
      <template #title>有 {{ warning.length }} 个 SKU 库存预警（库存 ≤ 预警值）</template>
    </el-alert>
    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="商品名称/SKU" style="width: 240px" @keyup.enter="fetch" />
      <el-button type="primary" @click="fetch">查询</el-button>
      <el-button @click="showLogs = true">出入库记录</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe>
      <el-table-column prop="id" label="SKU ID" width="80" />
      <el-table-column prop="product_name" label="商品名称" show-overflow-tooltip />
      <el-table-column prop="spec_value" label="规格" width="120" />
      <el-table-column prop="price" label="价格" width="100">
        <template #default="{ row }">¥{{ row.price }}</template>
      </el-table-column>
      <el-table-column label="库存" width="120">
        <template #default="{ row }">
          <el-tag :type="row.stock <= row.warning_stock ? 'danger' : 'success'">{{ row.stock }}</el-tag>
          <span class="warning" v-if="row.stock <= row.warning_stock">预警值 {{ row.warning_stock }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="sold_count" label="已售" width="90" />
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button size="small" @click="openAdjust(row)">调整库存</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" @current-change="fetch" />

    <el-dialog v-model="adjustVisible" title="调整库存" width="420px">
      <el-form label-width="80px">
        <el-form-item label="当前库存">{{ current?.stock }}</el-form-item>
        <el-form-item label="调整类型">
          <el-radio-group v-model="adjustType">
            <el-radio :value="1">入库</el-radio>
            <el-radio :value="2">出库</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="adjustQty" :min="1" />
        </el-form-item>
        <el-form-item label="备注"><el-input v-model="adjustRemark" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adjustVisible = false">取消</el-button>
        <el-button type="primary" @click="doAdjust">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showLogs" title="出入库记录" width="700px">
      <el-table :data="logs" stripe>
        <el-table-column prop="sku_id" label="SKU" width="80" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.change_type === 1 ? 'success' : 'danger'">{{ row.change_type === 1 ? '入库' : '出库' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="change_qty" label="数量" width="90" />
        <el-table-column prop="before_stock" label="调整前" width="90" />
        <el-table-column prop="after_stock" label="调整后" width="90" />
        <el-table-column prop="reason" label="原因" show-overflow-tooltip />
        <el-table-column label="时间" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api/modules'

const list = ref<any[]>([])
const warning = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = 15
const total = ref(0)
const keyword = ref('')
const current = ref<any>(null)
const adjustVisible = ref(false)
const adjustType = ref(1)
const adjustQty = ref(1)
const adjustRemark = ref('')
const showLogs = ref(false)
const logs = ref<any[]>([])

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (keyword.value) params.keyword = keyword.value
    const [res, warn] = await Promise.all([adminApi.getInventory(params), adminApi.getWarningList()])
    list.value = (res as any).items
    total.value = (res as any).total
    warning.value = warn as any
  } finally { loading.value = false }
}

function openAdjust(row: any) {
  current.value = row
  adjustType.value = 1
  adjustQty.value = 1
  adjustRemark.value = ''
  adjustVisible.value = true
}

async function doAdjust() {
  await adminApi.adjustStock(current.value.id, {
    change_type: adjustType.value,
    change_qty: adjustQty.value,
    reason: adjustRemark.value,
  })
  ElMessage.success('调整成功')
  adjustVisible.value = false
  fetch()
}

async function fetchLogs() {
  const res: any = await adminApi.getInventoryLogs({ page: 1, page_size: 50 })
  logs.value = res.items || []
}

function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
.warning { color: #e74c3c; font-size: 12px; margin-left: 8px; }
</style>
