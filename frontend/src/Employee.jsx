import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import EmployeeModal from './components/employees/EmployeeModal.jsx'
import DeleteEmployeeModal from './components/employees/DeleteEmployeeModal.jsx'
import EmployeeTable from './components/employees/EmployeeTable.jsx'
import { useToast } from './components/ui/toastContext.js'
import { employeeService } from './services/employeeService.js'

const departmentOptions = ['All', 'Operations', 'Warehouse', 'Finance', 'Store', 'HR', 'Logistics']
const statusOptions = ['all', 'active', 'on leave', 'inactive']

function getErrorMessage(error) {
  return error?.message || 'Something went wrong. Please try again.'
}

function createOptimisticEmployee(values) {
  return {
    ...values,
    id: `temp-${crypto.randomUUID()}`,
    created_at: new Date().toISOString(),
  }
}

export default function Employees({ onActivity }) {
  const toast = useToast()
  const firstLoadRef = useRef(true)
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [query, setQuery] = useState('')
  const [department, setDepartment] = useState('All')
  const [status, setStatus] = useState('all')
  const [modalMode, setModalMode] = useState('create')
  const [editingEmployee, setEditingEmployee] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isEmployeeModalOpen, setIsEmployeeModalOpen] = useState(false)

  const loadEmployees = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) {
      setLoading(true)
    } else if (!quiet) {
      setRefreshing(true)
    }

    try {
      const data = await employeeService.list()
      setEmployees(data ?? [])
      firstLoadRef.current = false
      if (!quiet) onActivity?.(`Employee directory synced: ${data?.length ?? 0} records.`)
    } catch (error) {
      toast.error('Employee sync failed', getErrorMessage(error))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [onActivity, toast])

  useEffect(() => {
    queueMicrotask(() => {
      loadEmployees({ quiet: true })
    })
  }, [loadEmployees])

  const filteredEmployees = useMemo(() => {
    const search = query.trim().toLowerCase()

    return employees.filter((employee) => {
      const matchesSearch = !search || [
        employee.employee_code,
        employee.full_name,
        employee.department,
        employee.role,
        employee.email,
        employee.phone,
      ].some((value) => String(value || '').toLowerCase().includes(search))

      const matchesDepartment = department === 'All' || employee.department === department
      const matchesStatus = status === 'all' || employee.status === status

      return matchesSearch && matchesDepartment && matchesStatus
    })
  }, [department, employees, query, status])

  const statusCounts = useMemo(() => ({
    active: employees.filter((employee) => employee.status === 'active').length,
    onLeave: employees.filter((employee) => employee.status === 'on leave').length,
    inactive: employees.filter((employee) => employee.status === 'inactive').length,
  }), [employees])

  function openCreateModal() {
    setModalMode('create')
    setEditingEmployee(null)
    setIsEmployeeModalOpen(true)
  }

  function openEditModal(employee) {
    setModalMode('edit')
    setEditingEmployee(employee)
    setIsEmployeeModalOpen(true)
  }

  function closeEmployeeModal() {
    if (saving) return
    setIsEmployeeModalOpen(false)
    setEditingEmployee(null)
  }

  async function handleCreate(values) {
    if (saving) return

    const optimisticEmployee = createOptimisticEmployee(values)
    setSaving(true)
    setEmployees((current) => [optimisticEmployee, ...current])

    try {
      const created = await employeeService.create(values)
      setEmployees((current) => current.map((employee) =>
        employee.id === optimisticEmployee.id ? created : employee,
      ))
      setIsEmployeeModalOpen(false)
      toast.success('Employee created', `${created.full_name} is now in the directory.`)
      onActivity?.(`Created employee ${created.employee_code}.`)
    } catch (error) {
      setEmployees((current) => current.filter((employee) => employee.id !== optimisticEmployee.id))
      toast.error('Create failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdate(values) {
    if (saving || !editingEmployee) return

    const previousEmployees = employees
    const optimisticEmployee = {
      ...editingEmployee,
      ...values,
    }

    setSaving(true)
    setEmployees((current) => current.map((employee) =>
      employee.id === editingEmployee.id ? optimisticEmployee : employee,
    ))

    try {
      const updated = await employeeService.update(editingEmployee.id, values)
      setEmployees((current) => current.map((employee) =>
        employee.id === editingEmployee.id ? updated : employee,
      ))
      setIsEmployeeModalOpen(false)
      setEditingEmployee(null)
      toast.success('Employee updated', `${updated.full_name} was saved successfully.`)
      onActivity?.(`Updated employee ${updated.employee_code}.`)
    } catch (error) {
      setEmployees(previousEmployees)
      toast.error('Update failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (deleting || !deleteTarget) return

    const previousEmployees = employees
    const target = deleteTarget

    setDeleting(true)
    setEmployees((current) => current.filter((employee) => employee.id !== target.id))
    setDeleteTarget(null)

    try {
      await employeeService.remove(target.id)
      toast.success('Employee deleted', `${target.full_name} was removed from the directory.`)
      onActivity?.(`Deleted employee ${target.employee_code}.`)
    } catch (error) {
      setEmployees(previousEmployees)
      toast.error('Delete failed', getErrorMessage(error))
    } finally {
      setDeleting(false)
    }
  }

  async function handleSubmit(values) {
    if (modalMode === 'edit') {
      await handleUpdate(values)
    } else {
      await handleCreate(values)
    }
  }

  return (
    <>
      <header className="view-header">
        <div>
          <p className="eyebrow">People Operations</p>
          <h1>Employee Management</h1>
          <p>Live Supabase directory for field, store, and operational teams.</p>
        </div>
        <div className="header-actions">
          <button className="ghost-button" onClick={() => loadEmployees()} disabled={refreshing || loading}>
            {refreshing ? 'Syncing...' : 'Sync'}
          </button>
          <button className="primary-button" onClick={openCreateModal}>Add Employee</button>
        </div>
      </header>

      <section className="kpi-grid employee-kpis">
        <button className="kpi-card tone-blue" onClick={() => setStatus('all')}>
          <span>Total Employees</span>
          <strong>{employees.length}</strong>
          <small>Supabase records</small>
        </button>
        <button className="kpi-card tone-green" onClick={() => setStatus('active')}>
          <span>Active</span>
          <strong>{statusCounts.active}</strong>
          <small>Ready for operation</small>
        </button>
        <button className="kpi-card tone-amber" onClick={() => setStatus('on leave')}>
          <span>On Leave</span>
          <strong>{statusCounts.onLeave}</strong>
          <small>Temporarily unavailable</small>
        </button>
        <button className="kpi-card tone-red" onClick={() => setStatus('inactive')}>
          <span>Inactive</span>
          <strong>{statusCounts.inactive}</strong>
          <small>Offboarded or disabled</small>
        </button>
      </section>

      <section className="panel employee-panel">
        <div className="toolbar employee-toolbar">
          <input
            className="field"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search code, name, email, phone..."
          />

          <div className="segmented">
            {departmentOptions.map((option) => (
              <button
                key={option}
                className={department === option ? 'active' : ''}
                onClick={() => setDepartment(option)}
              >
                {option}
              </button>
            ))}
          </div>

          <div className="segmented">
            {statusOptions.map((option) => (
              <button
                key={option}
                className={status === option ? 'active' : ''}
                onClick={() => setStatus(option)}
              >
                {option}
              </button>
            ))}
          </div>

          <button
            className="ghost-button"
            onClick={() => {
              setQuery('')
              setDepartment('All')
              setStatus('all')
            }}
          >
            Reset
          </button>
        </div>

        <EmployeeTable
          employees={filteredEmployees}
          loading={loading}
          onEdit={openEditModal}
          onDelete={setDeleteTarget}
        />

        <div className="table-footer">
          <span>Showing {filteredEmployees.length} of {employees.length} employees</span>
          <span>{refreshing ? 'Refreshing data...' : 'Optimistic updates enabled'}</span>
        </div>
      </section>

      {isEmployeeModalOpen && (
        <EmployeeModal
          key={`${modalMode}-${editingEmployee?.id || 'new'}`}
          mode={modalMode}
          employee={editingEmployee}
          isOpen={isEmployeeModalOpen}
          onClose={closeEmployeeModal}
          onSubmit={handleSubmit}
          saving={saving}
        />
      )}

      {deleteTarget && (
        <DeleteEmployeeModal
          employee={deleteTarget}
          isOpen={Boolean(deleteTarget)}
          onClose={() => !deleting && setDeleteTarget(null)}
          onConfirm={handleDelete}
          deleting={deleting}
        />
      )}
    </>
  )
}
