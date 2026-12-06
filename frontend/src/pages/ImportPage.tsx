import { useState, type FormEvent } from 'react'
import { api, type ImportSummary } from '../api'

type FileKey = 'accounts' | 'claims' | 'payments' | 'activities'

export function ImportPage() {
  const [files, setFiles] = useState<Partial<Record<FileKey, File | null>>>({})
  const [result, setResult] = useState<ImportSummary | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  function setFile(key: FileKey, file: File | null) {
    setFiles((prev) => ({ ...prev, [key]: file }))
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const form = new FormData()
      ;(['accounts', 'claims', 'payments', 'activities'] as FileKey[]).forEach((key) => {
        const file = files[key]
        if (file) form.append(key, file)
      })
      form.append('source_label', 'analyst-upload')
      const data = await api.importFiles(form)
      setResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Import failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="display text-3xl font-semibold text-[var(--teal)]">Import hospital files</h1>
        <p className="mt-1 max-w-2xl text-[var(--muted)]">
          Upload this week’s CSVs in the same format as the sample data. Newer claim versions replace older ones;
          duplicate payment references are skipped.
        </p>
      </div>

      <form onSubmit={onSubmit} className="space-y-4 rounded-2xl border border-[var(--line)] bg-white p-5">
        {(
          [
            ['accounts', 'accounts.csv'],
            ['claims', 'claims.csv'],
            ['payments', 'payments.csv'],
            ['activities', 'activities.csv'],
          ] as Array<[FileKey, string]>
        ).map(([key, label]) => (
          <label key={key} className="block">
            <span className="mb-1 block text-sm font-medium">{label}</span>
            <input
              type="file"
              accept=".csv,text/csv"
              className="block w-full text-sm"
              onChange={(e) => setFile(key, e.target.files?.[0] || null)}
            />
          </label>
        ))}
        {error ? <p className="rounded-lg bg-[#fdeceb] px-3 py-2 text-sm text-[var(--danger)]">{error}</p> : null}
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-[var(--teal)] px-4 py-3 font-semibold text-white disabled:opacity-60"
        >
          {loading ? 'Importing…' : 'Import files'}
        </button>
      </form>

      {result ? (
        <section className="rounded-2xl border border-[var(--line)] bg-white p-5">
          <h2 className="display text-xl font-semibold text-[var(--teal)]">Import batch #{result.batch_id}</h2>
          <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Accounts upserted', result.accounts_upserted],
              ['Claims created', result.claims_created],
              ['Claims updated', result.claims_updated],
              ['Older versions kept', result.claims_skipped_older],
              ['Payments created', result.payments_created],
              ['Payment duplicates', result.payments_duplicates],
              ['Payments unmatched', result.payments_unmatched],
              ['Activities created', result.activities_created],
            ].map(([label, value]) => (
              <div key={label as string} className="rounded-xl bg-[#f7faf8] px-3 py-3">
                <dt className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</dt>
                <dd className="mt-1 text-2xl font-semibold">{value}</dd>
              </div>
            ))}
          </dl>
          {result.warnings.length ? (
            <div className="mt-5">
              <h3 className="font-semibold">Warnings</h3>
              <ul className="mt-2 max-h-64 space-y-1 overflow-auto text-sm text-[var(--muted)]">
                {result.warnings.map((w) => (
                  <li key={w}>• {w}</li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="mt-4 text-sm text-[var(--ok)]">No warnings.</p>
          )}
        </section>
      ) : null}
    </div>
  )
}
