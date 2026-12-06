const TOKEN_KEY = 'claims_crm_token'

export type User = {
  id: number
  username: string
  full_name: string
}

export type ClaimListItem = {
  id: number
  account_id: string
  hospital_name: string
  claim_number: string
  patient_ref: string
  payer_name: string
  status: string
  denial_reason: string
  expected_amount: string
  total_paid: string
  balance_owed: string
  appeal_deadline: string | null
  days_to_deadline: number | null
  deadline_known: boolean
  next_follow_up: string | null
  date_of_service: string | null
}

export type ClaimDetail = ClaimListItem & {
  billed_amount: string
  denial_date: string | null
  denial_received_date: string | null
  source_created_at: string | null
  payments: Array<{
    id: number
    payment_date: string | null
    amount: string
    reference: string
    matched: boolean
    import_note: string
  }>
  activities: Array<{
    id: number
    activity_date: string
    type: string
    author_name: string
    note: string
    previous_note: string | null
    corrected_at: string | null
    correction_reason: string | null
  }>
  status_changes: Array<{
    id: number
    from_status: string
    to_status: string
    reason: string
    created_at: string
    user: User | null
  }>
  revisions: Array<{
    id: number
    claim_number_raw: string
    expected_amount: string
    status: string
    source_created_at: string | null
    superseded_at: string
  }>
}

export type DashboardSummary = {
  recovered_this_month: string
  recovered_all_time: string
  open_balance: string
  open_claims: number
  overdue_appeals: number
  due_soon: number
  by_hospital: Array<{ hospital: string; recovered: string }>
  by_payer: Array<{ payer: string; recovered: string }>
  monthly_trend: Array<{ month: string; recovered: string }>
}

export type ImportSummary = {
  batch_id: number
  accounts_upserted: number
  claims_created: number
  claims_updated: number
  claims_skipped_older: number
  payments_created: number
  payments_duplicates: number
  payments_unmatched: number
  activities_created: number
  warnings: string[]
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

function formatErrorDetail(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === 'object' && 'msg' in item) {
          return String((item as { msg: string }).msg)
        }
        return JSON.stringify(item)
      })
      .join('; ')
  }
  if (detail && typeof detail === 'object') return JSON.stringify(detail)
  return 'Request failed'
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {})
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const body = options.body
  const hasContentType = headers.has('Content-Type')
  if (body && !(body instanceof FormData) && !(body instanceof URLSearchParams) && !hasContentType) {
    headers.set('Content-Type', 'application/json')
  }
  const res = await fetch(path, { ...options, headers })
  if (res.status === 401) {
    setToken(null)
    throw new Error('Please sign in again')
  }
  if (!res.ok) {
    let detail: unknown = 'Request failed'
    try {
      const data = await res.json()
      detail = data.detail ?? detail
    } catch {
      /* ignore */
    }
    throw new Error(formatErrorDetail(detail))
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const api = {
  login: async (username: string, password: string) => {
    const body = new URLSearchParams({ username, password })
    const data = await request<{ access_token: string }>('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body,
    })
    setToken(data.access_token)
    return data
  },
  me: () => request<User>('/api/auth/me'),
  workQueue: () => request<ClaimListItem[]>('/api/claims/work-queue'),
  claims: (params: { q?: string; status?: string } = {}) => {
    const qs = new URLSearchParams()
    if (params.q) qs.set('q', params.q)
    if (params.status) qs.set('status', params.status)
    const suffix = qs.toString() ? `?${qs}` : ''
    return request<ClaimListItem[]>(`/api/claims${suffix}`)
  },
  claim: (id: number) => request<ClaimDetail>(`/api/claims/${id}`),
  updateStatus: (id: number, payload: { status: string; reason?: string; next_follow_up?: string | null }) =>
    request<ClaimDetail>(`/api/claims/${id}/status`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  addActivity: (id: number, payload: { type: string; note: string }) =>
    request<ClaimDetail>(`/api/claims/${id}/activities`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  correctActivity: (claimId: number, activityId: number, payload: { note: string; correction_reason: string }) =>
    request<ClaimDetail>(`/api/claims/${claimId}/activities/${activityId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  dashboard: () => request<DashboardSummary>('/api/dashboard'),
  importFiles: (form: FormData) =>
    request<ImportSummary>('/api/imports', { method: 'POST', body: form }),
  claimSummary: (id: number) =>
    request<{ summary: string; source: string }>(`/api/ai/claims/${id}/summary`, { method: 'POST' }),
  dashboardNarrative: () =>
    request<{ summary: string; source: string }>('/api/ai/dashboard/narrative', { method: 'POST' }),
}
