import { createClient } from '@supabase/supabase-js'

const supabaseUrl = normalizeSupabaseUrl(import.meta.env.VITE_SUPABASE_URL)
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

export const hasSupabaseConfig = Boolean(supabaseUrl && supabaseAnonKey)

export const supabase = hasSupabaseConfig
  ? createClient(supabaseUrl, supabaseAnonKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
      },
    })
  : null

export const supabaseConfigError = hasSupabaseConfig
  ? ''
  : 'Supabase belum dikonfigurasi. Isi VITE_SUPABASE_URL dan VITE_SUPABASE_ANON_KEY di file .env.'

function normalizeSupabaseUrl(value) {
  if (!value) return ''

  try {
    return new URL(value).origin
  } catch {
    return value
  }
}

export class ServiceError extends Error {
  constructor(message, details = {}) {
    super(message)
    this.name = 'ServiceError'
    this.details = details
  }
}

export function handleSupabaseError(error, fallbackMessage = 'Database request failed.') {
  if (!error) return

  const message = [
    error.message || fallbackMessage,
    error.hint ? `Hint: ${error.hint}` : '',
    error.details ? `Details: ${error.details}` : '',
  ].filter(Boolean).join(' ')

  throw new ServiceError(message, {
    code: error.code,
    hint: error.hint,
    details: error.details,
  })
}

export function ensureSupabaseClient() {
  if (!supabase) {
    throw new ServiceError(supabaseConfigError || 'Supabase client is not available.')
  }

  return supabase
}
