<template>
  <div class="order-detail" v-if="order">
    <div class="title-row">
      <el-button text @click="goBack" class="back-btn">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2 class="page-title">订单详情</h2>
    </div>
    <el-steps :active="stepActive" finish-status="success" align-center class="steps">
      <el-step title="提交订单" />
      <el-step title="付款" />
      <el-step title="发货" />
      <el-step title="完成" />
    </el-steps>

    <div class="card">
      <h3>收货信息</h3>
      <div class="info-row">
        <span class="receiver">{{ order.receiver }}</span>
        <span class="phone">{{ order.phone }}</span>
        <el-tag :type="statusType(order.status)" size="small">{{ statusText(order) }}</el-tag>
      </div>
      <div class="info-row text-secondary">{{ order.address }}</div>
    </div>

    <div class="card">
      <h3>商品清单</h3>
      <el-table :data="order.items" style="width: 100%">
        <el-table-column label="商品">
          <template #default="{ row }">
            <div class="product-cell">
              <img :src="row.main_image || '/static/images/default.svg'" @error="onImgError" />
              <div>
                <div>{{ row.product_name }}</div>
                <el-tag size="small" type="info">{{ formatSpec(row.sku_spec) }}</el-tag>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="单价" width="120">
          <template #default="{ row }">¥{{ row.price }}</template>
        </el-table-column>
        <el-table-column label="数量" width="100">
          <template #default="{ row }">{{ row.quantity }}</template>
        </el-table-column>
        <el-table-column label="小计" width="120">
          <template #default="{ row }"><span class="price">¥{{ row.subtotal }}</span></template>
        </el-table-column>
      </el-table>
    </div>

    <div class="card">
      <h3>订单信息</h3>
      <div class="info-grid">
        <div><span class="label">订单编号：</span>{{ order.order_no }}</div>
        <div><span class="label">下单时间：</span>{{ formatDate(order.created_at) }}</div>
        <div><span class="label">支付时间：</span>{{ formatDate(order.paid_at) }}</div>
        <div><span class="label">发货时间：</span>{{ formatDate(order.shipped_at) }}</div>
        <div v-if="order.tracking_no"><span class="label">物流单号：</span>{{ order.tracking_no }}</div>
        <div><span class="label">订单备注：</span>{{ order.remark || '无' }}</div>
        <div><span class="label">支付方式：</span>在线支付</div>
      </div>
    </div>

    <div class="card summary">
      <div class="row">商品总额：<span>¥{{ order.total_amount }}</span></div>
      <div class="row">运费：<span>¥0.00</span></div>
      <div class="row total">实付金额：<span class="price big">¥{{ order.pay_amount ?? order.total_amount }}</span></div>
      <div class="actions">
        <el-button v-if="order.status === 1" type="primary" size="large" @click="pay">立即支付</el-button>
        <el-button v-if="[1, 2].includes(order.status)" size="large" @click="cancel">取消订单</el-button>
        <el-button v-if="order.status === 4" type="primary" size="large" @click="confirm">确认收货</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import { getOrderDetail, payOrder, cancelOrder, confirmOrder, formatSpec } from '@/api/modules'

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

const route = useRoute()
const router = useRouter()
const order = ref<any>(null)

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push('/orders')
  }
}

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

const stepActive = computed(() => {
  const s = order.value?.status
  if (s === 1) return 1            // 待支付
  if (s === 2 || s === 3) return 2 // 已支付/待发货
  if (s === 4 || s === 5) return 3 // 已发货/运输中
  if (s === 6) return 4            // 已完成
  return 0                         // 取消/退款等
})

function statusText(row: any) {
  return row?.status_text || STATUS_MAP[row?.status] || '未知'
}
function statusType(s: number) {
  return STATUS_TYPE[s] ?? ''
}
function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '-' }

async function load() {
  order.value = await getOrderDetail(Number(route.params.id))
}

async function pay() {
  await payOrder(order.value.id)
  ElMessage.success('支付成功')
  load()
}

async function cancel() {
  await ElMessageBox.confirm('确定取消该订单？', '提示', { type: 'warning' })
  await cancelOrder(order.value.id)
  ElMessage.success('已取消')
  load()
}

async function confirm() {
  await ElMessageBox.confirm('确认已收到商品？', '提示', { type: 'warning' })
  await confirmOrder(order.value.id)
  ElMessage.success('已确认收货')
  load()
}

onMounted(load)
</script>

<style scoped lang="scss">
.title-row { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.title-row .page-title { margin: 0; }
.back-btn { padding: 8px 12px; font-size: 15px; }
.steps { margin-bottom: 24px; }
.card { background: #fff; border-radius: var(--radius-md); padding: 20px; margin-bottom: 16px; box-shadow: var(--shadow-sm); h3 { margin-bottom: 16px; } }
.info-row { padding: 4px 0; display: flex; align-items: center; gap: 12px; }
.receiver { font-weight: 600; font-size: 16px; }
.text-secondary { color: var(--text-secondary); }
.product-cell { display: flex; gap: 12px; align-items: center; }
.product-cell img { width: 60px; height: 60px; border-radius: 8px; object-fit: cover; }
.info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 24px; .label { color: var(--text-secondary); } }
.summary { text-align: right; }
.summary .row { padding: 6px 0; }
.summary .total { font-size: 18px; font-weight: 600; }
.price.big { font-size: 26px; }
.actions { margin-top: 16px; display: flex; gap: 12px; justify-content: flex-end; }
</style>
