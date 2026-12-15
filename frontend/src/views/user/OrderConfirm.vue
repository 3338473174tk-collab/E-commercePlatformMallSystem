<template>
  <div class="order-confirm">
    <div class="title-row">
      <el-button text @click="goBack" class="back-btn">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2 class="page-title">确认订单</h2>
    </div>

    <!-- 收货地址 -->
    <div class="card">
      <h3>收货地址</h3>
      <el-radio-group v-model="selectedAddress" class="address-list">
        <el-radio
          v-for="addr in addresses"
          :key="addr.id"
          :value="addr.id"
          class="address-item"
        >
          <div class="addr-info">
            <span class="name">{{ addr.receiver_name }}</span>
            <span class="phone">{{ addr.phone }}</span>
            <el-tag v-if="addr.is_default" size="small" type="danger">默认</el-tag>
            <div class="detail">{{ addr.province }}{{ addr.city }}{{ addr.district }}{{ addr.detail }}</div>
          </div>
        </el-radio>
      </el-radio-group>
    </div>

    <!-- 商品清单 -->
    <div class="card">
      <h3>商品清单</h3>
      <el-table :data="orderItems" style="width: 100%">
        <el-table-column label="商品">
          <template #default="{ row }">
            <div class="product-cell">
              <img :src="row.main_image || '/static/images/default.svg'" @error="onImgError" />
              <div>
                <div>{{ row.product_name }}</div>
                <el-tag size="small" type="info">{{ row.spec_value }}</el-tag>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="单价" width="120">
          <template #default="{ row }"><span class="price">¥{{ row.price }}</span></template>
        </el-table-column>
        <el-table-column label="数量" width="100">
          <template #default="{ row }">{{ row.quantity }}</template>
        </el-table-column>
        <el-table-column label="小计" width="120">
          <template #default="{ row }"><span class="price">¥{{ (row.price * row.quantity).toFixed(2) }}</span></template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 备注 -->
    <div class="card">
      <h3>订单备注</h3>
      <el-input v-model="remark" type="textarea" :rows="2" placeholder="选填，给卖家留言" />
    </div>

    <!-- 结算 -->
    <div class="card summary">
      <div class="row">商品金额：<span class="price">¥{{ totalAmount.toFixed(2) }}</span></div>
      <div class="row">运费：<span>¥0.00</span></div>
      <div class="row total">应付总额：<span class="price big">¥{{ totalAmount.toFixed(2) }}</span></div>
      <el-button type="primary" size="large" :loading="submitting" @click="submit">提交订单</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import { getAddresses, createOrder, createDirectOrder } from '@/api/modules'
import { useCartStore } from '@/stores/cart'

const route = useRoute()
const router = useRouter()

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/')
}

const cartStore = useCartStore()

const addresses = ref<any[]>([])
const selectedAddress = ref<number | null>(null)
const remark = ref('')
const submitting = ref(false)
const directItems = ref<any[]>([])

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

const orderItems = computed(() => {
  if (route.query.direct) return directItems.value
  return cartStore.items.filter((i) => i.selected)
})

const totalAmount = computed(() =>
  orderItems.value.reduce((s, i) => s + i.price * i.quantity, 0)
)

onMounted(async () => {
  addresses.value = (await getAddresses()) as any
  const def = addresses.value.find((a) => a.is_default) || addresses.value[0]
  if (def) selectedAddress.value = def.id

  // 从购物车结算时，拉取最新购物车数据（含 selected 状态）
  if (!route.query.direct) {
    await cartStore.fetchCart()
  }

  if (route.query.direct) {
    // 直接购买：从商品详情页带过来完整商品信息
    directItems.value = [{
      sku_id: Number(route.query.sku_id),
      product_id: Number(route.query.product_id),
      product_name: route.query.product_name as string,
      main_image: (route.query.main_image as string) || '/static/images/default.svg',
      price: Number(route.query.price),
      spec_value: (route.query.spec_value as string) || '',
      quantity: Number(route.query.quantity || 1),
    }]
  }
})

async function submit() {
  if (!selectedAddress.value) {
    ElMessage.warning('请选择收货地址')
    return
  }
  submitting.value = true
  try {
    let res: any
    if (route.query.direct) {
      res = await createDirectOrder({
        address_id: selectedAddress.value,
        items: [{
          sku_id: Number(route.query.sku_id),
          quantity: Number(route.query.quantity || 1),
        }],
        remark: remark.value,
      })
    } else {
      res = await createOrder({ address_id: selectedAddress.value, remark: remark.value })
      cartStore.fetchCart()
    }
    ElMessage.success('订单创建成功')
    router.push(`/orders/${res.id}`)
  } catch (e: any) {
    ElMessage.error(e?.message || '下单失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped lang="scss">
.page-title { margin-bottom: 16px; }
.title-row { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.title-row .page-title { margin: 0; }
.back-btn { padding: 8px 12px; font-size: 15px; }
.card {
  background: #fff;
  border-radius: var(--radius-md);
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: var(--shadow-sm);
  h3 { margin-bottom: 16px; font-size: 16px; }
}
.address-list { display: flex; flex-direction: column; gap: 12px; }
.address-item { padding: 12px; border: 1px solid var(--border-color); border-radius: 8px; width: 100%; margin: 0; }
.addr-info .name { font-weight: 600; margin-right: 12px; }
.addr-info .phone { color: var(--text-secondary); margin-right: 12px; }
.detail { color: var(--text-secondary); margin-top: 4px; }
.product-cell { display: flex; gap: 12px; align-items: center; }
.product-cell img { width: 60px; height: 60px; border-radius: 8px; object-fit: cover; }
.summary { text-align: right; }
.summary .row { padding: 6px 0; font-size: 15px; }
.summary .total { font-size: 18px; font-weight: 600; }
.price.big { font-size: 26px; }
</style>
