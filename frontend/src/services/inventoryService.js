import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'inventory_items'

function cleanInventoryPayload(values) {
  return {
    sku: values.sku?.trim(),
    item_name: values.item_name?.trim(),
    category: values.category?.trim(),
    unit: values.unit?.trim() || 'pcs',
    stock: Number.isFinite(Number(values.stock)) ? Number(values.stock) : 0,
    min_stock: Number.isFinite(Number(values.min_stock)) ? Number(values.min_stock) : 0,
    max_stock: Number.isFinite(Number(values.max_stock)) ? Number(values.max_stock) : 0,
    location: values.location?.trim() || null,
    last_updated_at: new Date().toISOString(),
  }
}

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const inventoryService = {
  async list() {
    const client = ensureSupabaseClient()
    return runQuery(
      client.from(TABLE_NAME).select('*').order('last_updated_at', { ascending: false }),
      'Unable to load inventory items.',
    )
  },

  async create(values) {
    const client = ensureSupabaseClient()
    const payload = cleanInventoryPayload(values)
    return runQuery(
      client.from(TABLE_NAME).insert([payload]).select('*').single(),
      'Unable to create inventory item.',
    )
  },

  async update(id, values) {
    const client = ensureSupabaseClient()
    const payload = cleanInventoryPayload(values)
    return runQuery(
      client.from(TABLE_NAME).update(payload).eq('id', id).select('*').single(),
      'Unable to update inventory item.',
    )
  },

  async remove(id) {
    const client = ensureSupabaseClient()
    await runQuery(
      client.from(TABLE_NAME).delete().eq('id', id),
      'Unable to delete inventory item.',
    )
    return id
  },
}

