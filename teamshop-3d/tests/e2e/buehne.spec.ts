import { expect, test, type ConsoleMessage, type Page } from '@playwright/test'

function konsole(page: Page): string[] {
  const fehler: string[] = []
  page.on('console', (m: ConsoleMessage) => {
    if (m.type() === 'error') fehler.push(m.text())
  })
  page.on('pageerror', (e) => fehler.push(e.message))
  return fehler
}

test.describe('Modul E: dunkle Bühne', () => {
  test('Pfeile wechseln das Teil, Name und Zähler folgen', async ({ page }) => {
    const fehler = konsole(page)
    await page.goto('/story')
    await expect(page.locator('canvas')).toBeVisible()
    await expect(page).toHaveTitle(/Bühne/)
    const bereich = page.getByRole('region', { name: 'Teil auf der Bühne' })
    const name = bereich.getByRole('heading', { level: 1 })
    await expect(name).not.toBeEmpty()
    const vorher = await name.textContent()
    await expect(bereich.getByText(/^1 \/ \d+$/)).toBeVisible()

    await page.getByRole('button', { name: 'Nächstes Teil' }).click()
    await expect(bereich.getByText(/^2 \/ \d+$/)).toBeVisible()
    await expect(name).not.toHaveText(vorher ?? '')

    await page.keyboard.press('ArrowLeft')
    await expect(bereich.getByText(/^1 \/ \d+$/)).toBeVisible()
    await expect(name).toHaveText(vorher ?? '')
    expect(fehler).toEqual([])
  })

  test('Scroll-Story zeigt die Kapitel aus den Katalogdaten und endet mit dem Weg zur Stange', async ({ page }) => {
    const fehler = konsole(page)
    await page.goto('/story')
    await expect(page.locator('canvas')).toBeVisible()
    const scrollZu = (p: number) => page.evaluate((p) => window.scrollTo(0, p * (document.documentElement.scrollHeight - innerHeight)), p)

    await scrollZu(0.22)
    const text = page.locator('.buehne-text')
    await expect(text.getByRole('heading', { level: 2 })).toBeVisible({ timeout: 15000 })
    await expect(page.getByRole('region', { name: 'Teil auf der Bühne' })).toHaveAttribute('data-weg', 'true')

    await scrollZu(0.37)
    await expect(text.getByText('Veredelung')).toBeVisible({ timeout: 15000 })

    await scrollZu(0.51)
    await expect(text.getByText('Bestellen')).toBeVisible({ timeout: 15000 })
    await expect(text.getByRole('link', { name: 'Im Detail ansehen' })).toHaveAttribute('href', /\/produkt\//)

    await scrollZu(1)
    const ende = page.getByRole('link', { name: 'Zur Kleiderstange' })
    await expect(ende).toBeVisible({ timeout: 15000 })
    await ende.click()
    await expect(page).toHaveURL(/\/$|\/\?/)
    await expect(page.getByRole('navigation', { name: 'Kategorien' })).toBeVisible()
    expect(fehler).toEqual([])
  })
})
