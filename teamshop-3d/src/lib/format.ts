const euro = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })

/** 4990 -> "49,90 €" */
export function formatPrice(cents: number): string {
  return euro.format(cents / 100).replace(/\u00a0/g, ' ')
}
