<template>
  <div class="seckill-page">
    <h2 class="page-title"><el-icon color="#e74c3c"><Lightning /></el-icon> 限时秒杀</h2>
    <div v-loading="loading">
      <div v-for="act in activities" :key="act.id" class="activity-card">
        <div class="act-header">
          <h3>{{ act.name }}</h3>
          <el-tag :type="act.status === 1 ? 'success' : 'info'">
            {{ act.status === 1 ? '进行中' : act.status === 0 ? '未开始' : '已结束' }}
          </el-tag>
          <span class="time">{{ formatDate(act.start_time) }} ~ {{ formatDate(act.end_time) }}</span>
        </div>
        <div class="item-grid">
          <div v-for="item in act.items" :key="item.id" class="seckill-item">
            <img :src="item.main_image" @error="onImgError" @click="$router.push(`/product/${item.product_id}`)" />
            <div class="info">
              <div class="name">{{ item.product_name }}</div>
              <div class="price-row">
                <span class="seckill-price">¥{{ item.seckill_price }}</span>
                <span class="original">¥{{ item.original_price }}</span>
              </div>
              <el-progress :percentage="soldPercent(item)" :stroke-width="6" />
              <el-button
                type="danger"
                size="small"
                :disabled="act.status !== 1 || item.remaining <= 0"
                @click="buy(act.id, item.sku_id)"
              >
                {{ item.remaining > 0 ? '立即抢购' : '已售罄' }}
              </el-button>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-if="!loading && !activities.length" description="暂无秒杀活动" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getSeckillActivities, seckillBuy } from '@/api/modules'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const activities = ref<any[]>([])
const loading = ref(false)

function onImgError(e: any) {
  e.target.src = '/static/images/default.svg'
}

function soldPercent(item: any) {
  const sold = (item.stock ?? 0) - (item.remaining ?? 0)
  return item.stock > 0 ? Math.round((sold / item.stock) * 100) : 0
}
function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

async function buy(activityId: number, skuId: number) {
  if (!userStore.isLoggedIn) {
    router.push('/login')
    return
  }
  try {
    const res: any = await seckillBuy(activityId, skuId)
    ElMessage.success('秒杀成功！')
    router.push(`/orders/${res.order_id}`)
  } catch {
    // 错误已在拦截器处理
  }
}

async function load() {
  loading.value = true
  try {
    const res: any = await getSeckillActivities()
    // 接口返回活动数组；前台仅展示「进行中」(status===1) 的活动
    const actList = Array.isArray(res) ? res : (res.items || [])
    activities.value = actList.filter((a: any) => a.status === 1)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped lang="scss">
.page-title { margin-bottom: 16px; display: flex; align-items: center; gap: 8px; }
.activity-card { background: #fff; border-radius: var(--radius-md); padding: 20px; margin-bottom: 16px; box-shadow: var(--shadow-sm); }
.act-header { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; h3 { margin: 0; } .time { color: var(--text-secondary); font-size: 13px; } }
.item-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.seckill-item { border: 1px solid var(--border-color); border-radius: var(--radius-md); overflow: hidden; }
.seckill-item img { width: 100%; height: 180px; object-fit: cover; cursor: pointer; }
.info { padding: 12px; }
.name { font-size: 14px; margin-bottom: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.price-row { display: flex; align-items: baseline; gap: 8px; margin-bottom: 8px; }
.seckill-price { font-size: 20px; color: var(--primary-color); font-weight: 700; }
.original { color: var(--text-light); text-decoration: line-through; font-size: 13px; }
</style>
