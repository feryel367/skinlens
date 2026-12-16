import { useState } from 'react'

/** Identifiants apparus depuis le chargement précédent (null tant que rien n'est chargé). */
export function useNouveaux(ids) {
  const cle = ids?.join(',') ?? null
  const [etat, setEtat] = useState({ cle: null, vus: null, nouveaux: new Set() })
  if (cle !== null && cle !== etat.cle) {
    setEtat({
      cle,
      vus: new Set(ids),
      nouveaux: etat.vus ? new Set(ids.filter((id) => !etat.vus.has(id))) : new Set(),
    })
  }
  return etat.nouveaux
}
