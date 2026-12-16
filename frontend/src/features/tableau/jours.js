const JOUR_MS = 24 * 60 * 60 * 1000

/** Ajoute les jours sans activité (à zéro) pour garder l'échelle du temps. */
export function joursContinus(parJour, debut) {
  if (parJour.length === 0) return []
  const parCle = Object.fromEntries(parJour.map((j) => [j.jour, j]))
  const jours = []
  const fin = new Date(new Date().toLocaleDateString('en-CA'))
  // Dates à minuit UTC : ajouter 24 h donne toujours le jour suivant.
  for (let jour = new Date(debut || parJour[0].jour); jour <= fin; jour = new Date(jour.getTime() + JOUR_MS)) {
    const cle = jour.toISOString().slice(0, 10)
    jours.push({ jour: cle, recues: parCle[cle]?.recues ?? 0, validees: parCle[cle]?.validees ?? 0 })
  }
  return jours
}
