/** Les points mesurés sur le jeu de test : seuil, part des images gardées, justesse sur cette part. */
export function pointsSeuil(parSeuil) {
  return Object.entries(parSeuil ?? {})
    .map(([seuil, m]) => ({ seuil: Number(seuil), couverture: m.couverture, justesse: m.justesse }))
    .filter((p) => p.justesse != null)
    .sort((a, b) => a.seuil - b.seuil)
}
