import request from './index'

// 认证
export const register = (data: any) => request.post('/auth/register', data)
export const login = (data: any) => request.post('/auth/login', data)
export const logout = () => request.post('/auth/logout')
export const getMe = () => request.get('/auth/me')
export const changePassword = (data: any) => request.post('/auth/change-password', data)
export const updateProfile = (data: any) => request.put('/auth/profile', data)

// 分类
export const getCategories = () => request.get('/categories')

// 商品
export const getProducts = (params: any) => request.get('/products', { params })
export const getProductDetail = (id: number) => request.get(`/products/${id}`)

// 搜索
export const searchProducts = (params: any) => request.get('/search', { params })

// 购物车
export const getCart = () => request.get('/cart')
export const addToCart = (data: any) => request.post('/cart', data)
export const updateCart = (id: number, data: any) => request.put(`/cart/${id}`, data)
export const removeCart = (id: number) => request.delete(`/cart/${id}`)
export const selectAllCart = (selected: boolean) => request.put('/cart/select/all', null, { params: { selected } })
export const clearCart = () => request.delete('/cart')

// 地址
export const getAddresses = () => request.get('/addresses')
export const createAddress = (data: any) => request.post('/addresses', data)
export const updateAddress = (id: number, data: any) => request.put(`/addresses/${id}`, data)
export const deleteAddress = (id: number) => request.delete(`/addresses/${id}`)
export const setDefaultAddress = (id: number) => request.post(`/addresses/${id}/default`)

// 订单
export const createOrder = (data: any) => request.post('/orders', data)
export const createDirectOrder = (data: any) => request.post('/orders/direct', data)
export const getOrders = (params: any) => request.get('/orders', { params })
export const getOrderDetail = (id: number) => request.get(`/orders/${id}`)
export const cancelOrder = (id: number) => request.post(`/orders/${id}/cancel`)
export const confirmOrder = (id: number) => request.post(`/orders/${id}/confirm`)
export const payOrder = (id: number) => request.post(`/orders/${id}/pay`)

// 秒杀
export const getSeckillActivities = () => request.get('/seckill/activities')
export const getSeckillActivity = (id: number) => request.get(`/seckill/${id}`)
export const seckillBuy = (activityId: number, skuId: number) =>
  request.post(`/seckill/${activityId}/buy`, null, { params: { sku_id: skuId } })

// 评价
export const getReviews = (productId: number, params: any) =>
  request.get(`/reviews/product/${productId}`, { params })
export const createReview = (data: any) => request.post('/reviews', data)

