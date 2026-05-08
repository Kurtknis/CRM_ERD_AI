import { ensureSupabaseClient, handleSupabaseError } from './supabaseClient'

const TABLE_NAME = 'employees'

function cleanEmployeePayload(values) {
  return {
    employee_code: values.employee_code?.trim(),
    full_name: values.full_name?.trim(),
    department: values.department?.trim(),
    role: values.role?.trim(),
    status: values.status?.trim(),
    email: values.email?.trim() || null,
    phone: values.phone?.trim() || null,
  }
}

async function runEmployeeQuery(query, fallbackMessage) {
  const { data, error } = await query
  handleSupabaseError(error, fallbackMessage)
  return data
}

export const employeeService = {
  async list() {
    const client = ensureSupabaseClient()

    return runEmployeeQuery(
      client
        .from(TABLE_NAME)
        .select('*')
        .order('id', { ascending: true }),
      'Unable to load employees.',
    )
  },

  async create(values) {
    const client = ensureSupabaseClient()
    const payload = cleanEmployeePayload(values)

    return runEmployeeQuery(
      client
        .from(TABLE_NAME)
        .insert([payload])
        .select('*')
        .single(),
      'Unable to create employee.',
    )
  },

  async update(id, values) {
    const client = ensureSupabaseClient()
    const payload = cleanEmployeePayload(values)

    return runEmployeeQuery(
      client
        .from(TABLE_NAME)
        .update(payload)
        .eq('id', id)
        .select('*')
        .single(),
      'Unable to update employee.',
    )
  },

  async remove(id) {
    const client = ensureSupabaseClient()

    await runEmployeeQuery(
      client
        .from(TABLE_NAME)
        .delete()
        .eq('id', id),
      'Unable to delete employee.',
    )

    return id
  },
}
