<template>
  <div class="profile">
    <h3>个人信息</h3>

    <div class="profile-card">
      <!-- 头像区域 -->
      <div class="avatar-section">
        <el-upload
          :show-file-list="false"
          :before-upload="handleAvatarUpload"
          accept="image/*"
        >
          <el-avatar :size="88" :src="form.avatar" class="avatar">
            {{ form.username?.charAt(0)?.toUpperCase() }}
          </el-avatar>
          <div class="avatar-tip">点击更换头像</div>
        </el-upload>
      </div>

      <!-- 信息表单 -->
      <el-form :model="form" label-width="90px" class="profile-form" @submit.prevent>
        <el-form-item label="用户名">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="form.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item label="角色">
          <el-tag v-for="r in form.roles" :key="r" style="margin-right: 8px">{{ r }}</el-tag>
        </el-form-item>
        <el-form-item label="注册时间">
          <span class="muted">{{ formatDate(form.created_at) }}</span>
        </el-form-item>
        <el-form-item label=" " label-width="20px">
          <el-button type="primary" @click="save" :loading="saving">保存修改</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ElUpload } from 'element-plus'
import { updateProfile } from '@/api/modules'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const saving = ref(false)
const form = reactive({
  id: 0,
  username: '',
  email: '',
  phone: '',
  avatar: '',
  created_at: '',
  roles: [] as string[],
})

function formatDate(d: string) {
  return d ? d.replace('T', ' ').slice(0, 19) : '-'
}

async function load() {
  // 从 store 取，store 会自动刷新
  const info = userStore.userInfo
  if (info) {
    form.id = info.id
    form.username = info.username
    form.email = info.email || ''
    form.phone = info.phone || ''
    form.avatar = info.avatar || ''
    form.created_at = info.created_at || ''
    form.roles = info.roles || []
  }
}

// 头像上传：转 base64 直接传给后端 avatar 字段
function handleAvatarUpload(file: File) {
  const reader = new FileReader()
  reader.onload = async () => {
    form.avatar = reader.result as string
    // 立即保存头像
    saving.value = true
    try {
      const res: any = await updateProfile({ avatar: form.avatar })
      ElMessage.success('头像更新成功')
      await userStore.fetchUserInfo()
    } catch (e: any) {
      ElMessage.error(e?.response?.data?.message || '头像更新失败')
    } finally {
      saving.value = false
    }
  }
  reader.readAsDataURL(file)
  return false  // 阻止 el-upload 自动上传
}

async function save() {
  saving.value = true
  try {
    const res: any = await updateProfile({
      username: form.username,
      email: form.email || null,
      phone: form.phone || null,
    })
    ElMessage.success(res.message || '保存成功')
    await userStore.fetchUserInfo()
    await load()  // 刷新本地表单（防止 username 已改导致 store 数据不同步）
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await userStore.fetchUserInfo()
  load()
})
</script>

<style scoped lang="scss">
.profile-card {
  display: flex;
  gap: 32px;
  background: #fff;
  padding: 24px 32px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,.06);
  max-width: 700px;
}
.avatar-section {
  text-align: center;
  width: 140px;
  .avatar {
    cursor: pointer;
    border: 3px solid #fff;
    box-shadow: 0 2px 8px rgba(0,0,0,.1);
  }
  .avatar-tip {
    font-size: 12px;
    color: var(--text-secondary);
    margin-top: 6px;
  }
}
.profile-form { flex: 1; max-width: 400px; }
.muted { color: var(--text-secondary); }
</style>
