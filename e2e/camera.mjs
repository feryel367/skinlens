// Test du guide photo avec une vraie photo de téléphone, donnée à Edge comme si c'était sa caméra.
//
//   set CAMERA_PHOTO=C:\chemin\photo.jpg   (sinon fixtures/lesion.jpg)
//   node camera.mjs
// Patient de démonstration : sara.mejri@demo.skinlens.tn (manage.py demo).

import { copyFileSync, mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { chromium } from 'playwright-core'

const BASE = process.env.SKINLENS_URL ?? 'http://localhost:5173'
const PHOTO =
  process.env.CAMERA_PHOTO ?? new URL('./fixtures/lesion.jpg', import.meta.url).pathname.replace(/^\/(\w:)/, '$1')
const RESULTATS = new URL('./resultats/', import.meta.url)
mkdirSync(RESULTATS, { recursive: true })

// Edge lit un fichier .mjpeg comme une caméra : un JPEG seul en est un, il suffit de le renommer.
const FLUX = join(tmpdir(), 'skinlens-camera.mjpeg')
copyFileSync(PHOTO, FLUX)
const browser = await chromium.launch({
  channel: 'msedge',
  headless: true,
  args: ['--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${FLUX}`],
})
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, permissions: ['camera'] })
const page = await ctx.newPage()
const capture = (nom) => page.screenshot({ path: new URL(`${nom}.png`, RESULTATS).pathname.slice(1), fullPage: true })

let echecs = 0
const ok = (id, nom, verdict, detail = '') => {
  if (!verdict) echecs += 1
  console.log(`${verdict ? 'OK  ' : 'FAIL'} ${id} ${nom} ${detail}`)
}

await page.goto(`${BASE}/connexion`)
await page.getByLabel('E-mail').fill('sara.mejri@demo.skinlens.tn')
await page.getByLabel('Mot de passe', { exact: true }).fill('Lentille-derme-42')
await page.getByRole('button', { name: 'Se connecter' }).click()
await page.waitForURL('**/espace')

await page.goto(`${BASE}/espace/lesions/nouvelle`)
await page.getByLabel('Localisation').selectOption('dos')
await page.getByLabel(/Description/).fill('Photo prise avec le guide')
await page.getByRole('button', { name: /Enregistrer|Créer|Continuer/ }).click()
await page.waitForURL('**/analyses/nouvelle**')

await page.getByRole('button', { name: 'Prendre la photo avec le guide' }).click()
const statut = page.getByRole('status').filter({ hasText: /:/ })
await page.waitForFunction(() => document.querySelector('video')?.videoWidth > 0)
await page.waitForTimeout(1500) // quelques mesures du guide
const conseil = await statut.first().textContent()
ok('CAM-01', 'la caméra s’ouvre et le guide donne un conseil en direct', Boolean(conseil), `« ${conseil} »`)
ok('CAM-02', 'la vraie photo est jugée nette, bien éclairée, sur la peau', /Net et bien éclairé/.test(conseil))
const taille = await page.evaluate(() => [document.querySelector('video').videoWidth, document.querySelector('video').videoHeight])
await capture('camera-guide')

await page.getByRole('button', { name: 'Prendre la photo' }).click()
const apercu = page.getByAltText("Aperçu de l'image choisie")
await apercu.waitFor()
const [l, h] = await apercu.evaluate((img) => [img.naturalWidth, img.naturalHeight])
ok('CAM-03', 'recadrage automatique : un carré centré, plus petit que l’image', l === h && l < Math.min(...taille), `${taille.join('×')} → ${l}×${h}`)
ok('CAM-04', 'type « smartphone » choisi tout seul', (await page.getByLabel("Type d'image").inputValue()) === 'smartphone')

await page.getByRole('button', { name: 'Envoyer' }).click()
const accepte = await page
  .waitForURL(/\/espace\/lesions\/[^/]+$/, { timeout: 15000 })
  .then(() => true)
  .catch(() => false)
const refus = accepte ? '' : await page.locator('.text-error').allTextContents()
ok('CAM-05', 'le serveur accepte la photo (contrôle qualité et peau)', accepte, refus && `« ${refus.join(' ')} »`)
if (!accepte) {
  await capture('camera-refus')
  await browser.close()
  process.exit(1)
}
// La liste se recharge seule toutes les 2 s tant que le modèle travaille.
await page
  .getByText(/Confiance insuffisante|Les 3 classes les plus probables/)
  .first()
  .waitFor({ timeout: 60000 })
ok('CAM-06', 'le modèle a analysé la photo, bouton « Écouter » présent', (await page.getByRole('button', { name: 'Écouter' }).count()) > 0)
const zone = page.getByText('Où le modèle a regardé')
if (await zone.count()) {
  await zone.click()
  const halo = await page
    .getByAltText('Votre photo, zone analysée en surbrillance')
    .waitFor({ timeout: 15000 })
    .then(() => true)
    .catch(() => false)
  ok('CAM-07', 'zone regardée par le modèle affichée au patient', halo)
} else {
  ok('CAM-07', 'résultat incertain : caché au patient (RM2), zone cachée aussi', (await page.getByText('Incertain').count()) > 0)
}
await page.waitForTimeout(800)
await capture('camera-resultat')

await browser.close()
console.log(echecs ? `${echecs} échec(s)` : 'Tout est passé.')
process.exit(echecs ? 1 : 0)
