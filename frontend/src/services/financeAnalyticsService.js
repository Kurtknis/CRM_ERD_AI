import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient.js'

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

function startOfDay(date = new Date()) {
  const d = new Date(date)
  d.setHours(0, 0, 0, 0)
  return d
}

function toIso(value) {
  return new Date(value).toISOString()
}

export const financeAnalyticsService = {
  async getSalesKpisAllTime() {
    const client = ensureSupabaseClient()
    const data = await runQuery(
      client.rpc('sales_kpis', { p_start: null, p_end: null }).single(),
      'Unable to load sales KPIs.',
    )
    return data
  },

  async getSalesKpisToday() {
    const client = ensureSupabaseClient()
    const start = toIso(startOfDay())
    const end = toIso(new Date(startOfDay().getTime() + 24 * 60 * 60 * 1000))
    const data = await runQuery(
      client.rpc('sales_kpis', { p_start: start, p_end: end }).single(),
      'Unable to load today KPIs.',
    )
    return data
  },

  async getSalesKpisYesterday() {
    const client = ensureSupabaseClient()
    const start = startOfDay(new Date(Date.now() - 24 * 60 * 60 * 1000))
    const end = startOfDay()
    const data = await runQuery(
      client.rpc('sales_kpis', { p_start: toIso(start), p_end: toIso(end) }).single(),
      'Unable to load yesterday KPIs.',
    )
    return data
  },

  async getTopProductsToday(limit = 5) {
    const client = ensureSupabaseClient()
    const start = toIso(startOfDay())
    const end = toIso(new Date(startOfDay().getTime() + 24 * 60 * 60 * 1000))
    const data = await runQuery(
      client.rpc('sales_top_products', { p_start: start, p_end: end, p_limit: limit }),
      'Unable to load top products.',
    )
    return data ?? []
  },

  async getLowStock({ threshold = 10, limit = 8 } = {}) {
    const client = ensureSupabaseClient()
    return runQuery(
      client
        .from('products')
        .select('*')
        .lte('stock', threshold)
        .order('stock', { ascending: true })
        .limit(limit),
      'Unable to load low stock products.',
    )
  },

  async getRecentSales({ limit = 20 } = {}) {
    const client = ensureSupabaseClient()
    return runQuery(
      client
        .from('sales_transactions')
        .select('*, product:products(id,product_name,category,stock)')
        .order('created_at', { ascending: false })
        .limit(limit),
      'Unable to load recent sales.',
    )
  },
}

