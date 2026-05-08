import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ensureSupabaseClient } from '../services/supabaseClient.js'
import { productService } from '../services/productService.js'
import { salesService } from '../services/salesService.js'

function startOfTodayIsoDate() {
  const date = new Date()
  date.setHours(0, 0, 0, 0)
  return date.toISOString()
}

export function useSalesRealtime({ recentLimit = 14 } = {}) {
  const client = useMemo(() => ensureSupabaseClient(), [])
  const firstLoadRef = useRef(true)

  const [products, setProducts] = useState([])
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const refresh = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) setLoading(true)
    else if (!quiet) setRefreshing(true)

    const [productRows, txRows] = await Promise.all([
      productService.list(),
      salesService.list({ limit: recentLimit }),
    ])
    setProducts(productRows ?? [])
    setTransactions(txRows ?? [])
    firstLoadRef.current = false
    setLoading(false)
    setRefreshing(false)
  }, [recentLimit])

  useEffect(() => {
    void refresh({ quiet: true })
  }, [refresh])

  useEffect(() => {
    const channel = client.channel('realtime-sales-core')

    channel.on(
      'postgres_changes',
      { event: 'INSERT', schema: 'public', table: 'sales_transactions' },
      (payload) => {
        const row = payload.new
        setTransactions((current) => {
          // Lightweight append; we’ll also refresh in background to get joined product name.
          const next = [{ ...row, product: null }, ...current]
          return next.slice(0, recentLimit)
        })
        void refresh({ quiet: true })
      },
    )

    channel.on(
      'postgres_changes',
      { event: 'UPDATE', schema: 'public', table: 'products' },
      (payload) => {
        const row = payload.new
        setProducts((current) => current.map((p) => (p.id === row.id ? row : p)))
      },
    )

    channel.on(
      'postgres_changes',
      { event: 'INSERT', schema: 'public', table: 'products' },
      (payload) => {
        const row = payload.new
        setProducts((current) => {
          const exists = current.some((p) => p.id === row.id)
          const next = exists ? current : [row, ...current]
          return next.sort((a, b) => String(a.product_name).localeCompare(String(b.product_name)))
        })
      },
    )

    channel.on(
      'postgres_changes',
      { event: 'DELETE', schema: 'public', table: 'products' },
      (payload) => {
        const row = payload.old
        setProducts((current) => current.filter((p) => p.id !== row.id))
      },
    )

    channel.subscribe()

    return () => {
      void client.removeChannel(channel)
    }
  }, [client, recentLimit, refresh])

  const metrics = useMemo(() => {
    const totalRevenue = transactions.reduce((sum, tx) => sum + Number(tx.subtotal || 0), 0)
    const totalTransactions = transactions.length

    const todayStart = new Date(startOfTodayIsoDate()).getTime()
    const todayRevenue = transactions.reduce((sum, tx) => {
      const time = new Date(tx.created_at).getTime()
      if (Number.isFinite(time) && time >= todayStart) return sum + Number(tx.subtotal || 0)
      return sum
    }, 0)

    const quantityByProduct = new Map()
    for (const tx of transactions) {
      const id = tx.product_id
      quantityByProduct.set(id, (quantityByProduct.get(id) || 0) + Number(tx.quantity || 0))
    }

    const topSelling = Array.from(quantityByProduct.entries())
      .map(([productId, qty]) => {
        const product = products.find((p) => p.id === productId) || null
        return {
          product_id: productId,
          product_name: product?.product_name || `#${productId}`,
          quantity: qty,
          category: product?.category || null,
        }
      })
      .sort((a, b) => b.quantity - a.quantity)
      .slice(0, 5)

    const lowStock = products
      .filter((p) => Number(p.stock || 0) <= 10)
      .sort((a, b) => Number(a.stock || 0) - Number(b.stock || 0))
      .slice(0, 6)

    return {
      totalRevenue,
      totalTransactions,
      todayRevenue,
      topSelling,
      lowStock,
    }
  }, [products, transactions])

  return {
    products,
    transactions,
    loading,
    refreshing,
    refresh,
    metrics,
  }
}

