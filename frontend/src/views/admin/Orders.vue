<template>
  <div class="admin-page">
    <h2 class="title">订单管理</h2>
    <div class="filter-bar">
      <el-input v-model="orderNo" placeholder="订单号/收货人/手机号" style="width: 220px" clearable @keyup.enter="fetch" />
      <el-select v-model="status" placeholder="全部状态" clearable style="width: 140px" @change="fetch">
        <el-option v-for="(v, k) in STATUS_MAP" :key="k" :label="v" :value="Number(k)" />
      </el-select>
      <el-button type="primary" @click="fetch">查询</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe @row-click="openDetail">
      <el-table-column prop="order_no" label="订单号" width="200" />
      <el-table-column prop="username" label="用户" width="120" />
      <el-table-column label="金额" width="110">
        <template #default="{ row }">¥{{ row.total_amount }}</template>
      </el-table-column>
      <el-table-column label="件数" width="70">
        <template #default="{ row }">{{ row.total_count }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)">{{ statusText(row) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="下单时间" width="160">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="230">
        <template #default="{ row }">
          <div class="op-btns">
            <el-button size="small" @click.stop="openDetail(row)">详情</el-button>
            <el-button
              v-if="[2, 3].includes(row.status)"
              size="small" type="primary"
              @click.stop="ship(row)"
            >发货</el-button>
            <el-button
              v-if="[2, 3, 4, 5].includes(row.status)"
              size="small" type="warning"
              @click.stop="refund(row)"
            >退款</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      v-model:current-page="page" :page-size="pageSize" :total="total"
      layout="prev, pager, next" @current-change="fetch"
    />

    <el-dialog v-model="detailVisible" title="订单详情" width="720px">
      <div v-if="detail">
        <el-descriptions :column="2" border size="small" class="detail-desc">
          <el-descriptions-item label="订单号">{{ detail.order_no }}</el-descriptions-item>
          <el-descriptions-item label="订单状态">
            <el-tag :type="statusType(detail.status)">{{ statusText(detail) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="下单用户">{{ detail.username }}</el-descriptions-item>
          <el-descriptions-item label="下单时间">{{ formatDate(detail.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="收货人">{{ detail.receiver }}</el-descriptions-item>
          <el-descriptions-item label="联系电话">{{ detail.phone }}</el-descriptions-item>
          <el-descriptions-item label="收货地址" :span="2">{{ detail.address }}</el-descriptions-item>
          <el-descriptions-item label="物流单号" :span="2">{{ detail.tracking_no || '暂无' }}</el-descriptions-item>
          <el-descriptions-item label="订单备注" :span="2">{{ detail.remark || '无' }}</el-descriptions-item>
        </el-descriptions>
        <el-table :data="detail.items" size="small" style="margin: 12px 0">
          <el-table-column prop="product_name" label="商品" />
          <el-table-column label="规格" width="140">
            <template #default="{ row }">{{ formatSpec(row.sku_spec) }}</template>
          </el-table-column>
          <el-table-column prop="price" label="单价" width="90">
            <template #default="{ row }">¥{{ row.price }}</template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" width="70" />
          <el-table-column label="小计" width="100">
            <template #default="{ row }">¥{{ row.subtotal }}</template>
          </el-table-column>
        </el-table>
        <p class="detail-total">实付：<span class="price">¥{{ detail.pay_amount ?? detail.total_amount }}</span></p>
      </div>
    </el-dialog>

    <el-dialog v-model="shipVisible" title="订单发货" width="420px">
      <el-form label-width="90px">
        <el-form-item label="订单号">
          <span>{{ currentOrder?.order_no }}</span>
        </el-form-item>
        <el-form-item label="物流公司">
          <el-input v-model="shipForm.company" placeholder="如：顺丰速运" />
        </el-form-item>
        <el-form-item label="物流单号">
          <el-input v-model="shipForm.tracking_no" placeholder="请输入物流单号" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="shipVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!shipForm.tracking_no.trim()" @click="doShip">确认发货</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, formatSpec } from '@/api/modules'

// 订单状态：与后端 app.models.order 常量保持一致
// 1待支付 2已支付 3待发货 4已发货 5运输中 6已完成 7已取消 8退款中 9已退款 10售后中
const STATUS_MAP: Record<number, string> = {
  1: '待支付',
  2: '待发货',
  3: '待发货',
  4: '已发货',
  5: '运输中',
  6: '已完成',
  7: '已取消',
  8: '退款中',
  9: '已退款',
  10: '售后中',
}

const STATUS_TYPE: Record<number, '' | 'success' | 'warning' | 'info' | 'danger' | 'primary'> = {
  1: 'warning',   // 待支付-橙
  2: 'primary',   // 已支付-蓝
  3: 'primary',   // 待发货-蓝
  4: 'success',   // 已发货-绿
  5: 'success',   // 运输中-绿
  6: 'success',   // 已完成-绿
  7: 'info',      // 已取消-灰
  8: 'warning',   // 退款中-橙
  9: 'danger',    // 已退款-红
  10: 'warning',  // 售后中-橙
}

const list = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = 15
const total = ref(0)
const orderNo = ref('')
const status = ref<number | null>(null)
const detailVisible = ref(false)
const detail = ref<any>(null)
const shipVisible = ref(false)
const shipForm = reactive({ company: '', tracking_no: '' })
const currentOrder = ref<any>(null)

function statusText(row: any) {
  return row.status_text || STATUS_MAP[row.status] || '未知'
}
function statusType(s: number) {
  return STATUS_TYPE[s] ?? ''
}
function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (orderNo.value) params.keyword = orderNo.value
    if (status.value !== null) params.status = status.value
    const res: any = await adminApi.getAdminOrders(params)
    list.value = res.items
    total.value = res.total
  } finally { loading.value = false }
}

async function openDetail(row: any) {
  detail.value = await adminApi.getAdminOrderDetail(row.id)
  detailVisible.value = true
}

function ship(row: any) {
  currentOrder.value = row
  shipForm.company = ''
  shipForm.tracking_no = ''
  shipVisible.value = true
}

async function doShip() {
  // 后端仅接收物流单号，物流公司拼在单号前缀一并保存
  const trackingNo = shipForm.company.trim()
    ? `${shipForm.company.trim()}:${shipForm.tracking_no.trim()}`
    : shipForm.tracking_no.trim()
  await adminApi.shipOrder(currentOrder.value.id, { tracking_no: trackingNo })
  ElMessage.success('发货成功')
  shipVisible.value = false
  fetch()
}

async function refund(row: any) {
  await ElMessageBox.confirm('确定退款该订单？退款后将释放库存', '提示', { type: 'warning' })
  await adminApi.refundOrder(row.id)
  ElMessage.success('退款成功')
  fetch()
}

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }
.price { color: #e74c3c; font-weight: 600; }

/* 操作按钮：强制一行排列，不换行 */
.op-btns {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}
.op-btns .el-button {
  margin-left: 0;
  padding: 7px 12px;
}
.detail-desc { margin-top: 8px; }
.detail-total { text-align: right; font-size: 16px; }
</style>
