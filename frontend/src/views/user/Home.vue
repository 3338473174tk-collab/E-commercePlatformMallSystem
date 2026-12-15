<template>
  <div class="home">
    <!-- 轮播 Banner -->
    <el-carousel height="320px" class="banner">
      <el-carousel-item v-for="b in banners" :key="b.id">
        <div class="banner-item" :style="{ background: b.bg }">
          <div class="banner-text">
            <h2>{{ b.title }}</h2>
            <p>{{ b.desc }}</p>
          </div>
        </div>
      </el-carousel-item>
    </el-carousel>

    <!-- 分类导航（扁平：顶级 + 二级标签条） -->
    <div class="section category-section" v-if="categories.length">
      <h3 class="section-title">商品分类</h3>
      <div class="category-wrap">
        <!-- 顶级分类 + 子分类标签 -->
        <template v-for="cat in categories" :key="cat.id">
          <div
            class="category-top"
            @click="$router.push({ path: '/products', query: { category_id: cat.id } })"
          >
            {{ cat.name }}
          </div>
          <div class="category-children" v-if="cat.children && cat.children.length">
            <div
              v-for="sub in cat.children"
              :key="sub.id"
              class="category-sub"
              @click.stop="$router.push({ path: '/products', query: { category_id: sub.id } })"
            >{{ sub.name }}</div>
          </div>
        </template>
      </div>
    </div>

    <!-- 秒杀专区 -->
    <div class="section">
      <div class="section-header">
        <h3 class="section-title"><el-icon color="#e74c3c"><Lightning /></el-icon> 限时秒杀</h3>
        <router-link to="/seckill" class="more">查看更多</router-link>
      </div>
      <div class="product-grid" v-if="seckillProducts.length">
        <div v-for="p in seckillProducts" :key="p.id" class="product-card" @click="$router.push(`/product/${p.product_id}`)">
          <el-tag type="danger" size="small" class="seckill-tag">秒杀</el-tag>
          <div class="img-wrap">
            <img :src="p.main_image" @error="onImgError" />
          </div>
          <div class="info">
            <div class="name">{{ p.product_name }}</div>
            <div class="price-row">
              <span class="price">¥{{ p.seckill_price }}</span>
              <span class="origin-price" v-if="p.original_price">¥{{ p.original_price }}</span>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无秒杀活动" />
    </div>

    <!-- 热门商品 -->
    <div class="section">
      <h3 class="section-title">热门推荐</h3>
      <div class="product-grid">
        <div v-for="p in products" :key="p.id" class="product-card" @click="$router.push(`/product/${p.id}`)">
          <div class="img-wrap">
            <img :src="p.main_image" @error="onImgError" />
          </div>
          <div class="info">
            <div class="name">{{ p.name }}</div>
            <div class="price-row">
              <span class="price">¥{{ p.price }}</span>
              <span class="sales">已售 {{ p.sales || 0 }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getProducts, getCategories, getSeckillActivities } from '@/api/modules'

const categories = ref<any[]>([])
const products = ref<any[]>([])
const seckillProducts = ref<any[]>([])

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

const banners = [
  { id: 1, title: '新春大促', desc: '全场低至 5 折起', bg: 'linear-gradient(135deg, #e74c3c, #c0392b)' },
  { id: 2, title: '聚宝精选', desc: '高品质商品 限时特惠', bg: 'linear-gradient(135deg, #d4af37, #b8860b)' },
  { id: 3, title: '新品首发', desc: '抢先体验 尊享好礼', bg: 'linear-gradient(135deg, #9b59b6, #8e44ad)' },
]

onMounted(async () => {
  const [cats, prods, seckills] = await Promise.all([
    getCategories(),
    getProducts({ page: 1, page_size: 12, sort: 'sold_count', order: 'desc' }),
    getSeckillActivities().catch(() => []),
  ])
  categories.value = cats as any
  products.value = (prods as any).items
  // 秒杀接口返回活动数组（拦截器已解包）；取第一个「进行中」(status===1) 的活动
  const actList = Array.isArray(seckills) ? seckills : ((seckills as any).items || [])
  const running = (actList as any[]).find(a => a.status === 1)
  seckillProducts.value = running?.items?.slice(0, 4) || []
})
</script>

<style scoped lang="scss">
.banner {
  border-radius: var(--radius-lg);
  overflow: hidden;
  margin-bottom: 24px;
}
.banner-item {
  height: 100%;
  display: flex;
  align-items: center;
  padding: 0 60px;
  color: #fff;
}
.banner-text h2 { font-size: 36px; margin-bottom: 12px; }
.banner-text p { font-size: 18px; opacity: 0.9; }

.section { margin-bottom: 32px; }

.section-title {
  font-size: 20px;
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  .section-title { margin: 0; }
  .more {
    color: var(--text-secondary);
    font-size: 14px;
    &:hover { color: var(--primary-color); }
  }
}

/* ---- 分类区：顶级 + 子级标签条 ---- */
.category-section .section-title { margin-bottom: 12px; }
.category-wrap {
  background: #fff;
  border-radius: var(--radius-md);
  padding: 16px 20px;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  line-height: 2;
}
.category-top {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  padding: 4px 2px;
  cursor: pointer;
  position: relative;
  transition: color 0.2s;
  white-space: nowrap;
  &:hover { color: var(--primary-color); }
}
.category-sub {
  font-size: 13px;
  color: var(--text-secondary);
  padding: 4px 10px;
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.2s;
  background: #f5f6fa;
  &:hover {
    background: var(--primary-color);
    color: #fff;
  }
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}
.seckill-tag {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 1;
}
.product-card {
  position: relative;
  background: #fff;
  border-radius: var(--radius-md);
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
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
}
.price-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
}
.origin-price {
  color: var(--text-light);
  font-size: 12px;
  text-decoration: line-through;
}
.sales {
  color: var(--text-light);
  font-size: 12px;
}
</style>
