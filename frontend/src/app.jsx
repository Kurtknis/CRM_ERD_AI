import Dashboard from './Dashboard.jsx'
import { ToastProvider } from './components/ui/ToastProvider.jsx'

export default function App() {
  return (
    <ToastProvider>
      <Dashboard />
    </ToastProvider>
  )
}
