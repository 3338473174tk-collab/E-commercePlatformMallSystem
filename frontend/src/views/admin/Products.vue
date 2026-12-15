<template>
  <div class="admin-page">
    <div class="toolbar">
      <h2 class="title">商品管理</h2>
      <el-button type="primary" @click="openDialog()">新增商品</el-button>
    </div>
    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="商品名称" style="width: 200px" @keyup.enter="fetch" />
      <el-select v-model="categoryId" placeholder="全部分类" clearable style="width: 160px" @change="fetch">
        <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" :disabled="c.disabled" />
      </el-select>
      <el-button type="primary" @click="fetch">查询</el-button>
    </div>
    <el-table :data="list" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column label="图片" width="80">
        <template #default="{ row }"><el-image :src="row.main_image" style="width: 50px; height: 50px" fit="cover" /></template>
      </el-table-column>
      <el-table-column prop="name" label="名称" show-overflow-tooltip />
      <el-table-column label="分类">
        <template #default="{ row }">{{ row.category_name }}</template>
      </el-table-column>
      <el-table-column prop="price" label="价格" width="100">
        <template #default="{ row }">¥{{ row.price }}</template>
      </el-table-column>
      <el-table-column prop="stock" label="库存" width="90" />
      <el-table-column prop="sold_count" label="销量" width="90" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '上架' : '下架' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-button size="small" :type="row.status === 1 ? 'info' : 'success'" @click="toggleStatus(row)">
            {{ row.status === 1 ? '下架' : '上架' }}
          </el-button>
          <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" @current-change="fetch" />

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑商品' : '新增商品'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" style="width: 100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" :disabled="c.disabled" />
          </el-select>
        </el-form-item>
        <el-form-item label="价格" prop="price"><el-input-number v-model="form.price" :min="0" style="width: 100%" /></el-form-item>
        <el-form-item label="原价"><el-input-number v-model="form.original_price" :min="0" style="width: 100%" /></el-form-item>
        <el-form-item label="库存" prop="stock"><el-input-number v-model="form.stock" :min="0" style="width: 100%" /></el-form-item>
        <el-form-item label="主图" prop="main_image">
          <el-upload
            class="image-uploader"
            :show-file-list="false"
            :http-request="handleUpload"
            accept="image/*"
          >
            <el-image
              v-if="form.main_image"
              :src="form.main_image"
              fit="cover"
              class="preview"
            />
            <el-icon v-else class="uploader-icon"><Plus /></el-icon>
          </el-upload>
          <div class="tip">点击上传图片，支持 JPG/PNG/WebP，最大 5MB</div>
        </el-form-item>
        <el-form-item label="副标题"><el-input v-model="form.subtitle" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>

        <!-- 规格子表单：让管理员为商品配置多个 SKU（规格/价格/原价/库存） -->
        <el-form-item label="规格">
          <div class="sku-editor">
            <div class="sku-tip">
              规格格式：<code>维度:值</code>，多维度用 <code> / </code> 分隔。
              例：<code>规格:7日装</code> 或 <code>颜色:黑 / 容量:128GB</code>
            </div>
            <el-table :data="skus" border size="small" empty-text="尚未配置规格">
              <el-table-column label="序号" type="index" width="55" align="center" />
              <el-table-column label="规格" min-width="200">
                <template #default="{ row, $index }">
                  <el-input
                    v-model="row.specText"
                    :placeholder="$index === 0 ? '规格:7日装' : '颜色:黑 / 容量:128GB'"
                    size="small"
                  />
                </template>
              </el-table-column>
              <el-table-column label="价格（¥）" width="130">
                <template #default="{ row }">
                  <el-input-number v-model="row.price" :min="0" :precision="2" :controls="false" size="small" style="width: 100%" />
                </template>
              </el-table-column>
              <el-table-column label="原价（¥）" width="130">
                <template #default="{ row }">
                  <el-input-number v-model="row.original_price" :min="0" :precision="2" :controls="false" size="small" style="width: 100%" />
                </template>
              </el-table-column>
              <el-table-column label="库存" width="110">
                <template #default="{ row }">
                  <el-input-number v-model="row.stock" :min="0" :controls="false" size="small" style="width: 100%" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="80" align="center">
                <template #default="{ $index }">
                  <el-button
                    size="small"
                    type="danger"
                    link
                    :disabled="skus.length <= 1"
                    @click="removeSku($index)"
                  >删除</el-button>
                </template>
              </el-table-column>
            </el-table>
            <div class="sku-actions">
              <el-button size="small" type="primary" plain @click="addSkuRow">+ 添加规格</el-button>
              <span class="sku-summary">
                共 {{ skus.length }} 条规格
                <template v-if="skus.length > 1">
                  ·价格区间 ¥{{ minPrice }} ~ ¥{{ maxPrice }}
                </template>
              </span>
            </div>
          </div>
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
import type { FormInstance, FormRules } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { adminApi, uploadImage } from '@/api/modules'

