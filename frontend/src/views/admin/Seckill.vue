<template>
  <div class="admin-page">
    <div class="toolbar">
      <h2 class="title">秒杀管理</h2>
      <el-button type="primary" @click="openActivity()">新增活动</el-button>
    </div>
    <div v-for="act in activities" :key="act.id" class="activity-card">
      <div class="act-header">
        <h3>{{ act.name }}</h3>
        <el-tag :type="statusTagType(act.status)">{{ statusLabel(act.status) }}</el-tag>
        <span class="time">{{ formatDate(act.start_time) }} ~ {{ formatDate(act.end_time) }}</span>
        <div class="actions">
          <el-button size="small" @click="openItem(act)">添加商品</el-button>
          <el-button
            size="small"
            :type="act.status === 1 ? 'warning' : 'success'"
            :loading="togglingId === act.id"
            @click="toggle(act)"
          >
            {{ act.status === 1 ? '禁用' : act.status === 2 ? '重新开始' : '启用' }}
          </el-button>
        </div>
      </div>
      <el-table :data="act.items" size="small">
        <el-table-column prop="product_name" label="商品" />
        <el-table-column prop="sku_id" label="SKU" width="80" />
        <el-table-column prop="seckill_price" label="秒杀价" width="100">
          <template #default="{ row }">¥{{ row.seckill_price }}</template>
        </el-table-column>
        <el-table-column prop="original_price" label="原价" width="100">
          <template #default="{ row }">¥{{ row.original_price }}</template>
        </el-table-column>
        <el-table-column prop="stock" label="总库存" width="90">
          <template #default="{ row }">{{ row.stock }}</template>
        </el-table-column>
        <el-table-column prop="remaining" label="剩余" width="90">
          <template #default="{ row }">
            <span :style="{ color: row.remaining > 0 ? '#67c23a' : '#f56c6c' }">{{ row.remaining }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="limit_per_user" label="限购" width="80" />
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button size="small" type="primary" link @click="openEditItem(act, row)">编辑</el-button>
            <el-button size="small" type="danger" link @click="removeItem(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="actVisible" title="秒杀活动" width="480px">
      <el-form :model="actForm" label-width="80px">
        <el-form-item label="活动名称"><el-input v-model="actForm.name" /></el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker v-model="actForm.start_time" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker v-model="actForm.end_time" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="actVisible = false">取消</el-button>
        <el-button type="primary" @click="saveActivity">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="itemVisible" :title="itemEditMode ? '编辑秒杀商品' : '添加秒杀商品'" width="520px">
      <el-form :model="itemForm" label-width="90px">
        <el-form-item label="SKU ID">
          <el-input-number v-model="itemForm.sku_id" :min="1" :disabled="itemEditMode" style="width: 100%" />
          <div v-if="itemEditMode" class="form-tip">秒杀商品的 SKU 不可更改，可调整价格与库存</div>
        </el-form-item>
        <el-form-item label="秒杀价"><el-input-number v-model="itemForm.seckill_price" :min="0.01" :precision="2" :step="1" style="width: 100%" /></el-form-item>
        <el-form-item label="库存">
          <el-input-number v-model="itemForm.stock" :min="itemEditMode ? (itemForm.sold_count || 0) : 1" style="width: 100%" />
          <div v-if="itemEditMode" class="form-tip">已售 {{ itemForm.sold_count || 0 }} 件，总库存不能小于已售数量</div>
        </el-form-item>
        <el-form-item label="每人限购"><el-input-number v-model="itemForm.limit_per_user" :min="1" style="width: 100%" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemVisible = false">取消</el-button>
        <el-button type="primary" @click="saveItem">{{ itemEditMode ? '保存' : '添加' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api/modules'

const activities = ref<any[]>([])
const actVisible = ref(false)
const itemVisible = ref(false)
const actForm = reactive<any>({})
const itemForm = reactive<any>({})
const currentAct = ref<any>(null)
const togglingId = ref<number | null>(null)
const itemEditMode = ref(false)
const editingItemId = ref<number | null>(null)

const STATUS_LABELS = ['未开始', '进行中', '已结束', '已禁用']
function statusLabel(s: number) { return STATUS_LABELS[s] ?? '未知' }
function statusTagType(s: number): 'info' | 'success' | 'warning' | 'danger' {
  return (['info', 'success', 'warning', 'danger'] as const)[s] ?? 'info'
}

async function fetch() { activities.value = (await adminApi.getAdminSeckillActivities()) as any }

function openActivity() {
  Object.assign(actForm, { name: '', start_time: '', end_time: '' })
  actVisible.value = true
}

async function saveActivity() {
  if (!actForm.name || !actForm.start_time || !actForm.end_time) {
    ElMessage.warning('请填写活动名称和起止时间')
    return
  }
  if (new Date(actForm.end_time) <= new Date(actForm.start_time)) {
    ElMessage.warning('结束时间必须晚于开始时间')
    return
  }
  try {
    await adminApi.createSeckillActivity(actForm)
    ElMessage.success('创建成功')
    actVisible.value = false
    fetch()
  } catch { /* 拦截器已提示 */ }
}

function openItem(act: any) {
  currentAct.value = act
  itemEditMode.value = false
  editingItemId.value = null
  Object.assign(itemForm, { sku_id: 1, seckill_price: 1, stock: 10, limit_per_user: 1, sold_count: 0 })
  itemVisible.value = true
}

function openEditItem(act: any, row: any) {
  currentAct.value = act
  itemEditMode.value = true
  editingItemId.value = row.id
  Object.assign(itemForm, {
    sku_id: row.sku_id,
    seckill_price: row.seckill_price,
    stock: row.stock,
    limit_per_user: row.limit_per_user,
    sold_count: row.sold_count,
  })
  itemVisible.value = true
}

async function saveItem() {
  if (!itemForm.sku_id || itemForm.seckill_price <= 0 || itemForm.stock <= 0) {
    ElMessage.warning('请正确填写 SKU ID、秒杀价和库存')
    return
  }
  try {
    if (itemEditMode.value && editingItemId.value) {
      await adminApi.updateSeckillItem(editingItemId.value, {
        seckill_price: itemForm.seckill_price,
        stock: itemForm.stock,
        limit_per_user: itemForm.limit_per_user,
      })
      ElMessage.success('修改成功')
    } else {
      await adminApi.addSeckillItem(currentAct.value.id, {
        sku_id: itemForm.sku_id,
        seckill_price: itemForm.seckill_price,
        stock: itemForm.stock,
        limit_per_user: itemForm.limit_per_user,
      })
      ElMessage.success('添加成功')
    }
    itemVisible.value = false
    fetch()
  } catch { /* 拦截器已提示 */ }
}

async function removeItem(row: any) {
  try {
    await ElMessageBox.confirm(
      `确定删除秒杀商品「${row.product_name}」吗？删除后前台将不再展示该秒杀项。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return // 用户取消
  }
  try {
    await adminApi.deleteSeckillItem(row.id)
    ElMessage.success('已删除')
    fetch()
  } catch { /* 拦截器已提示 */ }
}

async function toggle(act: any) {
  const newStatus = act.status === 1 ? 3 : 1
  togglingId.value = act.id
  try {
    await adminApi.toggleSeckillActivity(act.id, newStatus)
    ElMessage.success(newStatus === 3 ? '活动已停用' : (act.status === 2 ? '活动已重新开启（结束时间延长2小时）' : '活动已启用'))
    await fetch()
  } catch { /* 拦截器已提示 */ } finally {
    togglingId.value = null
  }
}

function formatDate(d: string) { return d ? d.replace('T', ' ').slice(0, 16) : '' }

onMounted(fetch)
</script>

<style scoped>
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; .title { margin: 0; } }
.activity-card { background: #fff; border-radius: var(--radius-md); padding: 16px; margin-bottom: 16px; box-shadow: var(--shadow-sm); }
.act-header { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; h3 { margin: 0; } .time { color: var(--text-secondary); font-size: 13px; } .actions { margin-left: auto; display: flex; gap: 8px; } }
.form-tip { font-size: 12px; color: var(--text-secondary); line-height: 1.4; margin-top: 4px; }
</style>
