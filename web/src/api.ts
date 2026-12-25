const TOKEN_KEY = 'loyalty_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : 'No se pudo conectar con el servidor'
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (typeof options.body === 'string') headers.set('Content-Type', 'application/json')

  const response = await fetch(`/api${path}`, { ...options, headers })

  // Token vencido o inválido: se limpia la sesión y se avisa a la app.
  if (response.status === 401 && token) {
    clearToken()
    window.dispatchEvent(new Event('auth:logout'))
  }

  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
      else if (Array.isArray(body.detail))
        detail = body.detail.map((d: { msg: string }) => d.msg).join('. ')
    } catch {
      // respuesta sin JSON: se deja el texto de estado
    }
    if (response.status >= 500 && detail === response.statusText) {
      detail = 'El servidor no respondió correctamente. ¿Está corriendo la API?'
    }
    throw new ApiError(response.status, detail)
  }

  return response.status === 204 ? (undefined as T) : response.json()
}

export type Merchant = { id: number; name: string; email: string; created_at: string }

export type Customer = {
  id: number
  name: string
  email: string | null
  phone: string | null
  created_at: string
  balance: number
}

export type Transaction = {
  id: number
  points: number
  reason: string
  reward_id: number | null
  created_at: string
}

export type LedgerEntry = { transaction: Transaction; balance: number }

export type Reward = {
  id: number
  name: string
  description: string | null
  cost_points: number
  active: boolean
  created_at: string
}

export type Program = { cents_per_point: number }

const json = (method: string, body: unknown): RequestInit => ({
  method,
  body: JSON.stringify(body),
})

export const api = {
  register: (name: string, email: string, password: string) =>
    request<Merchant>('/auth/register', json('POST', { name, email, password })),

  // El login de FastAPI espera un formulario, con el email en el campo "username".
  login: (email: string, password: string) =>
    request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: new URLSearchParams({ username: email, password }),
    }),

  me: () => request<Merchant>('/auth/me'),
  registrationStatus: () => request<{ open: boolean }>('/auth/registration'),

  listCustomers: () => request<Customer[]>('/customers'),
  getCustomer: (id: number) => request<Customer>(`/customers/${id}`),
  createCustomer: (data: { name: string; email?: string; phone?: string }) =>
    request<Customer>('/customers', json('POST', data)),

  listTransactions: (id: number, limit = 50) =>
    request<Transaction[]>(`/customers/${id}/transactions?limit=${limit}`),
  registerPurchase: (id: number, amountCents: number) =>
    request<LedgerEntry>(
      `/customers/${id}/purchases`,
      json('POST', { amount_cents: amountCents }),
    ),
  redeemReward: (customerId: number, rewardId: number) =>
    request<LedgerEntry>(`/customers/${customerId}/rewards/${rewardId}/redeem`, {
      method: 'POST',
    }),

  listRewards: (includeInactive = false) =>
    request<Reward[]>(`/rewards?include_inactive=${includeInactive}`),
  createReward: (data: { name: string; description?: string; cost_points: number }) =>
    request<Reward>('/rewards', json('POST', data)),
  updateReward: (id: number, data: { active?: boolean }) =>
    request<Reward>(`/rewards/${id}`, json('PATCH', data)),

  getProgram: () => request<Program>('/program'),
  updateProgram: (centsPerPoint: number) =>
    request<Program>('/program', json('PUT', { cents_per_point: centsPerPoint })),
}