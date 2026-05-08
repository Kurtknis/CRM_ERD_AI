import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'procurement_requests'

function cleanPayload(values) {
  return {
    request_code: values.request_code?.trim(),
    item_description: values.item_description?.trim(),
    category: values.category?.trim() || null,
    vendor: values.vendor?.trim(),
    requester: values.requester?.trim() || null,
    amount_idr: Number.isFinite(Number(values.amount_idr)) ? Math.max(0, Math.round(Number(values.amount_idr))) : 0,
    priority: values.priority?.trim() || 'medium',
    status: values.status?.trim() || 'pending',
    requested_at: values.requested_at || new Date().toISOString().slice(0, 10),
  }
}

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const procurementService = {
  async list() {
    const client = ensureSupabaseClient()
    return runQuery(
      client.from(TABLE_NAME).select('*').order('requested_at', { ascending: false }),
      'Unable to load procurement requests.',
    )
  },

  async create(values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).insert([payload]).select('*').single(),
      'Unable to create procurement request.',
    )
  },

  async update(id, values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).update(payload).eq('id', id).select('*').single(),
      'Unable to update procurement request.',
    )
  },

  async remove(id) {
    const client = ensureSupabaseClient()
    await runQuery(
      client.from(TABLE_NAME).delete().eq('id', id),
      'Unable to delete procurement request.',
    )
    return id
  },
}

