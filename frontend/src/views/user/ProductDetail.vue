<template>
  <div class="product-detail" v-if="product">
    <div class="top-bar">
      <el-button text @click="goBack" class="back-btn">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
    </div>
    <el-breadcrumb separator="/" class="breadcrumb">
      <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
      <el-breadcrumb-item :to="{ path: '/products', query: fromCategoryId ? { category_id: fromCategoryId } : {} }">
        {{ fromCategoryName || '商品列表' }}
      </el-breadcrumb-item>
      <el-breadcrumb-item>{{ product.name }}</el-breadcrumb-item>
    </el-breadcrumb>

    <div class="main-card">
      <div class="gallery">
        <div class="main-img-wrap">
          <el-image
            :src="currentImage"
            fit="cover"
            class="main-img"
            :preview-src-list="gallery"
            :initial-index="gallery.indexOf(currentImage)"
          />
        </div>
        <div class="thumb-list" v-if="gallery.length > 1">
          <div
            v-for="(img, idx) in gallery"
            :key="idx"
            :class="['thumb-item', { active: img === currentImage }]"
            @click="currentImage = img"
          >
            <el-image :src="img" fit="cover" class="thumb" />
          </div>
        </div>
      </div>
      <div class="info">
        <h1 class="name">{{ product.name }}</h1>
        <p class="subtitle">{{ product.subtitle }}</p>
        <div class="price-box">
          <span class="price-label">现价</span>
          <span class="price">¥{{ selectedSku?.price ?? product.price }}</span>
          <span class="original" v-if="product.original_price">¥{{ product.original_price }}</span>
        </div>
        <div class="meta-row">
          <span>销量 {{ product.sales }}</span>
          <span :class="{ 'out-of-stock': outOfStock }">
            {{ outOfStock ? '库存不足' : ('库存 ' + currentStock) }}
          </span>
        </div>

        <!-- 规格选择：按维度分开渲染 -->
        <div class="sku-section" v-if="specDimensions.length">
          <div class="sku-label">规格选择</div>
          <div v-for="dim in specDimensions" :key="dim.name" class="spec-dim">
            <span class="dim-name">{{ dim.name }}</span>
            <div class="dim-values">
              <el-tag
                v-for="val in dim.values"
                :key="val"
                :type="selectedSpecs[dim.name] === val ? 'danger' : 'info'"
                :effect="selectedSpecs[dim.name] === val ? 'dark' : 'plain'"
                :class="['dim-tag', { disabled: !canUseValue(dim.name, val) }]"
                @click="toggleSpec(dim.name, val)"
              >
                {{ val }}
              </el-tag>
            </div>
          </div>
          <!-- 显示当前已选规格组合 -->
          <div class="selected-combo" v-if="selectedSpecText">
            已选：<span class="combo-text">{{ selectedSpecText }}</span>
          </div>
          <div class="selected-combo" v-else-if="specDimensions.length">
            请选择完整规格
          </div>
        </div>

        <div class="quantity-row">
          <span class="qty-label">数量</span>
          <el-input-number
            v-model="quantity"
            :min="1"
            :max="Math.max(1, selectedSku?.stock ?? product?.stock ?? 1)"
          />
        </div>

        <div class="actions">
          <el-button
            type="primary"
            size="large"
            :disabled="!selectedSku || outOfStock"
            @click="handleBuy"
          >
            {{ outOfStock ? '库存不足' : '立即购买' }}
          </el-button>
          <el-button
            size="large"
            :disabled="!selectedSku || outOfStock"
            @click="handleAddCart"
          >
            <el-icon><ShoppingCart /></el-icon> 加入购物车
          </el-button>
        </div>
      </div>
    </div>

    <el-tabs class="detail-tabs">
      <el-tab-pane label="商品详情" name="desc">
        <div class="desc" v-html="product.description || '暂无描述'"></div>
      </el-tab-pane>
      <el-tab-pane label="商品评价" name="reviews">
        <ReviewList :product-id="product.id" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import { getProductDetail, getCategories } from '@/api/modules'
import { useUserStore } from '@/stores/user'
import { useCartStore } from '@/stores/cart'
import ReviewList from '@/components/ReviewList.vue'

const route = useRoute()
const router = useRouter()

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/')
}

const userStore = useUserStore()
const cartStore = useCartStore()

// 记录来源分类（从列表页跳转时带过来的 category_id）
const fromCategoryId = computed(() =>
  route.query.category_id ? Number(route.query.category_id) : null
)
const fromCategoryName = ref('')
async function resolveCategoryName() {
  if (!fromCategoryId.value) return
  try {
    const tree = (await getCategories()) as any[]
    const findName = (nodes: any[]): string | null => {
      for (const n of nodes) {
        if (n.id === fromCategoryId.value) return n.name
        if (n.children?.length) {
          const r = findName(n.children)
          if (r) return r
        }
      }
      return null
    }
    const name = findName(tree)
    if (name) fromCategoryName.value = name
  } catch { /* ignore */ }
}

