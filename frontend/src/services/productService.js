import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'products'

function cleanPayload(values) {
  return {
    product_name: values.product_name?.trim(),
    category: values.category?.trim() || null,
    price: Number.isFinite(Number(values.price)) ? Number(values.price) : 0,
    stock: Number.isFinite(Number(values.stock)) ? Math.max(0, Math.trunc(Number(values.stock))) : 0,
  }
}

async function runQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const productService = {
  async list() {
    const client = ensureSupabaseClient()
    return runQuery(
      client.from(TABLE_NAME).select('*').order('product_name', { ascending: true }),
      'Unable to load products.',
    )
  },

  async create(values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).insert([payload]).select('*').single(),
      'Unable to create product.',
    )
  },

  async update(id, values) {
    const client = ensureSupabaseClient()
    const payload = cleanPayload(values)
    return runQuery(
      client.from(TABLE_NAME).update(payload).eq('id', id).select('*').single(),
      'Unable to update product.',
    )
  },

  async remove(id) {
    const client = ensureSupabaseClient()
    await runQuery(
      client.from(TABLE_NAME).delete().eq('id', id),
      'Unable to delete product.',
    )
    return id
  },
}

