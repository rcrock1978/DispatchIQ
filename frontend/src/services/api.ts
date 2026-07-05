/**
 * Lightweight typed API client. All requests carry the tenant + auth headers
 * from the current principal (MVP: header-based; production: JWT).
 */
export interface Job {
  id: string
  tenant_id: string
  customer_id: string
  required_skills: string[]
  required_parts: string[]
  location: { lat: number; lon: number }
  address: string
  priority: 'low' | 'normal' | 'high' | 'urgent'
  lifecycle_state: 'Open' | 'Assigned' | 'EnRoute' | 'OnSite' | 'InProgress' | 'Completed' | 'Cancelled' | 'OnHold'
  created_at: string
  updated_at: string
  assigned_technician_id: string | null
}

export interface Route {
  id: string
  technician_id: string
  shift_date: string
  status: 'draft' | 'pending_revert' | 'committed' | 'completed'
  total_distance_meters: number
  optimality_gap_pct: number
}

const HEADERS = {
  'X-Tenant-Id': '11111111-1111-1111-1111-111111111111',
  'X-User-Id': '00000000-0000-0000-0000-000000000099',
  'X-Role': 'Dispatcher',
}

export async function listJobs(): Promise<{ items: Job[]; total: number }> {
  const r = await fetch('/v1/jobs', { headers: HEADERS })
  if (!r.ok) throw new Error(`listJobs failed: ${r.status}`)
  return r.json()
}

export async function createJob(body: Partial<Job> & { customer_id: string; required_skills: string[]; location: { lat: number; lon: number }; address: string; priority: Job['priority'] }): Promise<Job> {
  const r = await fetch('/v1/jobs', { method: 'POST', headers: { 'Content-Type': 'application/json', ...HEADERS }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(`createJob failed: ${r.status}: ${await r.text()}`)
  return r.json()
}

export async function matchJobs(): Promise<{ matched: number; unassignable: number; results: Array<{ job_id: string; technician_id: string | null; reason: string | null }> }> {
  const r = await fetch('/v1/jobs/_match', { method: 'POST', headers: HEADERS })
  if (!r.ok) throw new Error(`matchJobs failed: ${r.status}`)
  return r.json()
}

export async function listRoutes(): Promise<Route[]> {
  const r = await fetch('/v1/routes', { headers: HEADERS })
  if (!r.ok) throw new Error(`listRoutes failed: ${r.status}`)
  return r.json()
}