const product = ref<any>(null)
const skus = ref<any[]>([])
const quantity = ref(1)

// 主图 + 轮播图 组成画廊
const gallery = computed(() => {
  if (!product.value) return ['/static/images/default.svg']
  const main = product.value.main_image || '/static/images/default.svg'
  let extra: string[] = []
  if (product.value.images) {
    try { extra = JSON.parse(product.value.images) } catch { /* ignore */ }
  }
  return [main, ...extra.filter((u: string) => u && u !== main)]
})

// 当前选中显示的图片
const currentImage = ref('')

// 当前每个规格维度选中的值，如 { "颜色": "曜石黑", "容量": "128GB" }
const selectedSpecs = reactive<Record<string, string>>({})

// 选中的 SKU ID（用于购物车/购买）
const selectedSkuId = ref<number | null>(null)

/**
 * 从所有 SKU 的 spec_json 中提取出各维度及其全部可选值。
 * 例：SKUs = [{颜色:黑, 容量:128}, {颜色:白, 容量:256}]
 *     → [{name:"颜色", values:["黑","白"]}, {name:"容量", values:["128","256"]}]
 */
const specDimensions = computed(() => {
  const dimMap = new Map<string, Set<string>>()
  for (const sku of skus.value) {
    let json: any
    try {
      json = JSON.parse(sku.spec_json || '{}')
    } catch {
      continue
    }
    for (const [key, val] of Object.entries(json)) {
      if (!dimMap.has(key)) dimMap.set(key, new Set())
      dimMap.get(key)!.add(String(val))
    }
  }
  return Array.from(dimMap.entries()).map(([name, set]) => ({
    name,
    values: Array.from(set),
  }))
})

/** 根据已选规格，找出匹配的 SKU（所有维度值都要对应上） */
const selectedSku = computed(() => {
  if (!skus.value.length) return null
  // 没有任何维度 → 单 SKU 直接用
  if (!specDimensions.value.length) return skus.value[0]
  // 每个选中维度都要匹配
  const matched = skus.value.find((sku) => {
    let json: any
    try {
      json = JSON.parse(sku.spec_json || '{}')
    } catch {
      return false
    }
    return specDimensions.value.every((dim) => {
      const chosen = selectedSpecs[dim.name]
      if (!chosen) return true   // 未选的维度视为通配
      return String(json[dim.name]) === chosen
    })
  })
  return matched || null
})

/** 当前选中 SKU 的库存 */
const currentStock = computed(() => selectedSku.value?.stock ?? product.value?.stock ?? 0)
/** 是否缺货 */
const outOfStock = computed(() => currentStock.value <= 0)

/** 选中规格组合的可读文本，如 "颜色: 曜石黑 / 容量: 128GB" */
const selectedSpecText = computed(() => {
  const parts = Object.entries(selectedSpecs)
    .filter(([, v]) => v)
    .map(([k, v]) => `${k}: ${v}`)
  return parts.join(' / ')
})

/**
 * 判断某个维度值选上后，是否还能匹配到任何 SKU。
 * 用于给不可能的组合显示 disabled 样式。
 */
function canUseValue(dimName: string, value: string): boolean {
  const testSpecs = { ...selectedSpecs, [dimName]: value }
  return skus.value.some((sku) => {
    let json: any
    try {
      json = JSON.parse(sku.spec_json || '{}')
    } catch {
      return false
    }
    return specDimensions.value.every((d) => {
      const v = testSpecs[d.name]
      if (!v) return true
      return String(json[d.name]) === v
    })
  })
}

/** 点击规格值：切换选中（互斥） */
function toggleSpec(dimName: string, value: string) {
  if (!canUseValue(dimName, value)) {
    ElMessage.warning('该规格暂无库存')
    return
  }
  // 同维度互斥
  selectedSpecs[dimName] = selectedSpecs[dimName] === value ? '' : value
}

// selectedSku 变化时同步 selectedSkuId
watch(selectedSku, (sku) => {
  selectedSkuId.value = sku?.id ?? null
}, { immediate: true })

async function load() {
  resolveCategoryName()
  const res: any = await getProductDetail(Number(route.params.id))
  product.value = res
  skus.value = res.skus || []

  // 初始化当前图片为画廊第一张
  currentImage.value = gallery.value[0] || '/static/images/default.svg'

  // 初始化选中第一个 SKU 的规格，让用户看到默认值
  if (skus.value.length && specDimensions.value.length) {
    const first = skus.value[0]
    try {
      const json = JSON.parse(first.spec_json || '{}')
      for (const dim of specDimensions.value) {
        selectedSpecs[dim.name] = String(json[dim.name] ?? '')
      }
    } catch { /* ignore */ }
  }
  selectedSkuId.value = skus.value[0]?.id ?? null
}

