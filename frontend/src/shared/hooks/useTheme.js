import { useState } from 'react'

const CLE = 'skinlens-theme'

/** Thème de l'espace connecté, mémorisé dans ce navigateur. Sans stockage, on reste en clair. */
export function useTheme() {
  const [sombre, setSombre] = useState(() => {
    try {
      return localStorage.getItem(CLE) === 'sombre'
    } catch {
      return false
    }
  })
  const choisir = (valeur) => {
    setSombre(valeur)
    try {
      localStorage.setItem(CLE, valeur ? 'sombre' : 'clair')
    } catch {
      // Navigation privée ou stockage bloqué : le choix vaut pour cette visite seulement.
    }
  }
  return [sombre, choisir]
}
