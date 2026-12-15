<template>
  <div class="cart-page">
    <h2 class="page-title">购物车</h2>
    <div v-if="cartStore.items.length" class="cart-content">
      <el-table :data="cartStore.items" style="width: 100%" @selection-change="onSelectionChange">
        <el-table-column type="selection" width="50" :selectable="(row: any) => row.stock > 0" />
        <el-table-column label="商品">
          <template #default="{ row }">
            <div class="product-cell">
              <img :src="row.main_image || placeholder" />
              <div class="p-info">
                <div class="p-name">{{ row.product_name }}</div>
                <el-tag size="small" type="info">{{ row.spec_value }}</el-tag>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="单价" width="120">
          <template #default="{ row }">
            <span class="price">¥{{ row.price }}</span>
          </template>
        </el-table-column>
        <el-table-column label="数量" width="150">
          <template #default="{ row }">
            <el-input-number v-model="row.quantity" :min="1" :max="row.stock" @change="updateQty(row)" />
          </template>
        </el-table-column>
        <el-table-column label="小计" width="120">
          <template #default="{ row }">
            <span class="price">¥{{ (row.price * row.quantity).toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button type="danger" text @click="cartStore.remove(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="cart-footer">
        <span class="total">合计：<span class="price big">¥{{ selectedAmount.toFixed(2) }}</span></span>
        <el-button type="primary" size="large" :disabled="!selectedCount" @click="checkout">
          去结算 ({{ selectedCount }})
        </el-button>
      </div>
    </div>
    <el-empty v-else description="购物车空空如也">
      <el-button type="primary" @click="$router.push('/')">去逛逛</el-button>
    </el-empty>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useCartStore } from '@/stores/cart'
import { updateCart } from '@/api/modules'

const router = useRouter()
const cartStore = useCartStore()
const selectedRows = ref<any[]>([])
const placeholder = '/static/images/default.svg'

function onImgError(e: any) {
  e.target.src = placeholder
}

const selectedCount = computed(() => selectedRows.value.reduce((s, r) => s + r.quantity, 0))
const selectedAmount = computed(() =>
  selectedRows.value.reduce((s, r) => s + r.price * r.quantity, 0)
)

function onSelectionChange(rows: any[]) {
  selectedRows.value = rows
  // 同步选中状态到 store，供结算页使用
  const selectedIds = new Set(rows.map((r) => r.id))
  cartStore.items.forEach((item) => {
    item.selected = selectedIds.has(item.id)
  })
}

async function updateQty(row: any) {
  await cartStore.update(row.id, { quantity: row.quantity, selected: true })
}

async function checkout() {
  if (!selectedRows.value.length) {
    ElMessage.warning('请选择商品')
    return
  }
  // 同步选中状态到后端，否则 createOrder 查不到 selected=true 的商品
  const selectedIds = new Set(selectedRows.value.map((r) => r.id))
  await Promise.all(
    cartStore.items.map((item) =>
      updateCart(item.id, { selected: selectedIds.has(item.id) })
    )
  )
  await cartStore.fetchCart()
  router.push({ path: '/order/confirm' })
}
</script>

<style scoped lang="scss">
.page-title { margin-bottom: 16px; }
.cart-content { background: #fff; border-radius: var(--radius-md); padding: 16px; }
.product-cell { display: flex; gap: 12px; align-items: center; }
.product-cell img { width: 72px; height: 72px; border-radius: 8px; object-fit: cover; }
.p-name { font-size: 14px; margin-bottom: 4px; }
.cart-footer {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  padding: 16px;
  background: #fafafa;
  border-radius: 8px;
  justify-content: flex-end;
}
.total { font-size: 16px; }
.price.big { font-size: 24px; font-weight: 700; }
</style>
