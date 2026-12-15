import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getCart, addToCart, updateCart, removeCart, selectAllCart, clearCart } from '@/api/modules'

export const useCartStore = defineStore('cart', () => {
  const items = ref<any[]>([])
  const totalAmount = ref(0)
  const totalCount = ref(0)

  const selectedCount = computed(() =>
    items.value.filter((i) => i.selected).reduce((sum, i) => sum + i.quantity, 0)
  )

  async function fetchCart() {
    const res: any = await getCart()
    items.value = res.items
    totalAmount.value = res.total_amount
    totalCount.value = res.total_count
  }

  async function add(skuId: number, quantity: number = 1) {
    await addToCart({ sku_id: skuId, quantity })
    await fetchCart()
  }

  async function update(id: number, data: any) {
    await updateCart(id, data)
    await fetchCart()
  }

  async function remove(id: number) {
    await removeCart(id)
    await fetchCart()
  }

  async function selectAll(selected: boolean) {
    await selectAllCart(selected)
    await fetchCart()
  }

  async function clear() {
    await clearCart()
    items.value = []
    totalAmount.value = 0
    totalCount.value = 0
  }

  return { items, totalAmount, totalCount, selectedCount, fetchCart, add, update, remove, selectAll, clear }
})
