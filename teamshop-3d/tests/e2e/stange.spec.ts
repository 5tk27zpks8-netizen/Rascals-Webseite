import { expect, test, type ConsoleMessage, type Page } from '@playwright/test'

/** Sammelt Konsolenfehler und Seitenfehler; jeder Test endet mit einer fehlerfreien Konsole. */
function konsole(page: Page): string[] {
  const fehler: string[] = []
  page.on('console', (m: ConsoleMessage) => {
    if (m.type() === 'error') fehler.push(m.text())
  })
  page.on('pageerror', (e) => fehler.push(e.message))
  return fehler
}

test.describe('Modul A/B: Kleiderstange und Detail', () => {
  test('Stange zeigt die Teile der Kategorie und wechselt die Kategorie', async ({ page }) => {
    const fehler = konsole(page)
    await page.goto('/')
    await expect(page.locator('canvas')).toBeVisible()
    const kategorien = page.getByRole('navigation', { name: 'Kategorien' })
    await expect(kategorien.getByRole('button', { name: 'Hoodies' })).toHaveAttribute('aria-pressed', 'true')
    const liste = page.getByRole('list', { name: /Teile an der Stange/ })
    await expect(liste.getByRole('button').first()).toBeAttached()
    const vorher = await liste.getByRole('button').allTextContents()

    await kategorien.getByRole('button', { name: 'Shirts' }).click()
    await expect(page).toHaveURL(/kategorie=/)
    await expect(kategorien.getByRole('button', { name: 'Shirts' })).toHaveAttribute('aria-pressed', 'true')
    await expect.poll(async () => (await liste.getByRole('button').allTextContents()).join('|')).not.toBe(vorher.join('|'))
    expect(fehler).toEqual([])
  })

  test('Detail öffnen und auf die Bestellliste setzen', async ({ page }) => {
    const fehler = konsole(page)
    await page.goto('/produkt/hoodie-navy-college')
    const info = page.getByRole('region', { name: /Details/ })
    await expect(info.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page).toHaveTitle(/Rascals Teamshop/)

    // Größen stehen nur dort, wo die Preis- und Größenliste sie nennt; sonst ein Hinweis und direkt aufnehmen
    const groessen = info.getByRole('group', { name: 'Größe' }).getByRole('button')
    if ((await groessen.count()) > 0) {
      await info.getByRole('button', { name: 'Auf die Bestellliste' }).click()
      await expect(page.getByRole('status')).toHaveText('Bitte zuerst eine Größe wählen')
      await groessen.first().click()
      await expect(groessen.first()).toHaveAttribute('aria-pressed', 'true')
    } else {
      await expect(info.getByText('Größen trägt der Verein noch nach.')).toBeVisible()
    }
    await info.getByRole('button', { name: 'Auf die Bestellliste' }).click()
    // die Bestätigung blendet nach gut 2 s aus; maßgeblich ist der Zähler in der Kopfzeile
    await expect(page.getByLabel('1 Teile')).toBeAttached()

    // Rückseite umschalten
    const ansicht = info.getByRole('group', { name: 'Ansicht' }).getByRole('button')
    await ansicht.nth(1).click()
    await expect(ansicht.nth(1)).toHaveAttribute('aria-pressed', 'true')

    await page.getByRole('link', { name: /Bestellliste/ }).click()
    await expect(page).toHaveURL(/\/bestellliste$/)
    await expect(page.getByRole('heading', { name: 'Bestellliste', level: 1 })).toBeVisible()
    await expect(page.getByRole('button', { name: /entfernen$/ })).toHaveCount(1)
    expect(fehler).toEqual([])
  })

  test('Blättern im Detail und Schließen führt zur Stange zurück', async ({ page }) => {
    const fehler = konsole(page)
    await page.goto('/produkt/hoodie-navy-college')
    await expect(page.getByRole('region', { name: /Details/ })).toBeVisible()
    // Handy: Pfeile ausgeblendet (dort wird gewischt), Desktop: Pfeile blättern zum Nachbarteil
    if (test.info().project.name === 'desktop') {
      const weiter = page.getByRole('button', { name: 'Nächstes Teil' })
      await expect(weiter).toBeVisible()
      const start = page.url()
      await weiter.click()
      await expect.poll(() => page.url()).not.toBe(start)
      await expect(page).toHaveURL(/\/produkt\//)
    }
    await page.getByRole('button', { name: 'Schließen' }).click()
    // Einstieg per Direktlink: Schließen bleibt im Shop
    await expect(page).toHaveURL(/127\.0\.0\.1:5173\/(\?kategorie=.*)?$/)
    await expect(page.getByRole('list', { name: /Teile an der Stange/ })).toBeAttached()
    expect(fehler).toEqual([])
  })

  test('Unbekanntes Produkt führt zurück zur Stange', async ({ page }) => {
    await page.goto('/produkt/gibt-es-nicht')
    await expect(page).not.toHaveURL(/gibt-es-nicht/)
    await expect(page.getByRole('list', { name: /Teile an der Stange/ })).toBeAttached()
  })
})
