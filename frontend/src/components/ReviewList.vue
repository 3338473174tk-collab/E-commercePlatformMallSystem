<template>
  <div class="review-list">
    <div class="summary" v-if="summary">
      <div class="score">
        <span class="num">{{ summary.avg_rating.toFixed(1) }}</span>
        <el-rate :model-value="summary.avg_rating" disabled show-score text-color="#ff9900" />
        <span class="count">{{ summary.total }} 条评价</span>
      </div>
    </div>
    <el-table :data="reviews" v-loading="loading" stripe style="width: 100%">
      <el-table-column label="用户" width="120">
        <template #default="{ row }">
          <el-avatar :size="28">{{ row.username?.charAt(0) }}</el-avatar>
          <span style="margin-left: 8px">{{ row.username }}</span>
        </template>
      </el-table-column>
      <el-table-column label="评分" width="160">
        <template #default="{ row }">
          <el-rate :model-value="row.rating" disabled />
        </template>
      </el-table-column>
      <el-table-column prop="content" label="评价内容" />
      <el-table-column label="时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
    </el-table>
    <el-pagination
      v-model:current-page="page"
      :page-size="pageSize"
      :total="total"
      layout="prev, pager, next"
      class="pagination"
      @current-change="fetchReviews"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getReviews } from '@/api/modules'

const props = defineProps<{ productId: number }>()
const reviews = ref<any[]>([])
const summary = ref<any>(null)
const loading = ref(false)
const page = ref(1)
const pageSize = 10
const total = ref(0)

async function fetchReviews() {
  loading.value = true
  try {
    const res: any = await getReviews(props.productId, { page: page.value, page_size: pageSize })
    reviews.value = res.items
    summary.value = res.summary
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function formatDate(d: string) {
  return d ? d.replace('T', ' ').slice(0, 16) : ''
}

onMounted(fetchReviews)
</script>

<style scoped>
.review-list { padding: 8px; }
.summary { padding: 16px; background: #fafafa; border-radius: 8px; margin-bottom: 16px; }
.score { display: flex; align-items: center; gap: 16px; }
.num { font-size: 36px; color: #ff9900; font-weight: 700; }
.count { color: #999; }
.pagination { margin-top: 16px; display: flex; justify-content: center; }
</style>