// 同组件复用场景：从 /product/2 跳转到 /product/3 时，onMounted 不会再触发，
// 需要监听路由参数变化重新拉数据，否则页面内容停留在旧商品上（"无法跳转"假象）
watch(
  () => route.params.id,
  (newId, oldId) => {
    if (newId && newId !== oldId) {
      // 重置选中规格，避免旧 SKU 状态污染新商品
      for (const k of Object.keys(selectedSpecs)) delete selectedSpecs[k]
      selectedSkuId.value = null
      quantity.value = 1
      load()
      // 回到顶部，让用户看到新商品头部信息
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
  }
)

function handleAddCart() {
  if (!userStore.isLoggedIn) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  if (!selectedSkuId.value) {
    ElMessage.warning('请先选择完整规格')
    return
  }
  cartStore.add(selectedSkuId.value, quantity.value).then(() => {
    ElMessage.success('已加入购物车')
  })
}

function handleBuy() {
  if (!userStore.isLoggedIn) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  if (!selectedSkuId.value) {
    ElMessage.warning('请先选择完整规格')
    return
  }
  const sku = product.value.skus.find((s: any) => s.id === selectedSkuId.value)
  router.push({
    path: '/order/confirm',
    query: {
      direct: 1,
      sku_id: selectedSkuId.value,
      quantity: quantity.value,
      product_id: product.value.id,
      product_name: product.value.name,
      main_image: product.value.main_image || '',
      price: sku?.price ?? product.value.price,
      spec_value: sku?.spec_value || '',
    },
  })
}

onMounted(load)
</script>

<style scoped lang="scss">
.top-bar { margin-bottom: 4px; }
.back-btn { padding: 8px 12px; font-size: 15px; }
.breadcrumb { margin-bottom: 16px; }

.main-card {
  display: flex;
  gap: 24px;
  background: #fff;
  padding: 24px;
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
}

.gallery {
  width: 420px;
  flex-shrink: 0;
  .main-img-wrap {
    width: 100%;
    aspect-ratio: 1/1;
    background: #f5f6fa;
    border-radius: var(--radius-md);
    overflow: hidden;
  }
  .main-img { width: 100%; height: 100%; display: block; }

  .thumb-list {
    display: flex;
    gap: 8px;
    margin-top: 12px;
    flex-wrap: wrap;
  }
  .thumb-item {
    width: 64px;
    height: 64px;
    border: 2px solid transparent;
    border-radius: 6px;
    overflow: hidden;
    cursor: pointer;
    transition: all 0.2s;
    background: #f5f6fa;
    .thumb { width: 100%; height: 100%; display: block; }
    &:hover { border-color: #409eff; }
    &.active { border-color: var(--primary-color); }
  }
}

.info { flex: 1; }

.name { font-size: 22px; margin-bottom: 8px; }
.subtitle { color: var(--text-secondary); margin-bottom: 16px; }

.price-box {
  background: linear-gradient(135deg, #fff5f5, #fff);
  padding: 16px;
  border-radius: var(--radius-md);
  margin-bottom: 16px;
  .price-label { color: var(--text-secondary); margin-right: 12px; }
  .price { font-size: 32px; color: var(--primary-color); font-weight: 700; }
  .original { color: var(--text-light); text-decoration: line-through; margin-left: 12px; }
}

.meta-row {
  display: flex;
  gap: 24px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}
.out-of-stock { color: var(--danger-color, #f56c6c); font-weight: 600; }

.sku-section { margin-bottom: 16px; }
.sku-label { margin-bottom: 12px; font-weight: 500; }

.spec-dim {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 10px;
}
.dim-name {
  color: var(--text-secondary);
  min-width: 64px;
  padding-top: 4px;
  font-size: 14px;
}
.dim-values {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.dim-tag {
  cursor: pointer;
  padding: 6px 14px;
  user-select: none;
}
.dim-tag.disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.selected-combo {
  margin-top: 10px;
  font-size: 13px;
  color: var(--text-secondary);
  .combo-text { color: var(--primary-color); font-weight: 500; }
}

.quantity-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.actions {
  display: flex;
  gap: 12px;
}

.detail-tabs {
  margin-top: 24px;
  background: #fff;
  padding: 16px;
  border-radius: var(--radius-md);
}

.desc {
  padding: 16px;
  line-height: 1.8;
  :deep(img) { max-width: 100%; }
}
</style>
