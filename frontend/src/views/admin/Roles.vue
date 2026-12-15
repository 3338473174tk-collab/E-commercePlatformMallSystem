<template>
  <div class="admin-page">
    <h2 class="title">角色权限管理</h2>
    <el-table :data="roles" stripe>
      <el-table-column prop="name" label="角色名称" width="180" />
      <el-table-column prop="code" label="角色编码" width="180" />
      <el-table-column prop="description" label="描述" />
      <el-table-column label="权限" width="200">
        <template #default="{ row }">
          <span v-if="row.code === 'SUPER_ADMIN'" style="color:#e74c3c;font-weight:600">全部权限（内置）</span>
          <span v-else>{{ row.permissions?.length || 0 }} 项权限</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120">
        <template #default="{ row }">
          <el-button
            v-if="row.code !== 'SUPER_ADMIN'"
            size="small"
            type="primary"
            @click="editRole(row)"
          >分配权限</el-button>
          <el-tag v-else size="small" type="info">内置角色</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="分配权限" width="500px" destroy-on-close>
      <el-tree
        ref="treeRef"
        :data="permTree"
        show-checkbox
        node-key="id"
        :props="{ label: 'name', children: 'children' }"
      />
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="savePerms">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import type { ElTree } from 'element-plus'
import { adminApi } from '@/api/modules'

const roles = ref<any[]>([])
const permTree = ref<any[]>([])
const dialogVisible = ref(false)
const treeRef = ref<InstanceType<typeof ElTree>>()
const checkedKeys = ref<number[]>([])
const currentRole = ref<any>(null)

async function fetch() {
  const [r, p] = await Promise.all([adminApi.getRoles(), adminApi.getPermissions()])
  roles.value = r as any
  permTree.value = buildTree(p as any[])
}

function buildTree(list: any[]): any[] {
  const map = new Map<number, any>()
  list.forEach((i) => map.set(i.id, { ...i, children: [] }))
  const tree: any[] = []
  map.forEach((item) => {
    if (item.parent_id && map.has(item.parent_id)) map.get(item.parent_id).children.push(item)
    else tree.push(item)
  })
  return tree
}

function editRole(row: any) {
  currentRole.value = row
  checkedKeys.value = row.permissions?.map((p: any) => p.id) || []
  dialogVisible.value = true
}

// 弹窗打开后，等 tree 渲染完成再强制设置选中项（default-checked-keys 只在首次挂载生效）
watch(dialogVisible, async (visible) => {
  if (visible) {
    await nextTick()
    treeRef.value?.setCheckedKeys(checkedKeys.value)
  }
})

async function savePerms() {
  const keys = treeRef.value?.getCheckedKeys() as number[]
  await adminApi.updateRolePermissions(currentRole.value.id, keys)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

onMounted(fetch)
</script>

<style scoped>
.title { margin-bottom: 16px; }
</style>
