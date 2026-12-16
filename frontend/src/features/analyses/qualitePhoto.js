// Les mêmes règles que le contrôle qualité du serveur (backend/analyses/domain.py et qualite.py) :
// le patient voit pendant qu'il cadre ce que le serveur refuserait après l'envoi.
export const NETTETE_MIN = 2
export const LUMINOSITE_MIN = 30
export const LUMINOSITE_MAX = 235
export const PEAU_MIN = 0.03

// Le cercle du guide fait 44 % du petit côté ; on garde une marge de peau autour.
export const RAYON_CERCLE = 0.22
const MARGE = 1.6
export const COTE_MIN = 224 // en dessous, le serveur refuse l'image

/** Le carré envoyé au modèle : la lésion y occupe une grande place, comme en dermoscopie. */
export function cadrage(largeur, hauteur) {
  const petit = Math.min(largeur, hauteur)
  const cote = Math.round(Math.min(petit, Math.max(COTE_MIN, petit * RAYON_CERCLE * 2 * MARGE)))
  return { x: Math.round((largeur - cote) / 2), y: Math.round((hauteur - cote) / 2), cote }
}

/** Pixels RGBA (ImageData.data) vers niveaux de gris, avec les coefficients de Pillow. */
export function gris(rgba) {
  const sortie = new Float32Array(rgba.length / 4)
  for (let i = 0; i < sortie.length; i++) {
    sortie[i] = (rgba[i * 4] * 299 + rgba[i * 4 + 1] * 587 + rgba[i * 4 + 2] * 114) / 1000
  }
  return sortie
}

export function luminosite(niveaux) {
  let somme = 0
  for (const v of niveaux) somme += v
  return somme / niveaux.length
}

/** Variance du laplacien, décalé de 128 et borné à 0-255 comme le filtre de Pillow. */
export function nettete(niveaux, cote) {
  let somme = 0
  let carres = 0
  let n = 0
  for (let y = 1; y < cote - 1; y++) {
    for (let x = 1; x < cote - 1; x++) {
      const i = y * cote + x
      const brut = niveaux[i - cote] + niveaux[i + cote] + niveaux[i - 1] + niveaux[i + 1] - 4 * niveaux[i]
      const v = Math.min(255, Math.max(0, Math.round(brut) + 128))
      somme += v
      carres += v * v
      n++
    }
  }
  const moyenne = somme / n
  return carres / n - moyenne * moyenne
}

/** Part des pixels dont la chrominance (Cr, Cb) tombe dans la zone de la peau (Chai et Ngan). */
export function partDePeau(rgba) {
  let peau = 0
  const total = rgba.length / 4
  for (let i = 0; i < rgba.length; i += 4) {
    const [r, g, b] = [rgba[i], rgba[i + 1], rgba[i + 2]]
    const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    if (cr >= 133 && cr <= 173 && cb >= 77 && cb <= 127) peau++
  }
  return peau / total
}

/** Un seul conseil à la fois, le plus bloquant d'abord. */
export function conseil({ luminosite: lumiere, nettete: nette, peau, cote = COTE_MIN }) {
  if (cote < COTE_MIN) return { pret: false, bloque: true, message: 'Caméra trop peu définie : envoyez plutôt un fichier.' }
  if (lumiere < LUMINOSITE_MIN) return { pret: false, message: 'Trop sombre : rapprochez-vous de la lumière.' }
  if (lumiere > LUMINOSITE_MAX) return { pret: false, message: 'Trop de lumière : évitez le reflet direct.' }
  if (peau < PEAU_MIN) return { pret: false, message: 'Centrez la lésion sur la peau, dans le cercle.' }
  if (nette < NETTETE_MIN) return { pret: false, message: 'Image floue : tenez le téléphone immobile.' }
  return { pret: true, message: 'Net et bien éclairé : prenez la photo.' }
}
