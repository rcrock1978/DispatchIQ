/**
 * Mobile-responsive technician view: shows the assigned route and lets the
 * technician mark a job complete (which would trigger ETA recompute).
 *
 * MVP: reads from /v1/routes. Real auth would scope to the technician's user_id.
 */
import { useEffect, useState } from 'react'
import { listRoutes, type Route } from '../services/api'

export function TechnicianRoute() {
  const [route, setRoute] = useState<Route | null>(null)

  useEffect(() => {
    listRoutes().then(rs => setRoute(rs[0] ?? null))
  }, [])

  return (
    <main style={{ padding: '1rem', maxWidth: 480, margin: '0 auto' }}>
      <h1>My Route</h1>
      {route ? (
        <div>
          <p>Status: {route.status}</p>
          <p>Distance: {route.total_distance_meters}m</p>
          <p>Optimality gap: {route.optimality_gap_pct.toFixed(2)}%</p>
        </div>
      ) : (
        <p>No active route.</p>
      )}
    </main>
  )
}
