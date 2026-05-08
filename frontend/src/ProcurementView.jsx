import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { procurementService } from './services/procurementService.js'
import { useToast } from './components/ui/toastContext.js'
import ProcurementTable from './components/procurement/ProcurementTable.jsx'
import ProcurementModal from './components/procurement/ProcurementModal.jsx'
import DeleteProcurementModal from './components/procurement/DeleteProcurementModal.jsx'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

function getErrorMessage(error) {
  return error?.message || 'Something went wrong. Please try again.'
}

export default function ProcurementView({ onActivity }) {
  const toast = useToast()
  const firstLoadRef = useRef(true)

  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')

  const [modalMode, setModalMode] = useState('create')
  const [editingRequest, setEditingRequest] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)

  const loadRequests = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) {
      setLoading(true)
    } else if (!quiet) {
      setRefreshing(true)
    }

    try {
      const data = await procurementService.list()
      setRequests(data ?? [])
      firstLoadRef.current = false
      if (!quiet) onActivity?.(`Procurement synced: ${data?.length ?? 0} requests.`)
    } catch (error) {
      toast.error('Procurement sync failed', getErrorMessage(error))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [onActivity, toast])

  useEffect(() => {
    queueMicrotask(() => loadRequests({ quiet: true }))
  }, [loadRequests])

  const filtered = useMemo(() => {
    const search = query.trim().toLowerCase()
    return requests.filter((request) => {
      const matchesSearch = !search || [
        request.request_code,
        request.item_description,
        request.vendor,
        request.category,
        request.requester,
      ].some((value) => String(value || '').toLowerCase().includes(search))

      const matchesStatus = status === 'all' || request.status === status
      return matchesSearch && matchesStatus
    })
  }, [query, requests, status])

  const totals = useMemo(() => {
    const pending = requests.filter((r) => r.status === 'pending' || r.status === 'review').reduce((sum, r) => sum + Number(r.amount_idr || 0), 0)
    const approved = requests.filter((r) => r.status === 'approved').reduce((sum, r) => sum + Number(r.amount_idr || 0), 0)
    return { pending, approved }
  }, [requests])

  function openCreateModal() {
    setModalMode('create')
    setEditingRequest(null)
    setIsModalOpen(true)
  }

  function openEditModal(request) {
    setModalMode('edit')
    setEditingRequest(request)
    setIsModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setIsModalOpen(false)
    setEditingRequest(null)
  }

  async function handleCreate(values) {
    if (saving) return
    setSaving(true)
    try {
      const created = await procurementService.create(values)
      setRequests((current) => [created, ...current])
      setIsModalOpen(false)
      toast.success('Request created', `${created.request_code} is now tracked.`)
      onActivity?.(`Created request ${created.request_code}.`)
    } catch (error) {
      toast.error('Create failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdate(values) {
    if (saving || !editingRequest) return
    const previous = requests
    const optimistic = { ...editingRequest, ...values }
    setSaving(true)
    setRequests((current) => current.map((r) => (r.id === editingRequest.id ? optimistic : r)))
    try {
      const updated = await procurementService.update(editingRequest.id, values)
      setRequests((current) => current.map((r) => (r.id === editingRequest.id ? updated : r)))
      setIsModalOpen(false)
      setEditingRequest(null)
      toast.success('Request updated', `${updated.request_code} saved.`)
      onActivity?.(`Updated request ${updated.request_code}.`)
    } catch (error) {
      setRequests(previous)
      toast.error('Update failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleSubmit(values) {
    if (modalMode === 'edit') return await handleUpdate(values)
    return await handleCreate(values)
  }

  async function handleDelete() {
    if (deleting || !deleteTarget) return
    const target = deleteTarget
    const previous = requests
    setDeleting(true)
    setDeleteTarget(null)
    setRequests((current) => current.filter((r) => r.id !== target.id))
    try {
      await procurementService.remove(target.id)
      toast.success('Request deleted', `${target.request_code} removed.`)
      onActivity?.(`Deleted request ${target.request_code}.`)
    } catch (error) {
      setRequests(previous)
      toast.error('Delete failed', getErrorMessage(error))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <>
      <header className="view-header">
        <div>
          <p className="eyebrow">Purchasing</p>
          <h1>Procurement</h1>
          <p>Zero-based tracking: every request is stored in Supabase with clean statuses.</p>
        </div>
        <div className="header-actions">
          <button className="ghost-button" onClick={() => loadRequests()} disabled={refreshing || loading}>
            {refreshing ? 'Syncing...' : 'Sync'}
          </button>
          <button className="primary-button" onClick={openCreateModal}>New Request</button>
        </div>
      </header>

      <section className="kpi-grid employee-kpis">
        <button className="kpi-card tone-blue" onClick={() => setStatus('all')}>
          <span>Total Requests</span>
          <strong>{requests.length}</strong>
          <small>Supabase records</small>
        </button>
        <button className="kpi-card tone-amber" onClick={() => setStatus('pending')}>
          <span>Pending Value</span>
          <strong>{formatCurrency(totals.pending)}</strong>
          <small>Pending + review</small>
        </button>
        <button className="kpi-card tone-green" onClick={() => setStatus('approved')}>
          <span>Approved Value</span>
          <strong>{formatCurrency(totals.approved)}</strong>
          <small>Completed approvals</small>
        </button>
        <button className="kpi-card tone-red" onClick={() => setStatus('rejected')}>
          <span>Rejected</span>
          <strong>{requests.filter((r) => r.status === 'rejected').length}</strong>
          <small>Rejected requests</small>
        </button>
      </section>

      <section className="panel employee-panel">
        <div className="toolbar employee-toolbar">
          <input
            className="field"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search request code, vendor, description..."
          />

          <div className="segmented">
            {['all', 'pending', 'review', 'approved', 'rejected'].map((option) => (
              <button
                key={option}
                className={status === option ? 'active' : ''}
                onClick={() => setStatus(option)}
              >
                {option}
              </button>
            ))}
          </div>

          <button className="ghost-button" onClick={() => { setQuery(''); setStatus('all') }}>
            Reset
          </button>
        </div>

        <ProcurementTable
          requests={filtered}
          loading={loading}
          onEdit={openEditModal}
          onDelete={setDeleteTarget}
        />

        <div className="table-footer">
          <span>Showing {filtered.length} of {requests.length} requests</span>
          <span>{refreshing ? 'Refreshing data...' : 'Optimistic updates enabled'}</span>
        </div>
      </section>

      {isModalOpen && (
        <ProcurementModal
          key={`${modalMode}-${editingRequest?.id || 'new'}`}
          mode={modalMode}
          request={editingRequest}
          isOpen={isModalOpen}
          onClose={closeModal}
          onSubmit={handleSubmit}
          saving={saving}
        />
      )}

      {deleteTarget && (
        <DeleteProcurementModal
          request={deleteTarget}
          isOpen={Boolean(deleteTarget)}
          onClose={() => !deleting && setDeleteTarget(null)}
          onConfirm={handleDelete}
          deleting={deleting}
        />
      )}
    </>
  )
}