// 管理后台
export const adminApi = {
  // Dashboard
  getDashboardStats: () => request.get('/admin/dashboard/stats'),
  getSalesTrend: (days: number) => request.get('/admin/dashboard/sales-trend', { params: { days } }),
  getTopProducts: (limit: number) => request.get('/admin/dashboard/top-products', { params: { limit } }),
  getCategorySales: () => request.get('/admin/dashboard/category-sales'),
  getUserGrowth: (days: number) => request.get('/admin/dashboard/user-growth', { params: { days } }),
  getOrderStatus: () => request.get('/admin/dashboard/order-status'),
  // 用户
  getUsers: (params: any) => request.get('/admin/users', { params }),
  toggleUserStatus: (id: number, status: number) =>
    request.put(`/admin/users/${id}/status`, null, { params: { status } }),
  // 角色权限
  getRoles: () => request.get('/admin/roles'),
  updateRolePermissions: (id: number, permissionIds: number[]) =>
    request.put(`/admin/roles/${id}/permissions`, { permission_ids: permissionIds }),
  getPermissions: () => request.get('/admin/permissions'),
  // 商品
  getAdminProducts: (params: any) => request.get('/admin/products', { params }),
  createProduct: (data: any) => request.post('/admin/products', data),
  updateProduct: (id: number, data: any) => request.put(`/admin/products/${id}`, data),
  deleteProduct: (id: number) => request.delete(`/admin/products/${id}`),
  updateProductStatus: (id: number, status: number) =>
    request.put(`/admin/products/${id}/status`, null, { params: { status } }),
  addSku: (productId: number, data: any) => request.post(`/admin/products/${productId}/skus`, data),
  // SKU 管理：列表/更新/删除（用于商品编辑表单回填与保存）
  listSkus: (productId: number) => request.get(`/admin/products/${productId}/skus`),
  updateSku: (skuId: number, data: any) => request.put(`/admin/products/skus/${skuId}`, data),
  deleteSku: (skuId: number) => request.delete(`/admin/products/skus/${skuId}`),
  // 分类
  getAdminCategories: () => request.get('/admin/categories'),
  createCategory: (data: any) => request.post('/admin/categories', data),
  updateCategory: (id: number, data: any) => request.put(`/admin/categories/${id}`, data),
  deleteCategory: (id: number) => request.delete(`/admin/categories/${id}`),
  // 库存
  getInventory: (params: any) => request.get('/admin/inventory', { params }),
  getWarningList: () => request.get('/admin/inventory/warning'),
  adjustStock: (skuId: number, data: any) => request.post(`/admin/inventory/${skuId}/adjust`, data),
  getInventoryLogs: (params: any) => request.get('/admin/inventory/logs', { params }),
  // 订单
  getAdminOrders: (params: any) => request.get('/admin/orders', { params }),
  getAdminOrderDetail: (id: number) => request.get(`/admin/orders/${id}`),
  updateOrderStatus: (id: number, status: number) =>
    request.put(`/admin/orders/${id}/status`, null, { params: { status } }),
  shipOrder: (id: number, data: any) => request.post(`/admin/orders/${id}/ship`, data),
  refundOrder: (id: number) => request.post(`/admin/orders/${id}/refund`),
  // 秒杀
  getAdminSeckillActivities: () => request.get('/admin/seckill/activities'),
  createSeckillActivity: (data: any) => request.post('/admin/seckill/activities', data),
  addSeckillItem: (activityId: number, data: any) =>
    request.post(`/admin/seckill/activities/${activityId}/items`, data),
  toggleSeckillActivity: (id: number, status: number) =>
    request.put(`/admin/seckill/activities/${id}/status`, null, { params: { status } }),
  updateSeckillItem: (itemId: number, data: any) =>
    request.put(`/admin/seckill/items/${itemId}`, data),
  deleteSeckillItem: (itemId: number) =>
    request.delete(`/admin/seckill/items/${itemId}`),
  // 评价
  getAdminReviews: (params: any) => request.get('/admin/reviews', { params }),
  updateReviewStatus: (id: number, status: number) =>
    request.put(`/admin/reviews/${id}/status`, null, { params: { status } }),
  // 日志
  getLogs: (params: any) => request.get('/admin/logs', { params }),
  // 搜索重索引
  reindexSearch: () => request.post('/admin/search/reindex'),
}

// 文件上传（管理端，需登录）
export async function uploadImage(file: File): Promise<string> {
  const form = new FormData()
  form.append('file', file)
  const res: any = await request.post('/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.url
}

/**
 * 将 SKU 规格 JSON 字符串格式化为友好文本。
 * 例: '{"风格":"简约白"}' → '风格:简约白'
 *     '{"颜色":"深空灰","尺码":"L"}' → '颜色:深空灰 / 尺码:L'
 * 非 JSON 字符串原样返回。
 */
export function formatSpec(spec: string | null | undefined): string {
  if (!spec) return '默认规格'
  try {
    const obj = JSON.parse(spec)
    if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
      const parts = Object.entries(obj).map(([k, v]) => `${k}:${v}`)
      return parts.length ? parts.join(' / ') : '默认规格'
    }
  } catch {
    // 非 JSON，原样返回
  }
  return spec
}
