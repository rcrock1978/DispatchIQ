import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import { DispatcherConsole } from './pages/DispatcherConsole'
import { TechnicianRoute } from './pages/TechnicianRoute'

export function App() {
  return (
    <BrowserRouter>
      <nav style={{ padding: '1rem', borderBottom: '1px solid #ccc' }}>
        <Link to="/dispatcher" style={{ marginRight: '1rem' }}>Dispatcher</Link>
        <Link to="/technician">Technician</Link>
      </nav>
      <Routes>
        <Route path="/" element={<DispatcherConsole />} />
        <Route path="/dispatcher" element={<DispatcherConsole />} />
        <Route path="/technician" element={<TechnicianRoute />} />
      </Routes>
    </BrowserRouter>
  )
}
