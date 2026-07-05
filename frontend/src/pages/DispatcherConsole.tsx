import { useEffect, useState } from 'react'
import { Job, createJob, listJobs, listRoutes, matchJobs } from '../services/api'

export function DispatcherConsole() {
  const [jobs, setJobs] = useState<Job[]>([])
  const [routes, setRoutes] = useState<Awaited<ReturnType<typeof listRoutes>>>([])
  const [error, setError] = useState<string | null>(null)
  const [matchResult, setMatchResult] = useState<string>('')

  const refresh = async () => {
    try {
      const j = await listJobs()
      setJobs(j.items)
      setRoutes(await listRoutes())
    } catch (e) {
      setError(String(e))
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const onCreate = async () => {
    setError(null)
    try {
      await createJob({
        customer_id: '00000000-0000-0000-0000-000000000010',
        required_skills: ['hvac_410a'],
        required_parts: ['CAP-45MF'],
        location: { lat: 37.78, lon: -122.41 },
        address: '456 Market St',
        priority: 'urgent',
      })
      await refresh()
    } catch (e) {
      setError(String(e))
    }
  }

  const onMatch = async () => {
    setError(null)
    try {
      const r = await matchJobs()
      setMatchResult(`matched=${r.matched} unassignable=${r.unassignable}`)
      await refresh()
    } catch (e) {
      setError(String(e))
    }
  }

  return (
    <main style={{ padding: '1rem' }}>
      <h1>Dispatcher Console</h1>
      <div style={{ marginBottom: '1rem' }}>
        <button onClick={onCreate} style={{ marginRight: '0.5rem' }}>Create test job</button>
        <button onClick={onMatch}>Run matching</button>
      </div>
      {error && <p style={{ color: 'red' }}>{error}</p>}
      {matchResult && <p>{matchResult}</p>}
      <h2>Jobs ({jobs.length})</h2>
      <ul>
        {jobs.map(j => (
          <li key={j.id}>
            {j.lifecycle_state} — {j.address} — priority={j.priority} — skills={j.required_skills.join(', ')}
          </li>
        ))}
      </ul>
      <h2>Routes ({routes.length})</h2>
      <ul>
        {routes.map(r => (
          <li key={r.id}>
            {r.status} — distance={r.total_distance_meters}m — gap={r.optimality_gap_pct.toFixed(2)}%
          </li>
        ))}
      </ul>
    </main>
  )
}
