const money = new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS' })

export const formatMoney = (cents: number) => money.format(cents / 100)

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' })

// Convierte "1250,50" o "1250.5" a centavos (125050). Devuelve null si no es válido.
export function parseMoneyToCents(input: string): number | null {
  const normalized = input.trim().replace(',', '.')
  if (!/^\d+(\.\d{1,2})?$/.test(normalized)) return null
  const [units, decimals = ''] = normalized.split('.')
  return Number(units) * 100 + Number(decimals.padEnd(2, '0'))
}