const list = ref<any[]>([])
const categories = ref<any[]>([])
const loading = ref(false)
const page = ref(1)
const pageSize = 15
const total = ref(0)
const keyword = ref('')
const categoryId = ref<number | null>(null)
const dialogVisible = ref(false)
const formRef = ref<FormInstance>()
const form = reactive<any>({})

/** SKU 行数据结构（id 用于追踪已有 SKU，specText 是前端编辑文本） */
interface SkuRow {
  id?: number
  specText: string
  price: number
  original_price: number | null
  stock: number
}
const skus = ref<SkuRow[]>([])
/** 删除过的 SKU id 列表（保存时调用 deleteSku） */
const removedSkuIds = ref<number[]>([])

/** 价格区间（用于显示） */
const minPrice = computed(() => {
  const arr = skus.value.map(s => Number(s.price) || 0)
  return Math.min(...arr)
})
const maxPrice = computed(() => {
  const arr = skus.value.map(s => Number(s.price) || 0)
  return Math.max(...arr)
})

const rules: FormRules = {
  name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  price: [
    { required: true, message: '请输入价格', trigger: 'blur' },
    { type: 'number', min: 0.01, message: '价格必须大于 0', trigger: 'blur' },
  ],
  stock: [
    { required: true, message: '请输入库存', trigger: 'blur' },
    { type: 'number', min: 1, message: '库存至少为 1', trigger: 'blur' },
  ],
  main_image: [{ required: true, message: '请上传主图', trigger: 'change' }],
}

/**
 * 把后端 spec_json（如 {"规格":"7日装"} 或 {"颜色":"黑","容量":"128GB"}）
 * 转成前端编辑文本（"规格:7日装" 或 "颜色:黑 / 容量:128GB"）
 */
function specJsonToText(specJson: string | null | undefined): string {
  if (!specJson) return ''
  try {
    const obj = JSON.parse(specJson)
    if (!obj || typeof obj !== 'object') return ''
    return Object.entries(obj)
      .filter(([k]) => k)
      .map(([k, v]) => `${k}:${v}`)
      .join(' / ')
  } catch {
    return ''
  }
}

/**
 * 把前端编辑文本（"规格:7日装 / 颜色:黑"）转回 spec_json 字符串
 * {"规格":"7日装","颜色":"黑"}
 */
function specTextToJson(text: string): string {
  if (!text || !text.trim()) return '{}'
  const obj: Record<string, string> = {}
  // 按 / 分隔维度
  const parts = text.split('/').map(p => p.trim()).filter(Boolean)
  for (const part of parts) {
    // 用第一个冒号分隔（值里可能含冒号）
    const idx = part.indexOf(':')
    if (idx === -1) {
      // 没有:，整个作为单一规格值，维度名为"规格"
      obj['规格'] = part
    } else {
      const k = part.slice(0, idx).trim()
      const v = part.slice(idx + 1).trim()
      if (k && v) obj[k] = v
    }
  }
  return JSON.stringify(obj)
}

