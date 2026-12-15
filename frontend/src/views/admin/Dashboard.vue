<template>
  <div class="dashboard">
    <!-- 数据卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6" v-for="(s, i) in stats" :key="i">
        <div class="stat-card" :style="{ '--accent': s.color }">
          <el-icon :size="32" :color="s.color"><component :is="s.icon" /></el-icon>
          <div class="stat-info">
            <div class="value">{{ s.value }}</div>
            <div class="label">{{ s.label }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 图表区 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :span="16">
        <div class="chart-card">
          <h3>销售额趋势</h3>
          <v-chart :option="salesOption" autoresize style="height: 320px" />
        </div>
      </el-col>
      <el-col :span="8">
        <div class="chart-card">
          <h3>订单状态分布</h3>
          <v-chart :option="statusOption" autoresize style="height: 320px" />
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="12">
        <div class="chart-card">
          <h3>热销商品 TOP10</h3>
          <v-chart :option="topOption" autoresize style="height: 320px" />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card">
          <h3>分类销售额占比</h3>
          <v-chart :option="categoryOption" autoresize style="height: 320px" />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart } from 'echarts/charts'
import {
  TitleComponent, TooltipComponent, GridComponent, LegendComponent,
} from 'echarts/components'
import VChart from 'vue-echarts'
import { adminApi } from '@/api/modules'

use([CanvasRenderer, LineChart, BarChart, PieChart, TitleComponent, TooltipComponent, GridComponent, LegendComponent])

const stats = ref<any[]>([])
const salesOption = ref<any>({})
const statusOption = ref<any>({})
const topOption = ref<any>({})
const categoryOption = ref<any>({})

onMounted(async () => {
  const [s, trend, top, cat, status] = await Promise.all([
    adminApi.getDashboardStats(),
    adminApi.getSalesTrend(7).catch(() => ({ dates: [], amounts: [] })),
    adminApi.getTopProducts(10).catch(() => []),
    adminApi.getCategorySales().catch(() => []),
    adminApi.getOrderStatus().catch(() => []),
  ])

  stats.value = [
    { label: '用户总数', value: s.user_count, icon: 'User', color: '#3498db' },
    { label: '商品总数', value: s.product_count, icon: 'Goods', color: '#27ae60' },
    { label: '订单总数', value: s.order_count, icon: 'List', color: '#e67e22' },
    { label: '今日销售额', value: `¥${s.today_sales}`, icon: 'Money', color: '#e74c3c' },
  ]

  const t = trend as any
  salesOption.value = {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: t.dates || [] },
    yAxis: { type: 'value' },
    series: [{ data: t.amounts || [], type: 'line', smooth: true, areaStyle: {}, itemStyle: { color: '#e74c3c' } }],
  }

  // 后端返回并列数组 { names:[], counts:[] }，这里规范化为对象数组并兼容旧形态
  const statusRaw = status as any
  const statusList = Array.isArray(statusRaw)
    ? statusRaw.map((x: any) => ({ name: x.name, value: x.count ?? x.value }))
    : ((statusRaw?.names || []).map((n: string, i: number) => ({ name: n, value: statusRaw.counts[i] })))
  statusOption.value = {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['40%', '70%'],
      data: statusList,
    }],
  }

  const tp = top as any
  // 后端 { names:[], quantities:[] }；兼容对象数组 [{name, sold_count}]
  const topNames = Array.isArray(tp) ? tp.map((x: any) => x.name) : (tp?.names || [])
  const topVals = Array.isArray(tp) ? tp.map((x: any) => x.sold_count ?? x.quantity) : (tp?.quantities || [])
  topOption.value = {
    tooltip: { trigger: 'axis' },
    grid: { left: 110, right: 30, top: 20, bottom: 30 },
    xAxis: { type: 'value' },
    yAxis: { type: 'category', data: [...topNames].reverse(), axisLabel: { width: 100, overflow: 'truncate' } },
    series: [{ data: [...topVals].reverse(), type: 'bar', itemStyle: { color: '#d4af37' } }],
  }

  const catRaw = cat as any
  // 后端 { names:[], amounts:[] }；兼容对象数组 [{name, amount}]
  const catList = Array.isArray(catRaw)
    ? catRaw.map((x: any) => ({ name: x.name, value: x.amount ?? x.value }))
    : ((catRaw?.names || []).map((n: string, i: number) => ({ name: n, value: catRaw.amounts[i] })))
  categoryOption.value = {
    tooltip: { trigger: 'item', valueFormatter: (v: number) => `¥${v}` },
    legend: { bottom: 0, type: 'scroll' },
    series: [{
      type: 'pie', radius: '60%',
      data: catList,
    }],
  }
})
</script>

<style scoped lang="scss">
.stat-row { margin-bottom: 16px; }
.stat-card {
  background: #fff;
  border-radius: var(--radius-md);
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: var(--shadow-sm);
  border-left: 4px solid var(--accent);
}
.stat-info .value { font-size: 24px; font-weight: 700; }
.stat-info .label { color: var(--text-secondary); font-size: 13px; }
.chart-row { margin-bottom: 16px; }
.chart-card { background: #fff; border-radius: var(--radius-md); padding: 20px; box-shadow: var(--shadow-sm); h3 { margin-bottom: 12px; font-size: 16px; } }
</style>
