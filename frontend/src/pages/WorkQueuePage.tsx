import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type ClaimListItem } from '../api'
import { DeadlineBadge, StatusBadge } from '../components/StatusBadge'
import { money, shortDate } from '../format'

export function WorkQueuePage() {
  const [claims, setClaims] = useState<ClaimListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    ;(async () => {
      try {
        const data = await api.workQueue()
        if (alive) setClaims(data)
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : 'Failed to load queue')
      } finally {
        if (alive) setLoading(false)
      }
    })()
    return () => {
      alive = false
    }
  }, [])

  const overdue = claims.filter((c) => c.deadline_known && (c.days_to_deadline ?? 0) < 0).length
  const dueSoon = claims.filter((c) => c.deadline_known && (c.days_to_deadline ?? 99) >= 0 && (c.days_to_deadline ?? 99) <= 14).length

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="display text-3xl font-semibold text-[var(--teal)]">Today’s work queue</h1>
          <p className="mt-1 max-w-2xl text-[var(--muted)]">
            Open claims only, ordered by appeal deadline first, then balance still owed.
          </p>
        </div>
        <div className="flex gap-3 text-sm">
          <div className="rounded-xl border border-[var(--line)] bg-white px-4 py-3">
            <p className="text-[var(--muted)]">In queue</p>
            <p className="text-xl font-semibold">{claims.length}</p>
          </div>
          <div className="rounded-xl border border-[var(--line)] bg-white px-4 py-3">
            <p className="text-[var(--muted)]">Overdue</p>
            <p className="text-xl font-semibold text-[var(--danger)]">{overdue}</p>
          </div>
          <div className="rounded-xl border border-[var(--line)] bg-white px-4 py-3">
            <p className="text-[var(--muted)]">Due ≤14d</p>
            <p className="text-xl font-semibold text-[var(--warn)]">{dueSoon}</p>
          </div>
        </div>
      </div>

      {loading ? <p className="text-[var(--muted)]">Loading queue…</p> : null}
      {error ? <p className="rounded-lg bg-[#fdeceb] px-3 py-2 text-[var(--danger)]">{error}</p> : null}

      {!loading && !error && claims.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[var(--line)] bg-white px-6 py-16 text-center">
          <p className="display text-2xl text-[var(--teal)]">Queue is clear</p>
          <p className="mt-2 text-[var(--muted)]">Import hospital files or reopen a closed claim to see work here.</p>
          <Link to="/import" className="mt-4 inline-block font-semibold text-[var(--teal-mid)]">
            Go to Import →
          </Link>
        </div>
      ) : null}

      <div className="overflow-hidden rounded-2xl border border-[var(--line)] bg-white">
        <div className="hidden grid-cols-[1.1fr_1fr_0.8fr_0.7fr_0.7fr_0.7fr] gap-3 border-b border-[var(--line)] bg-[#f7faf8] px-4 py-3 text-xs font-semibold uppercase tracking-wide text-[var(--muted)] lg:grid">
          <span>Claim</span>
          <span>Hospital / payer</span>
          <span>Deadline</span>
          <span>Status</span>
          <span>Balance</span>
          <span>Follow-up</span>
        </div>
        <ul>
          {claims.map((claim) => (
            <li key={claim.id} className="border-b border-[var(--line)] last:border-b-0">
              <Link
                to={`/claims/${claim.id}`}
                className="grid gap-3 px-4 py-4 transition hover:bg-[#f7faf8] lg:grid-cols-[1.1fr_1fr_0.8fr_0.7fr_0.7fr_0.7fr] lg:items-center"
              >
                <div>
                  <p className="font-semibold text-[var(--teal)]">#{claim.claim_number}</p>
                  <p className="text-sm text-[var(--muted)]">{claim.patient_ref} · {claim.denial_reason || 'No reason'}</p>
                </div>
                <div>
                  <p className="font-medium">{claim.hospital_name}</p>
                  <p className="text-sm text-[var(--muted)]">{claim.payer_name || 'Payer unknown'}</p>
                </div>
                <div className="flex items-center gap-2">
                  <DeadlineBadge days={claim.days_to_deadline} known={claim.deadline_known} />
                  <span className="text-sm text-[var(--muted)]">{shortDate(claim.appeal_deadline)}</span>
                </div>
                <StatusBadge status={claim.status} />
                <div>
                  <p className="font-semibold">{money(claim.balance_owed)}</p>
                  <p className="text-xs text-[var(--muted)]">of {money(claim.expected_amount)}</p>
                </div>
                <p className="text-sm text-[var(--muted)]">{shortDate(claim.next_follow_up)}</p>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