/** 生成 SKU 编码（后端 SkuCreate 必填字段） */
function genSkuCode(productId: number | null, idx: number): string {
  const pid = productId ?? 0
  const rand = Math.random().toString(16).slice(2, 8).toUpperCase()
  return `SKU-${pid.toString(16).toUpperCase().padStart(4, '0')}${rand}-${idx}`
}

/** 添加一行空 SKU（继承主表单的当前 price/stock 作为默认值） */
function addSkuRow() {
  skus.value.push({
    specText: '',
    price: Number(form.price) || 0,
    original_price: form.original_price ?? null,
    stock: Number(form.stock) || 0,
  })
}

/** 删除某行 SKU（已有 id 的记录到 removedSkuIds，保存时调用删除 API） */
function removeSku(idx: number) {
  if (skus.value.length <= 1) return
  const row = skus.value[idx]
  if (row.id) removedSkuIds.value.push(row.id)
  skus.value.splice(idx, 1)
}

/** 打开对话框：新增或编辑 */
async function openDialog(row?: any) {
  // 先重置 SKU 状态
  skus.value = []
  removedSkuIds.value = []

  if (row) {
    Object.assign(form, row)
    // 编辑模式：拉取该商品的已有 SKU 列表
    try {
      const res: any = await adminApi.listSkus(row.id)
      const list = res || []
      skus.value = list.map((s: any) => ({
        id: s.id,
        specText: specJsonToText(s.spec_json),
        price: Number(s.price) || 0,
        original_price: s.original_price != null ? Number(s.original_price) : null,
        stock: Number(s.stock) || 0,
      }))
    } catch (e: any) {
      ElMessage.warning('加载规格失败：' + (e?.message || ''))
    }
    // 兜底：若 SKU 为空，补一行（避免列表为空）
    if (!skus.value.length) {
      skus.value = [{
        specText: '',
        price: Number(form.price) || 0,
        original_price: form.original_price ?? null,
        stock: Number(form.stock) || 0,
      }]
    }
  } else {
    Object.assign(form, {
      id: null, name: '', category_id: null, price: 0, original_price: 0,
      stock: 0, main_image: '', subtitle: '', description: '',
    })
    // 新增模式：默认 1 行空 SKU
    skus.value = [{
      specText: '',
      price: 0,
      original_price: null,
      stock: 0,
    }]
  }
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

async function fetch() {
  loading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (keyword.value) params.keyword = keyword.value
    if (categoryId.value) params.category_id = categoryId.value
    const res: any = await adminApi.getAdminProducts(params)
    list.value = res.items
    total.value = res.total
  } finally { loading.value = false }
}

async function handleUpload(opts: any) {
  try {
    const url = await uploadImage(opts.file)
    form.main_image = url
    formRef.value?.clearValidate('main_image')
    ElMessage.success('上传成功')
  } catch (e: any) {
    ElMessage.error(e?.message || '上传失败')
  }
}

/** 校验 SKU 数据：至少 1 行，价格 > 0，库存 ≥ 0 */
function validateSkus(): string | null {
  if (!skus.value.length) return '请至少配置一条规格'
  for (let i = 0; i < skus.value.length; i++) {
    const s = skus.value[i]
    if (!s.specText || !s.specText.trim()) {
      return `第 ${i + 1} 条规格：请填写规格文本（格式：规格:7日装）`
    }
    if (!s.price || s.price <= 0) {
      return `第 ${i + 1} 条规格：价格必须大于 0`
    }
    if (s.stock < 0) {
      return `第 ${i + 1} 条规格：库存不能为负数`
    }
  }
  return null
}

