<template>
  <div class="search-page">
    <div class="title-row">
      <el-button text @click="goBack" class="back-btn">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2 class="page-title">搜索：{{ keyword }}</h2>
    </div>
    <div class="filter-bar">
      <el-radio-group v-model="sort" @change="fetchList">
        <el-radio-button value="default">综合</el-radio-button>
        <el-radio-button value="sold_count">销量</el-radio-button>
        <el-radio-button value="price">价格</el-radio-button>
      </el-radio-group>
    </div>
    <div class="product-grid" v-loading="loading">
      <div v-for="p in products" :key="p.id" class="product-card" @click="$router.push(`/product/${p.id}`)">
        <img :src="p.main_image || placeholder" />
        <div class="info">
          <div class="name">{{ p.name }}</div>
          <div class="price">¥{{ p.price }}</div>
        </div>
      </div>
      <el-empty v-if="!loading && !products.length" description="没有找到相关商品" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { searchProducts } from '@/api/modules'
import { ArrowLeft } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/')
}

const keyword = ref(route.query.keyword as string)
const products = ref<any[]>([])
const loading = ref(false)
const sort = ref('default')
const placeholder = '/static/images/default.svg'

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

async function fetchList() {
  if (!keyword.value) return
  loading.value = true
  try {
    const params: any = { keyword: keyword.value }
    if (sort.value !== 'default') params.sort = sort.value
    const res: any = await searchProducts(params)
    products.value = res.items || []
  } finally {
    loading.value = false
  }
}

onMounted(fetchList)
watch(() => route.query.keyword, (k) => { keyword.value = k as string; fetchList() })
</script>

<style scoped lang="scss">
.page-title { margin-bottom: 16px; }
.title-row { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.title-row .page-title { margin: 0; }
.back-btn { padding: 8px 12px; font-size: 15px; }
.filter-bar { margin-bottom: 16px; background: #fff; padding: 12px 16px; border-radius: var(--radius-md); }
.product-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
</style>
