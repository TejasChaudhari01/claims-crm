import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type ClaimDetail } from '../api'
import { DeadlineBadge, StatusBadge } from '../components/StatusBadge'
import { money, shortDate } from '../format'

const STATUSES = ['New', 'In Review', 'Appealed', 'Paid', 'Denied - Final']

export function ClaimDetailPage() {
  const { id } = useParams()
  const claimId = Number(id)
  const [claim, setClaim] = useState<ClaimDetail | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [status, setStatus] = useState('New')
  const [statusReason, setStatusReason] = useState('')
  const [activityType, setActivityType] = useState('Call')
  const [activityNote, setActivityNote] = useState('')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editNote, setEditNote] = useState('')
  const [editReason, setEditReason] = useState('')
  const [aiSummary, setAiSummary] = useState('')
  const [aiSource, setAiSource] = useState('')
  const [busy, setBusy] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const data = await api.claim(claimId)
      setClaim(data)
      setStatus(data.status)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load claim')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!Number.isFinite(claimId)) return
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claimId])

  async function onStatus(e: FormEvent) {
    e.preventDefault()
    setBusy('status')
    setError('')
    try {
      const data = await api.updateStatus(claimId, { status, reason: statusReason })
      setClaim(data)
      setStatusReason('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Status update failed')
    } finally {
      setBusy('')
    }
  }

  async function onActivity(e: FormEvent) {
    e.preventDefault()
    setBusy('activity')
    setError('')
    try {
      const data = await api.addActivity(claimId, { type: activityType, note: activityNote })
      setClaim(data)
      setActivityNote('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save activity')
    } finally {
      setBusy('')
    }
  }

  async function onCorrect(e: FormEvent) {
    e.preventDefault()
    if (editingId == null) return
    setBusy('correct')
    try {
      const data = await api.correctActivity(claimId, editingId, {
        note: editNote,
        correction_reason: editReason,
      })
      setClaim(data)
      setEditingId(null)
      setEditNote('')
      setEditReason('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Correction failed')
    } finally {
      setBusy('')
    }
  }

  async function onAi() {
    setBusy('ai')
    setError('')
    try {
      const data = await api.claimSummary(claimId)
      setAiSummary(data.summary)
      setAiSource(data.source)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI summary failed')
    } finally {
      setBusy('')
    }
  }

  if (loading) return <p className="text-[var(--muted)]">Loading claim…</p>
  if (!claim) return <p className="text-[var(--danger)]">{error || 'Claim not found'}</p>

  return (
    <div className="space-y-6">
      <div>
        <Link to="/" className="text-sm font-medium text-[var(--teal-mid)]">
          ← Back to queue
        </Link>
        <div className="mt-3 flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="display text-3xl font-semibold text-[var(--teal)]">Claim #{claim.claim_number}</h1>
              <StatusBadge status={claim.status} />
              <DeadlineBadge days={claim.days_to_deadline} known={claim.deadline_known} />
            </div>
            <p className="mt-1 text-[var(--muted)]">
              {claim.hospital_name} · {claim.payer_name || 'Payer unknown'} · {claim.patient_ref}
            </p>
          </div>
          <button
            type="button"
            onClick={onAi}
            disabled={busy === 'ai'}
            className="rounded-xl border border-[var(--line)] bg-white px-4 py-2 text-sm font-semibold hover:bg-[#f7faf8]"
          >
            {busy === 'ai' ? 'Writing summary…' : 'AI claim summary'}
          </button>
        </div>
      </div>

      {error ? <p className="rounded-lg bg-[#fdeceb] px-3 py-2 text-[var(--danger)]">{error}</p> : null}

      {aiSummary ? (
        <section className="rounded-2xl border border-[var(--line)] bg-[#f7faf8] p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold text-[var(--teal)]">AI summary</h2>
            <span className="text-xs uppercase tracking-wide text-[var(--muted)]">{aiSource}</span>
          </div>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed">{aiSummary}</p>
        </section>
      ) : null}

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {[
          ['Balance owed', money(claim.balance_owed)],
          ['Expected', money(claim.expected_amount)],
          ['Paid so far', money(claim.total_paid)],
          ['Billed', money(claim.billed_amount)],
          ['Appeal deadline', shortDate(claim.appeal_deadline)],
          ['Denial received', shortDate(claim.denial_received_date)],
          ['Date of service', shortDate(claim.date_of_service)],
          ['Next follow-up', shortDate(claim.next_follow_up)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-[var(--line)] bg-white px-4 py-3">
            <p className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</p>
            <p className="mt-1 text-lg font-semibold">{value}</p>
          </div>
        ))}
      </section>

      <p className="rounded-xl border border-[var(--line)] bg-white px-4 py-3 text-sm">
        <span className="font-semibold">Denial reason:</span> {claim.denial_reason || 'Not provided'}
      </p>

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={onStatus} className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Update status</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Reopening a final denial requires a reason. Payment status should reflect money received.
          </p>
          <label className="mt-4 block text-sm font-medium">
            Status
            <select className="mt-1 w-full rounded-xl border border-[var(--line)] px-3 py-2" value={status} onChange={(e) => setStatus(e.target.value)}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label className="mt-3 block text-sm font-medium">
            Reason / note
            <textarea
              className="mt-1 min-h-24 w-full rounded-xl border border-[var(--line)] px-3 py-2"
              value={statusReason}
              onChange={(e) => setStatusReason(e.target.value)}
              placeholder={claim.status === 'Denied - Final' ? 'Required to reopen' : 'Optional context'}
            />
          </label>
          <button
            type="submit"
            disabled={busy === 'status'}
            className="mt-4 rounded-xl bg-[var(--teal)] px-4 py-2 font-semibold text-white disabled:opacity-60"
          >
            {busy === 'status' ? 'Saving…' : 'Save status'}
          </button>
        </form>

        <form onSubmit={onActivity} className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Log work</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Calls, emails, chats, and notes. You can correct an entry later.</p>
          <label className="mt-4 block text-sm font-medium">
            Type
            <select className="mt-1 w-full rounded-xl border border-[var(--line)] px-3 py-2" value={activityType} onChange={(e) => setActivityType(e.target.value)}>
              {['Call', 'Email', 'Chat', 'Note'].map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          <label className="mt-3 block text-sm font-medium">
            What happened
            <textarea
              required
              className="mt-1 min-h-24 w-full rounded-xl border border-[var(--line)] px-3 py-2"
              value={activityNote}
              onChange={(e) => setActivityNote(e.target.value)}
              placeholder="Rep said appeal was received; call back in 30 days."
            />
          </label>
          <button
            type="submit"
            disabled={busy === 'activity'}
            className="mt-4 rounded-xl bg-[var(--teal)] px-4 py-2 font-semibold text-white disabled:opacity-60"
          >
            {busy === 'activity' ? 'Saving…' : 'Add activity'}
          </button>
        </form>
      </div>

      <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
        <h2 className="display text-xl font-semibold text-[var(--teal)]">Activity history</h2>
        <ul className="mt-4 space-y-4">
          {claim.activities.map((activity) => (
            <li key={activity.id} className="border-b border-[var(--line)] pb-4 last:border-b-0">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-semibold">
                  {activity.type} · {activity.author_name}
                </p>
                <p className="text-sm text-[var(--muted)]">{shortDate(activity.activity_date)}</p>
              </div>
              <p className="mt-2 text-sm leading-relaxed">{activity.note}</p>
              {activity.corrected_at ? (
                <p className="mt-2 text-xs text-[var(--muted)]">
                  Corrected {shortDate(activity.corrected_at)}
                  {activity.correction_reason ? ` · ${activity.correction_reason}` : ''}
                  {activity.previous_note ? ` · was: “${activity.previous_note}”` : ''}
                </p>
              ) : null}
              {editingId === activity.id ? (
                <form onSubmit={onCorrect} className="mt-3 space-y-2 rounded-xl bg-[#f7faf8] p-3">
                  <textarea className="w-full rounded-lg border border-[var(--line)] px-3 py-2" value={editNote} onChange={(e) => setEditNote(e.target.value)} required />
                  <input
                    className="w-full rounded-lg border border-[var(--line)] px-3 py-2"
                    placeholder="Why are you correcting this?"
                    value={editReason}
                    onChange={(e) => setEditReason(e.target.value)}
                    required
                  />
                  <div className="flex gap-2">
                    <button type="submit" className="rounded-lg bg-[var(--teal)] px-3 py-1.5 text-sm font-semibold text-white">
                      Save correction
                    </button>
                    <button type="button" className="rounded-lg px-3 py-1.5 text-sm" onClick={() => setEditingId(null)}>
                      Cancel
                    </button>
                  </div>
                </form>
              ) : (
                <button
                  type="button"
                  className="mt-2 text-sm font-medium text-[var(--teal-mid)]"
                  onClick={() => {
                    setEditingId(activity.id)
                    setEditNote(activity.note)
                    setEditReason('')
                  }}
                >
                  Correct entry
                </button>
              )}
            </li>
          ))}
          {claim.activities.length === 0 ? <p className="text-sm text-[var(--muted)]">No activities yet.</p> : null}
        </ul>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Payments</h2>
          <ul className="mt-4 space-y-3">
            {claim.payments.map((p) => (
              <li key={p.id} className="flex items-start justify-between gap-3 border-b border-[var(--line)] pb-3 last:border-b-0">
                <div>
                  <p className="font-semibold">{money(p.amount)}</p>
                  <p className="text-sm text-[var(--muted)]">
                    {p.reference} · {shortDate(p.payment_date)}
                  </p>
                  {p.import_note ? <p className="text-xs text-[var(--warn)]">{p.import_note}</p> : null}
                </div>
              </li>
            ))}
            {claim.payments.length === 0 ? <p className="text-sm text-[var(--muted)]">No payments recorded.</p> : null}
          </ul>
        </section>

        <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Status & file history</h2>
          <ul className="mt-4 space-y-3">
            {claim.status_changes.map((s) => (
              <li key={s.id} className="border-b border-[var(--line)] pb-3 text-sm last:border-b-0">
                <p className="font-medium">
                  {s.from_status} → {s.to_status}
                </p>
                <p className="text-[var(--muted)]">
                  {s.user?.full_name || 'Unknown'} · {shortDate(s.created_at)}
                </p>
                {s.reason ? <p className="mt-1">{s.reason}</p> : null}
              </li>
            ))}
            {claim.revisions.map((r) => (
              <li key={`rev-${r.id}`} className="border-b border-[var(--line)] pb-3 text-sm last:border-b-0">
                <p className="font-medium">Superseded file version</p>
                <p className="text-[var(--muted)]">
                  Raw #{r.claim_number_raw} · {r.status} · expected {money(r.expected_amount)} · source{' '}
                  {shortDate(r.source_created_at)}
                </p>
              </li>
            ))}
            {claim.status_changes.length === 0 && claim.revisions.length === 0 ? (
              <p className="text-sm text-[var(--muted)]">No status changes or superseded file versions yet.</p>
            ) : null}
          </ul>
        </section>
      </div>
    </div>
  )
}
