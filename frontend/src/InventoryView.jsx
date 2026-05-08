import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { inventoryService } from './services/inventoryService.js'
import { useToast } from './components/ui/toastContext.js'
import InventoryTable from './components/inventory/InventoryTable.jsx'
import InventoryModal from './components/inventory/InventoryModal.jsx'
import DeleteInventoryModal from './components/inventory/DeleteInventoryModal.jsx'

function getErrorMessage(error) {
  return error?.message || 'Something went wrong. Please try again.'
}

function computeStatus(stock, minStock) {
  const stockValue = Number(stock || 0)
  const minValue = Number(minStock || 0)
  if (stockValue <= minValue * 0.5) return 'critical'
  if (stockValue < minValue) return 'low'
  return 'ok'
}

export default function InventoryView({ onActivity }) {
  const toast = useToast()
  const firstLoadRef = useRef(true)

  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')

  const [modalMode, setModalMode] = useState('create')
  const [editingItem, setEditingItem] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)

  const loadItems = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) {
      setLoading(true)
    } else if (!quiet) {
      setRefreshing(true)
    }

    try {
      const data = await inventoryService.list()
      const normalized = (data ?? []).map((row) => ({
        ...row,
        status: computeStatus(row.stock, row.min_stock),
      }))
      setItems(normalized)
      firstLoadRef.current = false
      if (!quiet) onActivity?.(`Inventory synced: ${normalized.length} SKUs.`)
    } catch (error) {
      toast.error('Inventory sync failed', getErrorMessage(error))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [onActivity, toast])

  useEffect(() => {
    queueMicrotask(() => loadItems({ quiet: true }))
  }, [loadItems])

  const filtered = useMemo(() => {
    const search = query.trim().toLowerCase()
    return items.filter((item) => {
      const matchesSearch = !search || [
        item.sku,
        item.item_name,
        item.category,
        item.location,
      ].some((value) => String(value || '').toLowerCase().includes(search))

      const nextStatus = item.status || computeStatus(item.stock, item.min_stock)
      const matchesStatus = status === 'all' || nextStatus === status
      return matchesSearch && matchesStatus
    })
  }, [items, query, status])

  const statusCounts = useMemo(() => ({
    ok: items.filter((item) => (item.status || computeStatus(item.stock, item.min_stock)) === 'ok').length,
    low: items.filter((item) => (item.status || computeStatus(item.stock, item.min_stock)) === 'low').length,
    critical: items.filter((item) => (item.status || computeStatus(item.stock, item.min_stock)) === 'critical').length,
  }), [items])

  function openCreateModal() {
    setModalMode('create')
    setEditingItem(null)
    setIsModalOpen(true)
  }

  function openEditModal(item) {
    setModalMode('edit')
    setEditingItem(item)
    setIsModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setIsModalOpen(false)
    setEditingItem(null)
  }

  async function handleCreate(values) {
    if (saving) return
    setSaving(true)
    try {
      const created = await inventoryService.create(values)
      const normalized = { ...created, status: computeStatus(created.stock, created.min_stock) }
      setItems((current) => [normalized, ...current])
      setIsModalOpen(false)
      toast.success('Inventory item created', `${normalized.item_name} (${normalized.sku}) added.`)
      onActivity?.(`Created SKU ${normalized.sku}.`)
    } catch (error) {
      toast.error('Create failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdate(values) {
    if (saving || !editingItem) return
    setSaving(true)
    const previous = items
    const optimistic = { ...editingItem, ...values }
    setItems((current) => current.map((row) => (row.id === editingItem.id ? optimistic : row)))

    try {
      const updated = await inventoryService.update(editingItem.id, values)
      const normalized = { ...updated, status: computeStatus(updated.stock, updated.min_stock) }
      setItems((current) => current.map((row) => (row.id === editingItem.id ? normalized : row)))
      setIsModalOpen(false)
      setEditingItem(null)
      toast.success('Inventory updated', `${normalized.sku} saved.`)
      onActivity?.(`Updated SKU ${normalized.sku}.`)
    } catch (error) {
      setItems(previous)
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
    const previous = items
    setDeleting(true)
    setDeleteTarget(null)
    setItems((current) => current.filter((row) => row.id !== target.id))
    try {
      await inventoryService.remove(target.id)
      toast.success('Inventory deleted', `${target.sku} removed.`)
      onActivity?.(`Deleted SKU ${target.sku}.`)
    } catch (error) {
      setItems(previous)
      toast.error('Delete failed', getErrorMessage(error))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <>
      <header className="view-header">
        <div>
          <p className="eyebrow">Stock Control</p>
          <h1>Inventory</h1>
          <p>Live Supabase inventory list. Start from zero and build your real catalog.</p>
        </div>
        <div className="header-actions">
          <button className="ghost-button" onClick={() => loadItems()} disabled={refreshing || loading}>
            {refreshing ? 'Syncing...' : 'Sync'}
          </button>
          <button className="primary-button" onClick={openCreateModal}>Add Item</button>
        </div>
      </header>

      <section className="kpi-grid employee-kpis">
        <button className="kpi-card tone-blue" onClick={() => setStatus('all')}>
          <span>Total SKUs</span>
          <strong>{items.length}</strong>
          <small>Supabase records</small>
        </button>
        <button className="kpi-card tone-green" onClick={() => setStatus('ok')}>
          <span>OK</span>
          <strong>{statusCounts.ok}</strong>
          <small>Healthy stock</small>
        </button>
        <button className="kpi-card tone-amber" onClick={() => setStatus('low')}>
          <span>Low</span>
          <strong>{statusCounts.low}</strong>
          <small>Needs restock</small>
        </button>
        <button className="kpi-card tone-red" onClick={() => setStatus('critical')}>
          <span>Critical</span>
          <strong>{statusCounts.critical}</strong>
          <small>Immediate action</small>
        </button>
      </section>

      <section className="panel employee-panel">
        <div className="toolbar employee-toolbar">
          <input
            className="field"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search sku, name, category, location..."
          />

          <div className="segmented">
            {['all', 'ok', 'low', 'critical'].map((option) => (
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
              setStatus('all')
            }}
          >
            Reset
          </button>
        </div>

        <InventoryTable
          items={filtered}
          loading={loading}
          onEdit={openEditModal}
          onDelete={setDeleteTarget}
        />

        <div className="table-footer">
          <span>Showing {filtered.length} of {items.length} items</span>
          <span>{refreshing ? 'Refreshing data...' : 'Optimistic updates enabled'}</span>
        </div>
      </section>

      {isModalOpen && (
        <InventoryModal
          key={`${modalMode}-${editingItem?.id || 'new'}`}
          mode={modalMode}
          item={editingItem}
          isOpen={isModalOpen}
          onClose={closeModal}
          onSubmit={handleSubmit}
          saving={saving}
        />
      )}

      {deleteTarget && (
        <DeleteInventoryModal
          item={deleteTarget}
          isOpen={Boolean(deleteTarget)}
          onClose={() => !deleting && setDeleteTarget(null)}
          onConfirm={handleDelete}
          deleting={deleting}
        />
      )}
    </>
  )
}

