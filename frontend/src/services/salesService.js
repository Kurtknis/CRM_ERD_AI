import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'sales_transactions'

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const salesService = {
  async list({ limit = 20 } = {}) {
    const client = ensureSupabaseClient()
    return runQuery(
      client
        .from(TABLE_NAME)
        .select('*, product:products(id,product_name,category)')
        .order('created_at', { ascending: false })
        .limit(limit),
      'Unable to load sales transactions.',
    )
  },

  async create({ product_id, quantity }) {
    const client = ensureSupabaseClient()
    const payload = {
      product_id,
      quantity: Number.isFinite(Number(quantity)) ? Math.max(1, Math.trunc(Number(quantity))) : 1,
      // unit_price/subtotal/transaction_code are set by DB trigger for safety + consistency.
    }

    return runQuery(
      client.from(TABLE_NAME).insert([payload]).select('*, product:products(id,product_name,category)').single(),
      'Unable to create sale transaction.',
    )
  },
}

