import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, type ClaimListItem } from '../api'
import { DeadlineBadge, StatusBadge } from '../components/StatusBadge'
import { money } from '../format'

const STATUSES = ['', 'New', 'In Review', 'Appealed', 'Paid', 'Denied - Final']

export function ClaimsPage() {
  const [claims, setClaims] = useState<ClaimListItem[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load(nextQ = q, nextStatus = status) {
    setLoading(true)
    setError('')
    try {
      const data = await api.claims({ q: nextQ || undefined, status: nextStatus || undefined })
      setClaims(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load claims')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function onSearch(e: FormEvent) {
    e.preventDefault()
    load()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="display text-3xl font-semibold text-[var(--teal)]">All claims</h1>
        <p className="mt-1 text-[var(--muted)]">Search across claim number, patient ref, payer, or denial reason.</p>
      </div>

      <form onSubmit={onSearch} className="flex flex-col gap-3 rounded-2xl border border-[var(--line)] bg-white p-4 sm:flex-row">
        <input
          className="flex-1 rounded-xl border border-[var(--line)] px-3 py-2"
          placeholder="Search claims…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select
          className="rounded-xl border border-[var(--line)] px-3 py-2"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          {STATUSES.map((s) => (
            <option key={s || 'all'} value={s}>
              {s || 'All statuses'}
            </option>
          ))}
        </select>
        <button type="submit" className="rounded-xl bg-[var(--teal)] px-4 py-2 font-semibold text-white">
          Search
        </button>
      </form>

      {loading ? <p className="text-[var(--muted)]">Loading…</p> : null}
      {error ? <p className="text-[var(--danger)]">{error}</p> : null}

      <div className="overflow-hidden rounded-2xl border border-[var(--line)] bg-white">
        <ul>
          {claims.map((claim) => (
            <li key={claim.id} className="border-b border-[var(--line)] last:border-b-0">
              <Link to={`/claims/${claim.id}`} className="flex flex-col gap-2 px-4 py-4 hover:bg-[#f7faf8] sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="font-semibold text-[var(--teal)]">
                    #{claim.claim_number} · {claim.hospital_name}
                  </p>
                  <p className="text-sm text-[var(--muted)]">
                    {claim.payer_name || 'Unknown payer'} · {claim.patient_ref}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={claim.status} />
                  <DeadlineBadge days={claim.days_to_deadline} known={claim.deadline_known} />
                  <span className="font-semibold">{money(claim.balance_owed)}</span>
                </div>
              </Link>
            </li>
          ))}
        </ul>
        {!loading && claims.length === 0 ? (
          <p className="px-4 py-10 text-center text-[var(--muted)]">No claims match that search.</p>
        ) : null}
      </div>
    </div>
  )
}
