import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'finance_transactions'

function cleanPayload(values) {
  return {
    occurred_at: values.occurred_at || new Date().toISOString().slice(0, 10),
    tx_type: values.tx_type?.trim() || 'revenue',
    description: values.description?.trim(),
    amount_idr: Number.isFinite(Number(values.amount_idr)) ? Math.max(0, Math.round(Number(values.amount_idr))) : 0,
    tags: Array.isArray(values.tags)
      ? values.tags.filter(Boolean).map((tag) => String(tag).trim()).filter(Boolean)
      : String(values.tags || '')
          .split(',')
          .map((tag) => tag.trim())
          .filter(Boolean),
  }
}

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const financeService = {
  async list({ limit = 250 } = {}) {
    const client = ensureSupabaseClient()
    return runQuery(
      client.from(TABLE_NAME).select('*').order('occurred_at', { ascending: false }).limit(limit),
      'Unable to load finance transactions.',
    )
  },

  async create(values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).insert([payload]).select('*').single(),
      'Unable to create transaction.',
    )
  },

  async update(id, values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).update(payload).eq('id', id).select('*').single(),
      'Unable to update transaction.',
    )
  },

  async remove(id) {
    const client = ensureSupabaseClient()
    await runQuery(
      client.from(TABLE_NAME).delete().eq('id', id),
      'Unable to delete transaction.',
    )
    return id
  },
}

