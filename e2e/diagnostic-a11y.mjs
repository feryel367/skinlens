// Détail des violations d'accessibilité d'une page (outil de diagnostic, pas un test).
//   node diagnostic-a11y.mjs <email> <mot de passe> <chemin>
import { createRequire } from 'node:module'
import { chromium } from 'playwright-core'

const [email, mdp, chemin] = process.argv.slice(2)
const BASE = process.env.SKINLENS_URL ?? 'http://localhost:5173'
const browser = await chromium.launch({ channel: process.env.NAVIGATEUR ?? 'msedge', headless: true })
const page = await browser.newPage({ viewport: { width: 1280, height: 850 } })
await page.goto(`${BASE}/connexion`)
if (email) {
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Mot de passe').fill(mdp)
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await page.waitForURL('**/espace')
  await page.goto(`${BASE}${chemin}`)
}
await page.waitForTimeout(2500)
await page.addScriptTag({ path: createRequire(import.meta.url).resolve('axe-core/axe.min.js') })
const violations = await page.evaluate(async () => {
  const { violations } = await window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa'] })
  return violations.map((v) => ({
    regle: v.id,
    noeuds: v.nodes.map((n) => {
      const d = n.any[0]?.data ?? {}
      return `${n.target.join(' ')} | ${d.fgColor ?? ''} sur ${d.bgColor ?? ''} = ${d.contrastRatio ?? ''} (attendu ${d.expectedContrastRatio ?? ''})`
    }),
  }))
})
for (const v of violations) {
  console.log(`== ${v.regle} (${v.noeuds.length})`)
  for (const n of [...new Set(v.noeuds)].slice(0, 12)) console.log('  ', n)
}
await browser.close()
