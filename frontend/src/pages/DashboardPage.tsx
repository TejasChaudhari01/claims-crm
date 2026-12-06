import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, type DashboardSummary } from '../api'
import { money } from '../format'

export function DashboardPage() {
  const [dash, setDash] = useState<DashboardSummary | null>(null)
  const [narrative, setNarrative] = useState('')
  const [source, setSource] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let alive = true
    ;(async () => {
      try {
        const data = await api.dashboard()
        if (alive) setDash(data)
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : 'Failed to load dashboard')
      } finally {
        if (alive) setLoading(false)
      }
    })()
    return () => {
      alive = false
    }
  }, [])

  async function loadNarrative() {
    setBusy(true)
    setError('')
    try {
      const data = await api.dashboardNarrative()
      setNarrative(data.summary)
      setSource(data.source)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Narrative failed')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <p className="text-[var(--muted)]">Loading recoveries…</p>
  if (!dash) return <p className="text-[var(--danger)]">{error || 'No dashboard data'}</p>

  const hospitalData = dash.by_hospital.map((row) => ({
    name: row.hospital.replace(' Hospital', '').replace(' Medical Center', '').replace(' Health System', ''),
    recovered: Number(row.recovered),
  }))
  const trendData = dash.monthly_trend.map((row) => ({
    month: row.month,
    recovered: Number(row.recovered),
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="display text-3xl font-semibold text-[var(--teal)]">Recoveries</h1>
          <p className="mt-1 text-[var(--muted)]">Money that has actually arrived from payers.</p>
        </div>
        <button
          type="button"
          onClick={loadNarrative}
          disabled={busy}
          className="rounded-xl border border-[var(--line)] bg-white px-4 py-2 text-sm font-semibold hover:bg-[#f7faf8]"
        >
          {busy ? 'Writing narrative…' : 'AI dashboard narrative'}
        </button>
      </div>

      {error ? <p className="rounded-lg bg-[#fdeceb] px-3 py-2 text-[var(--danger)]">{error}</p> : null}

      {narrative ? (
        <section className="rounded-2xl border border-[var(--line)] bg-[#f7faf8] p-5">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-[var(--teal)]">AI narrative</h2>
            <span className="text-xs uppercase tracking-wide text-[var(--muted)]">{source}</span>
          </div>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed">{narrative}</p>
        </section>
      ) : null}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {[
          ['Recovered this month', money(dash.recovered_this_month)],
          ['Recovered all time', money(dash.recovered_all_time)],
          ['Open balance', money(dash.open_balance)],
          ['Open claims', String(dash.open_claims)],
          ['Overdue appeals', String(dash.overdue_appeals)],
          ['Due within 14 days', String(dash.due_soon)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-[var(--line)] bg-white px-5 py-4">
            <p className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</p>
            <p className="display mt-2 text-3xl font-semibold text-[var(--teal)]">{value}</p>
          </div>
        ))}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">By hospital</h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={hospitalData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#d5e0dc" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={60} />
                <YAxis tickFormatter={(v) => `$${Math.round(v / 1000)}k`} width={48} />
                <Tooltip formatter={(value) => money(Number(value ?? 0))} />
                <Bar dataKey="recovered" fill="#1f6f6a" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Monthly trend</h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#d5e0dc" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tickFormatter={(v) => `$${Math.round(v / 1000)}k`} width={48} />
                <Tooltip formatter={(value) => money(Number(value ?? 0))} />
                <Bar dataKey="recovered" fill="#c45c26" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
        <h2 className="display text-xl font-semibold text-[var(--teal)]">By payer</h2>
        <ul className="mt-4 divide-y divide-[var(--line)]">
          {dash.by_payer.map((row) => (
            <li key={row.payer} className="flex items-center justify-between py-3">
              <span>{row.payer}</span>
              <span className="font-semibold">{money(row.recovered)}</span>
            </li>
          ))}
          {dash.by_payer.length === 0 ? <li className="py-6 text-[var(--muted)]">No matched payments yet.</li> : null}
        </ul>
      </section>
    </div>
  )
}
