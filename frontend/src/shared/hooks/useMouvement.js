import { useEffect, useRef, useState, useSyncExternalStore } from 'react'

const REQUETE = '(prefers-reduced-motion: reduce)'

function abonner(rappel) {
  if (!window.matchMedia) return () => {}
  const media = window.matchMedia(REQUETE)
  media.addEventListener('change', rappel)
  return () => media.removeEventListener('change', rappel)
}

// Sans matchMedia (tests), on se comporte comme sans animation : la valeur finale tout de suite.
const lire = () => !window.matchMedia || window.matchMedia(REQUETE).matches

/** Vrai si l'utilisateur a demandé à son système de réduire les animations. */
export const useMouvementReduit = () => useSyncExternalStore(abonner, lire, () => true)

/** Fait défiler un nombre de sa valeur précédente à la nouvelle, en ralentissant à la fin. */
export function useCompteur(cible, duree = 900) {
  const reduit = useMouvementReduit()
  const [valeur, setValeur] = useState(0)
  const depart = useRef(0)

  useEffect(() => {
    if (reduit) return undefined
    const de = depart.current
    let debut
    let image
    const pas = (instant) => {
      debut ??= instant
      const avancement = Math.min((instant - debut) / duree, 1)
      const courant = de + (cible - de) * (1 - (1 - avancement) ** 3)
      depart.current = courant
      setValeur(courant)
      if (avancement < 1) image = requestAnimationFrame(pas)
    }
    image = requestAnimationFrame(pas)
    return () => cancelAnimationFrame(image)
  }, [cible, duree, reduit])

  return reduit ? cible : valeur
}

/** Relance `rappel` toutes les `intervalle` ms, seulement quand l'onglet est visible. */
export function useIntervalle(rappel, intervalle) {
  const dernier = useRef(rappel)
  useEffect(() => {
    dernier.current = rappel
  })
  useEffect(() => {
    if (!intervalle) return undefined
    const id = setInterval(() => {
      if (document.visibilityState === 'visible') dernier.current()
    }, intervalle)
    return () => clearInterval(id)
  }, [intervalle])
}
