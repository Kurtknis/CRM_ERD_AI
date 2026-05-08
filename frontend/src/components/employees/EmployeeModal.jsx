import { useMemo, useState } from 'react'
import FormField from '../ui/FormField'

const blankEmployee = {
  employee_code: '',
  full_name: '',
  department: '',
  role: '',
  status: 'active',
  email: '',
  phone: '',
}

function validate(values) {
  const errors = {}

  if (!values.employee_code.trim()) errors.employee_code = 'Employee code is required.'
  if (!values.full_name.trim()) errors.full_name = 'Full name is required.'
  if (!values.department.trim()) errors.department = 'Department is required.'
  if (!values.role.trim()) errors.role = 'Role is required.'
  if (!values.status.trim()) errors.status = 'Status is required.'
  if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) errors.email = 'Use a valid email address.'

  return errors
}

export default function EmployeeModal({ mode, employee, isOpen, onClose, onSubmit, saving }) {
  const initialValues = useMemo(() => employee ? {
    employee_code: employee.employee_code || '',
    full_name: employee.full_name || '',
    department: employee.department || '',
    role: employee.role || '',
    status: employee.status || 'active',
    email: employee.email || '',
    phone: employee.phone || '',
  } : blankEmployee, [employee])
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})
  const title = mode === 'edit' ? 'Edit Employee' : 'Add Employee'
  const isDirty = useMemo(() => JSON.stringify(values) !== JSON.stringify(initialValues), [initialValues, values])

  if (!isOpen) return null

  function handleChange(event) {
    const { name, value } = event.target
    setValues((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: '' }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const nextErrors = validate(values)

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors)
      return
    }

    await onSubmit(values)
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <form className="modal-card employee-modal" onSubmit={handleSubmit} onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">Employee Management</p>
            <h2>{title}</h2>
            <span>Maintain clean operational identity and contact records.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={saving} aria-label="Close modal">x</button>
        </div>

        <div className="form-grid">
          <FormField label="Employee Code" name="employee_code" value={values.employee_code} onChange={handleChange} error={errors.employee_code} required placeholder="BF-001" />
          <FormField label="Full Name" name="full_name" value={values.full_name} onChange={handleChange} error={errors.full_name} required placeholder="Rina Prasetyo" />
          <FormField label="Department" name="department" value={values.department} onChange={handleChange} error={errors.department} required placeholder="Operations" />
          <FormField label="Role" name="role" value={values.role} onChange={handleChange} error={errors.role} required placeholder="Operations Lead" />
          <FormField label="Email" name="email" type="email" value={values.email} onChange={handleChange} error={errors.email} placeholder="rina@burgerfighter.co.id" />
          <FormField label="Phone" name="phone" value={values.phone} onChange={handleChange} error={errors.phone} placeholder="+62 812 0000 0000" />
          <FormField label="Status" name="status" error={errors.status} required>
            <select className={errors.status ? 'field field-error' : 'field'} name="status" value={values.status} onChange={handleChange}>
              <option value="active">Active</option>
              <option value="on leave">On Leave</option>
              <option value="inactive">Inactive</option>
            </select>
          </FormField>
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={saving}>Cancel</button>
          <button type="submit" className="primary-button" disabled={saving || (mode === 'edit' && !isDirty)}>
            {saving ? 'Saving...' : mode === 'edit' ? 'Save Changes' : 'Create Employee'}
          </button>
        </div>
      </form>
    </div>
  )
}
