<template>
  <div class="product-list">
    <div class="sidebar">
      <h3>商品分类</h3>
      <ul class="cat-list">
        <li :class="{ active: !query.category_id }" @click="setCategory(null)">全部商品</li>
        <li
          v-for="cat in categories"
          :key="cat.id"
          :class="{ active: query.category_id === cat.id }"
          @click="setCategory(cat.id)"
        >
          {{ cat.name }}
        </li>
      </ul>
    </div>
    <div class="content">
      <div class="filter-bar">
        <el-radio-group v-model="sort" @change="fetchList">
          <el-radio-button value="default">综合</el-radio-button>
          <el-radio-button value="sold_count">销量</el-radio-button>
          <el-radio-button value="price">价格</el-radio-button>
          <el-radio-button value="created_at">最新</el-radio-button>
        </el-radio-group>
        <el-select v-model="order" placeholder="排序" @change="fetchList" style="width: 100px">
          <el-option label="降序" value="desc" />
          <el-option label="升序" value="asc" />
        </el-select>
      </div>
      <div class="product-grid" v-loading="loading">
        <div
          v-for="p in products"
          :key="p.id"
          class="product-card"
          @click="$router.push({ path: `/product/${p.id}`, query: query.category_id ? { category_id: query.category_id } : {} })"
        >
          <div class="img-wrap">
            <img :src="p.main_image" @error="onImgError" />
          </div>
          <div class="info">
            <div class="name">{{ p.name }}</div>
            <div class="price">¥{{ p.price }}</div>
            <div class="meta">已售 {{ p.sales || 0 }} · 库存 {{ p.stock || 0 }}</div>
          </div>
        </div>
        <el-empty v-if="!loading && !products.length" description="暂无商品" />
      </div>
      <div class="pagination" v-if="total > pageSize">
        <el-pagination
          v-model:current-page="query.page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="fetchList"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getProducts, getCategories } from '@/api/modules'

const route = useRoute()
const categories = ref<any[]>([])
const products = ref<any[]>([])
const loading = ref(false)
const sort = ref('default')
const order = ref('desc')
const pageSize = 12
const total = ref(0)

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

const query = reactive({
  page: 1,
  page_size: pageSize,
  category_id: null as number | null,
  keyword: '',
  sort: '',
  order: 'desc',
})

function setCategory(id: number | null) {
  query.category_id = id
  query.page = 1
  fetchList()
}

async function fetchList() {
  loading.value = true
  try {
    const params: any = { page: query.page, page_size: query.page_size }
    if (query.category_id) params.category_id = query.category_id
    if (query.keyword) params.keyword = query.keyword
    if (sort.value !== 'default') {
      params.sort = sort.value
      params.order = order.value
    }
    const res: any = await getProducts(params)
    products.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  query.keyword = (route.query.keyword as string) || ''
  query.category_id = route.query.category_id ? Number(route.query.category_id) : null
  categories.value = (await getCategories()) as any
  fetchList()
})

watch(
  () => route.query,
  (q) => {
    query.keyword = (q.keyword as string) || ''
    query.category_id = q.category_id ? Number(q.category_id) : null
    query.page = 1
    fetchList()
  }
)
</script>

<style scoped lang="scss">
.product-list {
  display: flex;
  gap: 20px;
}

.sidebar {
  width: 200px;
  flex-shrink: 0;
  background: #fff;
  border-radius: var(--radius-md);
  padding: 16px;
  height: fit-content;
  box-shadow: var(--shadow-sm);

  h3 {
    font-size: 16px;
    margin-bottom: 12px;
  }
}

.cat-list {
  list-style: none;
  li {
    padding: 10px 12px;
    border-radius: var(--radius-sm);
    cursor: pointer;
    transition: all 0.2s;
    &:hover { background: #f5f6fa; }
    &.active {
      background: var(--primary-color);
      color: #fff;
    }
  }
}

.content {
  flex: 1;
  min-width: 0;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  background: #fff;
  padding: 12px 16px;
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.product-card {
  background: #fff;
  border-radius: var(--radius-md);
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: var(--shadow-sm);
  &:hover {
    transform: translateY(-3px);
    box-shadow: var(--shadow-md);
  }
  .img-wrap {
    width: 100%;
    aspect-ratio: 1/1;
    overflow: hidden;
    background: #f5f6fa;
    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.3s;
    }
    &:hover img { transform: scale(1.05); }
  }
  .info { padding: 12px; }
  .name {
    font-size: 14px;
    color: var(--text-primary);
    display: block;
    line-clamp: 2;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.4;
    min-height: 38px;
  }
  @supports not (line-clamp: 2) {
    .name {
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
  }
  .price { color: var(--primary-color); font-size: 18px; font-weight: 600; margin-top: 6px; }
}

.meta {
  color: var(--text-light);
  font-size: 12px;
  margin-top: 4px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 24px;
}
</style>
