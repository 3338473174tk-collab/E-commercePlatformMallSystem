<template>
  <div class="admin-page">
    <div class="toolbar">
      <h2 class="title">分类管理</h2>
      <div>
        <el-button type="primary" @click="openDialog(null)">新增顶级分类</el-button>
      </div>
    </div>

    <el-table
      :data="list"
      stripe
      row-key="id"
      :tree-props="{ children: 'children' }"
      default-expand-all
    >
      <el-table-column prop="name" label="分类名称" :indent-size="24" />
      <el-table-column prop="sort" label="排序" width="100" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '启用' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="240">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(null, row)">添加子分类</el-button>
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="460px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="父分类">
          <el-select v-model="form.parent_id" style="width: 100%">
            <el-option label="—— 顶级分类 ——" :value="0" />
            <el-option
              v-for="c in flatList"
              :key="c.id"
              :label="'　'.repeat(c._depth || 0) + c.name"
              :value="c.id"
              :disabled="c.id === form.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="名称"><el-input v-model="form.name" maxlength="50" show-word-limit /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="form.sort" :min="0" style="width: 100%" /></el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
          <span class="inline-hint">{{ form.status === 1 ? '启用（首页可见）' : '禁用（首页隐藏）' }}</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api/modules'

interface Cat {
  id: number
  name: string
  parent_id: number
  sort: number
  status: number
  children?: Cat[]
  _depth?: number
}

const list = ref<Cat[]>([])
const dialogVisible = ref(false)
const form = reactive<any>({})

// 把树拍平（给父分类下拉用，带 _depth 用于缩进显示层级）
const flatList = computed<Cat[]>(() => {
  const out: Cat[] = []
  function walk(nodes: Cat[], depth: number) {
    for (const n of nodes) {
      out.push({ ...n, _depth: depth })
      if (n.children?.length) walk(n.children, depth + 1)
    }
  }
  walk(list.value, 0)
  return out
})

// 弹窗标题根据操作类型决定
const dialogTitle = computed(() => {
  if (!form.id && form.parent_id === 0) return '新增顶级分类'
  if (!form.id && form.parent_id) {
    const parent = flatList.value.find((c) => c.id === form.parent_id)
    return `新增子分类 → ${parent?.name || ''}`
  }
  return '编辑分类'
})

/**
 * openDialog(row) —— 编辑 / 新增顶级
 * openDialog(null, parentRow) —— 在 parentRow 下新增子分类
 */
function openDialog(row?: any, parentRow?: any) {
  if (row) {
    // 编辑
    Object.assign(form, {
      id: row.id, parent_id: row.parent_id ?? 0,
      name: row.name, sort: row.sort ?? 0, status: row.status ?? 1,
    })
  } else if (parentRow) {
    // 在指定父类下新增子
    Object.assign(form, { id: null, parent_id: parentRow.id, name: '', sort: 0, status: 1 })
  } else {
    // 新增顶级
    Object.assign(form, { id: null, parent_id: 0, name: '', sort: 0, status: 1 })
  }
  dialogVisible.value = true
}

async function fetch() {
  list.value = (await adminApi.getAdminCategories()) as any
}

async function save() {
  if (!form.name?.trim()) { ElMessage.warning('请输入分类名称'); return }
  const payload = {
    name: form.name.trim(),
    parent_id: form.parent_id ?? 0,
    sort: Number(form.sort) || 0,
    status: form.status ?? 1,
  }
  if (form.id) await adminApi.updateCategory(form.id, payload)
  else await adminApi.createCategory(payload)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function remove(row: any) {
  await ElMessageBox.confirm(`确定删除分类「${row.name}」？（子分类需先移除）`, '提示', { type: 'warning' })
  await adminApi.deleteCategory(row.id)
  ElMessage.success('已删除')
  fetch()
}

onMounted(fetch)
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  .title { margin: 0; }
}
.inline-hint {
  margin-left: 8px;
  font-size: 12px;
  color: var(--text-secondary, #909399);
}
</style>
