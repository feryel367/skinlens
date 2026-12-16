// Test système (E2E) : patient → praticien → patient → administrateur, dans un vrai navigateur.
//
// Prérequis : application démarrée (Vite, Django, service d'inférence) et compte administrateur.
//   set SKINLENS_ADMIN_EMAIL=...   set SKINLENS_ADMIN_MDP=...   (jamais écrits dans le code)
//   npm test
// Les comptes créés finissent en @e2e.skinlens.tn ; « manage.py nettoyer_e2e » les supprime.

import { mkdirSync, readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { chromium, firefox } from 'playwright-core'

const BASE = process.env.SKINLENS_URL ?? 'http://localhost:5173'
const ADMIN = process.env.SKINLENS_ADMIN_EMAIL
const ADMIN_MDP = process.env.SKINLENS_ADMIN_MDP
const NAVIGATEUR = process.env.NAVIGATEUR ?? 'msedge' // msedge, chrome ou firefox
const MDP = 'Lentille-derme-42'
const RESULTATS = new URL('./resultats/', import.meta.url)
const PHOTO = new URL('./fixtures/lesion.jpg', import.meta.url).pathname.replace(/^\/(\w:)/, '$1')
const FLOUE = new URL('./fixtures/flou.jpg', import.meta.url).pathname.replace(/^\/(\w:)/, '$1')
const AXE = createRequire(import.meta.url).resolve('axe-core/axe.min.js')

if (!ADMIN || !ADMIN_MDP) {
  console.error('Définir SKINLENS_ADMIN_EMAIL et SKINLENS_ADMIN_MDP.')
  process.exit(2)
}
mkdirSync(RESULTATS, { recursive: true })

const stamp = Date.now()
const patientMail = `patient-${stamp}@e2e.skinlens.tn`
const praticienMail = `praticien-${stamp}@e2e.skinlens.tn`

const moteur = NAVIGATEUR === 'firefox' ? firefox : chromium
const browser = await moteur.launch({
  headless: true,
  ...(NAVIGATEUR === 'firefox' ? {} : { channel: NAVIGATEUR }),
})
const ctx = await browser.newContext({ viewport: { width: 1280, height: 850 }, acceptDownloads: true })
const page = await ctx.newPage()
const erreursJs = []
page.on('pageerror', (e) => erreursJs.push(e.message))

let echecs = 0
const ok = (id, nom, verdict) => {
  if (!verdict) echecs += 1
  console.log(`${verdict ? 'OK  ' : 'FAIL'} ${id} ${nom}`)
}
const capture = (nom) => page.screenshot({ path: new URL(`${nom}.png`, RESULTATS).pathname.slice(1), fullPage: true })
const texte = (t) => page.getByText(t, { exact: false }).first()

/** Accessibilité (WCAG 2 A et AA) : aucune violation critique ou grave n'est tolérée. */
async function accessibilite(id, ecran) {
  // Les contrastes se mesurent sur la page posée : on attend la fin des apparitions
  // (les animations sans fin, comme un point qui bat, ne comptent pas).
  await page.waitForFunction(() =>
    document
      .getAnimations()
      .every(
        (a) =>
          a.playState !== 'running' ||
          a.effect?.getComputedTiming().iterations === Infinity ||
          // La barre du carrousel repart à chaque diapositive : un cycle sans fin, comme le point qui bat.
          a.effect?.target?.classList?.contains('progression'),
      ),
  )
  await page.addScriptTag({ path: AXE })
  const violations = await page.evaluate(async () => {
    const resultat = await window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa'] })
    return resultat.violations
      .filter((v) => ['critical', 'serious'].includes(v.impact))
      .map((v) => `${v.impact} ${v.id} (${v.nodes.length})`)
  })
  ok(id, `accessibilité « ${ecran} » : aucune violation grave`, violations.length === 0)
  if (violations.length) console.log('     ', violations.join(' ; '))
}

async function connexion(email, mdp = MDP) {
  await page.goto(`${BASE}/connexion`)
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Mot de passe', { exact: true }).fill(mdp)
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await page.waitForURL('**/espace')
}
async function deconnexion() {
  await page.getByLabel('Se déconnecter').click()
  await page.waitForURL('**/connexion')
}

// ---------- Administrateur : crée un praticien (B1) ----------
await page.goto(`${BASE}/connexion`)
await accessibilite('E2E-A01', 'connexion')
await connexion(ADMIN, ADMIN_MDP)
await page.goto(`${BASE}/espace/comptes/nouveau-praticien`)
await page.getByLabel('Prénom').fill('Amine')
await page.getByLabel('Nom', { exact: true }).fill('Ali')
await page.getByLabel('E-mail').fill(praticienMail)
await page.getByLabel('Spécialité').fill('Dermatologie')
await page.getByLabel(/Mot de passe/).fill(MDP)
await page.getByRole('button', { name: 'Créer le compte' }).click()
await page.waitForURL('**/espace/comptes')
ok('E2E-01', 'B1 praticien créé par l’administrateur', true)
await deconnexion()

// ---------- Patient : inscription, lésion, consentement, images (B2, RM1, RM3) ----------
await page.goto(`${BASE}/inscription`)
await page.getByLabel('Prénom').fill('Sara')
await page.getByLabel('Nom', { exact: true }).fill('Test')
await page.getByLabel('E-mail').fill(patientMail)
await page.getByLabel('Mot de passe', { exact: true }).fill(MDP)
await page.getByRole('button', { name: 'Créer mon compte' }).click()
await page.getByRole('heading', { name: 'Bonjour Sara' }).waitFor()
await accessibilite('E2E-A02', 'accueil patient')
await page.getByRole('link', { name: 'Mes lésions' }).first().click()
await page.getByRole('link', { name: 'Nouvelle lésion' }).click()
await page.getByLabel('Localisation').selectOption('dos')
await page.getByLabel(/Description/).fill('Tache brune sur l’omoplate')
await page.getByRole('button', { name: 'Continuer : ajouter la photo' }).click()
await page.getByRole('heading', { name: 'Votre consentement' }).waitFor()
ok('E2E-02', 'RM1 consentement demandé avant toute image', (await page.getByLabel(/^Photo \(/).count()) === 0)
await page.getByRole('checkbox').check()
await page.getByRole('button', { name: 'Donner mon consentement' }).click()
await page.getByLabel(/^Photo \(/).setInputFiles(FLOUE)
await page.getByLabel("Type d'image").selectOption('smartphone')
await page.getByRole('button', { name: 'Envoyer' }).click()
await texte('trop floue').waitFor()
ok('E2E-03', 'RM3 image floue refusée avec un conseil', true)
await accessibilite('E2E-A03', 'envoi d’une photo')
const urlLesion = page.url().replace('/analyses/nouvelle?premiere', '')
for (const [rang, type] of ['smartphone', 'dermoscopique'].entries()) {
  if (rang > 0) {
    await page.getByRole('link', { name: 'Ajouter une image' }).click()
    await page.getByRole('heading', { name: 'Ajouter une image' }).waitFor()
  }
  await page.getByLabel(/^Photo \(/).setInputFiles(PHOTO)
  await page.getByLabel("Type d'image").selectOption(type)
  await page.getByRole('button', { name: 'Envoyer' }).click()
  await page.waitForURL(urlLesion)
}
await page.waitForFunction(() => document.querySelectorAll('img.vignette').length === 2)
// Avec n8n, le modèle répond en quelques secondes : la page se met à jour seule.
await page.getByText('Analysée').nth(1).waitFor({ timeout: 30_000 }).catch(() => {})
ok('E2E-04', 'B5 deux images analysées par le modèle', (await page.getByText('Analysée').count()) === 2)
await capture('patient-resultats')

// ---------- Messagerie (B18) : le patient écrit au praticien, en direct ----------
await page.getByRole('button', { name: 'Contacter le praticien' }).first().click()
await page.getByLabel('Votre message').fill('Bonjour, la tache me démange un peu depuis hier.')
await page.getByRole('button', { name: 'Envoyer' }).click()
await texte('la tache me démange').waitFor()
const enDirect = await page.getByText('En direct', { exact: true }).waitFor({ timeout: 10_000 }).then(() => true, () => false)
ok('E2E-19', 'B18 le patient écrit au praticien sur le canal en direct', enDirect)
await accessibilite('E2E-A07', 'discussion avec le praticien')
await deconnexion()

// ---------- Praticien : file, Lab IA, correction (B6, RM4) ----------
await connexion(praticienMail)
await page.locator('tbody tr').first().waitFor()
await accessibilite('E2E-A04', 'accueil praticien')
await page.getByRole('link', { name: 'Ouvrir la file de revue' }).click()
await page.getByLabel('Rechercher').fill(patientMail)
await page.getByRole('button', { name: 'Rechercher' }).click()
await page.waitForFunction(() => document.querySelectorAll('tbody tr').length === 2)
ok('E2E-05', 'B8 recherche du patient par le praticien', true)
await page.getByRole('link', { name: 'Examiner' }).first().click()
await page.locator('figure img').first().waitFor()
ok('E2E-06', 'RM2 les 7 scores sont visibles par le praticien', (await page.locator('progress').count()) === 7)
await page.getByRole('link', { name: 'Ouvrir le Lab IA' }).click()
await page.getByRole('heading', { name: 'AI Analysis Lab' }).waitFor()
ok('E2E-07', 'B11 laboratoire d’IA accessible', await texte('Contrôle qualité').isVisible())
await accessibilite('E2E-A05', 'AI Analysis Lab')
const choix = page.getByRole('radiogroup', { name: 'Classe expliquée' }).getByRole('radio')
await choix.first().waitFor()
await choix.nth(1).click()
await page.locator('img[alt^="Zones qui font pencher"]').waitFor()
ok('E2E-18', 'B6 Grad-CAM par classe : 3 classes, carte de la classe choisie', (await choix.count()) === 3 && (await choix.nth(1).getAttribute('aria-checked')) === 'true')
await capture('lab-cartes')
await page.getByRole('link', { name: "Retour à l'analyse" }).click()
const classe = page.getByLabel('Classe retenue')
await classe.selectOption((await classe.inputValue()) === 'nv' ? 'bkl' : 'nv')
await page.getByRole('button', { name: 'Corriger et valider' }).click()
ok('E2E-08', 'RM4 commentaire exigé pour corriger', await page.getByLabel(/Commentaire/).evaluate((c) => !c.validity.valid))
await page.getByLabel(/Commentaire/).fill('Réseau pigmentaire régulier, aspect bénin.')
await page.getByRole('button', { name: 'Corriger et valider' }).click()
await texte('qui corrige le modèle').waitFor()
ok('E2E-09', 'B6 avis enregistré, formulaire retiré', (await page.getByLabel('Classe retenue').count()) === 0)
await deconnexion()

// ---------- Patient : avis, PDF, clôture (B9, US4.3) ----------
await connexion(patientMail)
await texte('Réseau pigmentaire').waitFor()
ok('E2E-10', 'le patient voit l’avis du praticien', true)
const [telechargement] = await Promise.all([
  page.waitForEvent('download'),
  page.getByRole('button', { name: 'Télécharger le PDF' }).click(),
])
const pdf = new URL(`compte-rendu-${NAVIGATEUR}.pdf`, RESULTATS).pathname.slice(1)
await telechargement.saveAs(pdf)
ok('E2E-11', 'B9 compte rendu PDF téléchargé', readFileSync(pdf).subarray(0, 4).toString() === '%PDF')
await page.getByRole('button', { name: "J'ai pris connaissance" }).click()
await texte('Aucun nouvel avis').waitFor()
await page.getByRole('link', { name: 'Historique', exact: true }).click()
await page.getByLabel('Statut').selectOption('cloturee')
await page.waitForFunction(() => document.querySelectorAll('img.vignette').length === 1)
ok('E2E-12', 'RM4 analyse clôturée : plus de suppression possible', (await page.getByRole('button', { name: 'Supprimer' }).count()) === 0)
await deconnexion()

// ---------- Administrateur : tableau de bord, modèles, journal (B10, B11, B15) ----------
await connexion(ADMIN, ADMIN_MDP)
await page.getByRole('heading', { name: 'Tableau de bord' }).waitFor()
ok('E2E-13', 'B10 matrice de confusion affichée', (await page.locator('table td[title*="Retenue"]').count()) === 49)
await accessibilite('E2E-A06', 'tableau de bord')
await page.getByRole('link', { name: 'Modèles IA' }).click()
await page.getByRole('heading', { name: 'Évaluation des modèles' }).waitFor()
ok('E2E-14', 'B11 une version du modèle est en service', await texte('En service').isVisible())
await page.getByRole('link', { name: "Journal d'audit", exact: true }).click()
await page.getByLabel("E-mail de l'utilisateur").fill(praticienMail)
await page.getByRole('button', { name: 'Rechercher' }).click()
await page.waitForFunction(
  (mail) => [...document.querySelectorAll('tbody tr td:nth-child(2)')].every((c) => c.textContent === mail),
  praticienMail,
)
await page.locator('tbody tr', { hasText: 'Validation' }).getByRole('button').click()
await page.getByLabel("E-mail de l'utilisateur").fill('')
await page.getByRole('button', { name: 'Rechercher' }).click()
await texte('Toutes les traces de l').waitFor()
await page.waitForTimeout(500)
const actions = await page.locator('tbody tr td:nth-child(4)').allInnerTexts()
const attendues = ['Soumission', "Consultation de l'image", 'Validation', 'Export PDF', 'Lecture du résultat']
ok('E2E-15', 'RM5 toute l’histoire de l’analyse est tracée', attendues.every((a) => actions.includes(a)))
await capture('admin-journal')

// ---------- Compatibilité d'affichage : mobile ----------
await page.setViewportSize({ width: 390, height: 844 })
await page.goto(`${BASE}/espace`)
await page.getByRole('heading', { name: 'Tableau de bord' }).waitFor()
ok('E2E-16', 'mobile : aucun défilement horizontal', await page.evaluate(() => document.documentElement.scrollWidth <= 390))

ok('E2E-17', 'aucune erreur JavaScript', erreursJs.length === 0)
if (erreursJs.length) console.log(erreursJs)
await browser.close()
console.log(`${NAVIGATEUR} : ${echecs ? `${echecs} échec(s)` : 'tout est passé'}`)
process.exit(echecs ? 1 : 0)
