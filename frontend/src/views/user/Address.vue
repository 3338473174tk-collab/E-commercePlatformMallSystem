<template>
  <div class="address">
    <div class="header">
      <div class="header-left">
        <el-button text @click="goBack" class="back-btn">
          <el-icon><ArrowLeft /></el-icon> 返回
        </el-button>
        <h3>收货地址</h3>
      </div>
      <el-button type="primary" @click="openDialog()">新增地址</el-button>
    </div>
    <div class="address-list">
      <div v-for="addr in list" :key="addr.id" class="address-item" :class="{ default: addr.is_default }">
        <div class="info">
          <span class="name">{{ addr.receiver }}</span>
          <span class="phone">{{ addr.phone }}</span>
          <el-tag v-if="addr.is_default" size="small" type="danger">默认</el-tag>
          <div class="detail">
            {{ addr.province }}{{ addr.city }}{{ addr.district }}<template v-if="addr.town">{{ addr.town }}</template>{{ addr.detail }}
          </div>
        </div>
        <div class="actions">
          <el-button text @click="openDialog(addr)">编辑</el-button>
          <el-button v-if="!addr.is_default" text type="primary" @click="setDefault(addr.id)">设为默认</el-button>
          <el-button text type="danger" @click="remove(addr.id)">删除</el-button>
        </div>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑地址' : '新增地址'" width="560px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="收货人" prop="receiver">
          <el-input v-model="form.receiver" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" />
        </el-form-item>
        <el-form-item label="所在地区" required>
          <!-- 省 / 市 / 区 / 镇 四个独立下拉，每个 filterable 支持打字搜索 -->
          <div class="region-row">
            <el-select
              v-model="form.province"
              :options="provinceOptions"
              filterable
              clearable
              placeholder="省 / 直辖市"
              style="flex: 1"
              @change="onProvinceChange"
            />
            <el-select
              v-model="form.city"
              :options="cityOptions"
              filterable
              clearable
              :disabled="!form.province"
              placeholder="市 / 自治州"
              style="flex: 1"
              @change="onCityChange"
            />
            <el-select
              v-model="form.district"
              :options="districtOptions"
              filterable
              clearable
              :disabled="!form.city"
              placeholder="区 / 县"
              style="flex: 1"
              @change="onDistrictChange"
            />
            <el-select
              v-model="form.town"
              :options="townOptions"
              filterable
              clearable
              :disabled="!form.district"
              placeholder="镇 / 街道"
              style="flex: 1"
            />
          </div>
        </el-form-item>
        <el-form-item label="详细地址" prop="detail">
          <el-input v-model="form.detail" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import pcas from '@/assets/pcas.json'  // 四级联动数据：{ 省: { 市: { 区: [镇/街道, ...] } } }
import { getAddresses, createAddress, updateAddress, deleteAddress, setDefaultAddress } from '@/api/modules'
import type { FormInstance, FormRules } from 'element-plus'

const router = useRouter()

function goBack() {
  if (window.history.length > 1) router.back()
  else router.push('/user')
}

const list = ref<any[]>([])
const dialogVisible = ref(false)
const formRef = ref<FormInstance>()

// china-division pcas 结构：{ "北京市": { "市辖区": { "东城区": ["东华门街道", ...] } } }
// 省 = Object.keys(pcas)
// 市 = Object.keys(pcas[province])
// 区 = Object.keys(pcas[province][city])
// 镇 = pcas[province][city][district] （数组）

const regionData = pcas as Record<string, Record<string, Record<string, string[]>>>

const provinceOptions = computed(() =>
  Object.keys(regionData).map((label) => ({ value: label, label }))
)

const cityOptions = computed(() => {
  if (!form.province) return []
  const cities = regionData[form.province] ?? {}
  return Object.keys(cities).map((label) => ({ value: label, label }))
})

const districtOptions = computed(() => {
  if (!form.province || !form.city) return []
  const districts = regionData[form.province]?.[form.city] ?? {}
  return Object.keys(districts).map((label) => ({ value: label, label }))
})

const townOptions = computed(() => {
  if (!form.province || !form.city || !form.district) return []
  const towns = regionData[form.province]?.[form.city]?.[form.district] ?? []
  return (Array.isArray(towns) ? towns : []).map((label) => ({ value: label, label }))
})

function onProvinceChange() {
  form.city = ''
  form.district = ''
  form.town = ''
}
function onCityChange() {
  form.district = ''
  form.town = ''
}
function onDistrictChange() {
  form.town = ''
}

// 表单数据
const form = reactive({
  id: null as number | null,
  receiver: '',
  phone: '',
  province: '',
  city: '',
  district: '',
  town: '' as string | null,
  detail: '',
})

const rules: FormRules = {
  receiver: [{ required: true, message: '请输入收货人', trigger: 'blur' }],
  phone: [{ required: true, message: '请输入手机号', trigger: 'blur' }],
  province: [{ required: true, message: '请选择省', trigger: 'change' }],
  city: [{ required: true, message: '请选择市', trigger: 'change' }],
  district: [{ required: true, message: '请选择区 / 县', trigger: 'change' }],
  detail: [{ required: true, message: '请输入详细地址', trigger: 'blur' }],
}

function openDialog(addr?: any) {
  if (addr) {
    Object.assign(form, addr)
  } else {
    Object.assign(form, {
      id: null, receiver: '', phone: '',
      province: '', city: '', district: '', town: '',
      detail: '',
    })
  }
  dialogVisible.value = true
}

async function load() { list.value = (await getAddresses()) as any }

async function submit() {
  await formRef.value?.validate()

  // 合法性校验：省 / 市 / 区 必须是选项列表里的值
  if (!provinceOptions.value.some((o) => o.value === form.province)) {
    ElMessage.error('省必须从选项中选择'); return
  }
  if (!cityOptions.value.some((o) => o.value === form.city)) {
    ElMessage.error('市必须从选项中选择'); return
  }
  if (!districtOptions.value.some((o) => o.value === form.district)) {
    ElMessage.error('区 / 县必须从选项中选择'); return
  }
  // 镇是可选的，但如果填了也必须是选项里的值
  if (form.town && !townOptions.value.some((o) => o.value === form.town)) {
    ElMessage.error('镇 / 街道必须从选项中选择'); return
  }

  if (form.id) await updateAddress(form.id, form)
  else await createAddress(form)
  ElMessage.success('保存成功')
  dialogVisible.value = false
  load()
}

async function setDefault(id: number) {
  await setDefaultAddress(id)
  load()
}

async function remove(id: number) {
  await ElMessageBox.confirm('确定删除该地址？', '提示', { type: 'warning' })
  await deleteAddress(id)
  load()
}

onMounted(load)
</script>

<style scoped lang="scss">
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.header-left { display: flex; align-items: center; gap: 8px; }
.back-btn { padding: 8px 12px; font-size: 15px; }
.address-list { display: flex; flex-direction: column; gap: 12px; }
.address-item { display: flex; justify-content: space-between; padding: 16px; border: 1px solid var(--border-color); border-radius: 8px; }
.address-item.default { border-color: var(--primary-color); background: #fff5f5; }
.name { font-weight: 600; margin-right: 12px; }
.phone { color: var(--text-secondary); margin-right: 12px; }
.detail { color: var(--text-secondary); margin-top: 4px; }
.actions { display: flex; gap: 8px; }
.region-row { display: flex; gap: 6px; width: 100%; }
</style>
