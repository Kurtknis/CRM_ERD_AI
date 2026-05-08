import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ensureSupabaseClient } from '../services/supabaseClient.js'
import { financeAnalyticsService } from '../services/financeAnalyticsService.js'

function pctChange(current, previous) {
  if (!Number.isFinite(previous) || previous <= 0) return current > 0 ? 100 : 0
  return ((current - previous) / previous) * 100
}

export function useFinanceRealtime() {
  const client = useMemo(() => ensureSupabaseClient(), [])
  const firstLoadRef = useRef(true)

  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [recentSales, setRecentSales] = useState([])
  const [lowStock, setLowStock] = useState([])

  const [kpis, setKpis] = useState({
    totalRevenue: 0,
    totalTransactions: 0,
    todayRevenue: 0,
    todayTransactions: 0,
    revenueGrowthPct: 0,
    topProductsToday: [],
  })

  const refresh = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) setLoading(true)
    else if (!quiet) setRefreshing(true)

    const [
      allTime,
      today,
      yesterday,
      topToday,
      low,
      recent,
    ] = await Promise.all([
      financeAnalyticsService.getSalesKpisAllTime(),
      financeAnalyticsService.getSalesKpisToday(),
      financeAnalyticsService.getSalesKpisYesterday(),
      financeAnalyticsService.getTopProductsToday(5),
      financeAnalyticsService.getLowStock({ threshold: 10, limit: 8 }),
      financeAnalyticsService.getRecentSales({ limit: 18 }),
    ])

    const totalRevenue = Number(allTime?.total_revenue || 0)
    const totalTransactions = Number(allTime?.total_transactions || 0)
    const todayRevenue = Number(today?.total_revenue || 0)
    const todayTransactions = Number(today?.total_transactions || 0)
    const yesterdayRevenue = Number(yesterday?.total_revenue || 0)

    setKpis({
      totalRevenue,
      totalTransactions,
      todayRevenue,
      todayTransactions,
      revenueGrowthPct: pctChange(todayRevenue, yesterdayRevenue),
      topProductsToday: topToday ?? [],
    })
    setLowStock(low ?? [])
    setRecentSales(recent ?? [])

    firstLoadRef.current = false
    setLoading(false)
    setRefreshing(false)
  }, [])

  useEffect(() => {
    void refresh({ quiet: true })
  }, [refresh])

  useEffect(() => {
    const channel = client.channel('realtime-finance-sales-sync')

    channel.on(
      'postgres_changes',
      { event: 'INSERT', schema: 'public', table: 'sales_transactions' },
      () => {
        void refresh({ quiet: true })
      },
    )

    channel.on(
      'postgres_changes',
      { event: 'UPDATE', schema: 'public', table: 'products' },
      () => {
        void refresh({ quiet: true })
      },
    )

    channel.subscribe()

    return () => {
      void client.removeChannel(channel)
    }
  }, [client, refresh])

  return {
    loading,
    refreshing,
    refresh,
    kpis,
    recentSales,
    lowStock,
  }
}