/** 保存：区分新增 / 编辑，编辑模式还要 diff SKU */
async function save() {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  // 校验 SKU
  const skuErr = validateSkus()
  if (skuErr) {
    ElMessage.warning(skuErr)
    return
  }

  try {
    if (form.id) {
      // 编辑模式：先更新主表，再 diff SKU
      await adminApi.updateProduct(form.id, form)
      await saveSkusDiff(form.id)
    } else {
      // 新增模式：把 skus 数组随 ProductCreate 一起提交
      const payload = {
        ...form,
        skus: skus.value.map((s, i) => ({
          sku_code: genSkuCode(null, i),
          spec_json: specTextToJson(s.specText),
          price: Number(s.price),
          original_price: s.original_price != null ? Number(s.original_price) : undefined,
          stock: Number(s.stock),
        })),
      }
      await adminApi.createProduct(payload)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    fetch()
  } catch (e: any) {
    ElMessage.error(e?.message || '保存失败')
  }
}

/** 编辑模式：对 skus 数组 diff，分别调用 addSku/updateSku/deleteSku */
async function saveSkusDiff(productId: number) {
  // 1. 删除：先删，避免编码冲突
  for (const sid of removedSkuIds.value) {
    try {
      await adminApi.deleteSku(sid)
    } catch (e: any) {
      // 忽略单条删除失败，但提示
      console.warn('删除 SKU 失败:', sid, e)
    }
  }
  // 2. 更新已有 / 新增
  for (let i = 0; i < skus.value.length; i++) {
    const s = skus.value[i]
    const payload = {
      sku_code: s.id ? undefined : genSkuCode(productId, i),
      spec_json: specTextToJson(s.specText),
      price: Number(s.price),
      original_price: s.original_price != null ? Number(s.original_price) : undefined,
      stock: Number(s.stock),
    }
    try {
      if (s.id) {
        await adminApi.updateSku(s.id, payload)
      } else {
        await adminApi.addSku(productId, {
          sku_code: genSkuCode(productId, i),
          spec_json: specTextToJson(s.specText),
          price: Number(s.price),
          original_price: s.original_price != null ? Number(s.original_price) : undefined,
          stock: Number(s.stock),
        })
      }
    } catch (e: any) {
      throw new Error(`规格 ${i + 1} 保存失败：${e?.message || ''}`)
    }
  }
  removedSkuIds.value = []
}

async function toggleStatus(row: any) {
  await adminApi.updateProductStatus(row.id, row.status === 1 ? 0 : 1)
  fetch()
}

async function remove(row: any) {
  await ElMessageBox.confirm('确定删除该商品？', '提示', { type: 'warning' })
  await adminApi.deleteProduct(row.id)
  ElMessage.success('已删除')
  fetch()
}

onMounted(async () => {
  // 用 admin 接口获取所有分类（含禁用、含子分类），并拍平树
  const tree = (await adminApi.getAdminCategories()) as any[]
  const flat: any[] = []
  const walk = (nodes: any[], depth: number) => {
    for (const n of nodes) {
      flat.push({ id: n.id, name: '\u3000'.repeat(depth) + n.name, disabled: n.status === 0 })
      if (n.children?.length) walk(n.children, depth + 1)
    }
  }
  walk(tree, 0)
  categories.value = flat
  fetch()
})
</script>

<style scoped>
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; .title { margin: 0; } }
.filter-bar { display: flex; gap: 12px; margin-bottom: 16px; }

.image-uploader {
  :deep(.el-upload) {
    width: 120px;
    height: 120px;
    border: 1px dashed #d9d9d9;
    border-radius: 6px;
    cursor: pointer;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: border-color 0.2s;
    &:hover { border-color: #409eff; }
  }
  .uploader-icon { font-size: 28px; color: #8c939d; }
  .preview { width: 100%; height: 100%; display: block; }
  .tip { font-size: 12px; color: #909399; margin-top: 6px; }
}

/* SKU 子表单样式 */
.sku-editor {
  width: 100%;
  .sku-tip {
    font-size: 12px;
    color: #909399;
    margin-bottom: 8px;
    padding: 6px 10px;
    background: #f5f7fa;
    border-radius: 4px;
    line-height: 1.6;
    code {
      background: #fff;
      color: #e74c3c;
      padding: 1px 5px;
      border-radius: 3px;
      font-family: 'Consolas', 'Monaco', monospace;
    }
  }
  .sku-actions {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 8px;
    .sku-summary {
      font-size: 12px;
      color: #606266;
    }
  }
}
</style>
