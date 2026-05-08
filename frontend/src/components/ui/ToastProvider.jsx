import { useCallback, useMemo, useState } from 'react'
import { ToastContext } from './toastContext.js'

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const dismiss = useCallback((id) => {
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const pushToast = useCallback((toast) => {
    const id = crypto.randomUUID()
    const nextToast = {
      id,
      type: toast.type || 'info',
      title: toast.title,
      message: toast.message,
    }

    setToasts((current) => [nextToast, ...current].slice(0, 4))
    window.setTimeout(() => dismiss(id), toast.duration ?? 4200)
    return id
  }, [dismiss])

  const value = useMemo(() => ({
    success: (title, message) => pushToast({ type: 'success', title, message }),
    error: (title, message) => pushToast({ type: 'error', title, message, duration: 5600 }),
    info: (title, message) => pushToast({ type: 'info', title, message }),
  }), [pushToast])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-stack" role="status" aria-live="polite">
        {toasts.map((toast) => (
          <div className={`toast toast-${toast.type}`} key={toast.id}>
            <div>
              <strong>{toast.title}</strong>
              {toast.message && <span>{toast.message}</span>}
            </div>
            <button type="button" onClick={() => dismiss(toast.id)} aria-label="Dismiss notification">
              x
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
