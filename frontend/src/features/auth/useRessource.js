import { useCallback, useEffect, useState } from 'react'
import { api } from '../../shared/api/client'
import { useIntervalle } from '../../shared/hooks/useMouvement'
import { useSession } from './useSession'

const DEPART = { donnees: null, erreur: null, le: null }

/** Charge une ressource de l'API et expose ses états : attente, données, erreur.
 *  `intervalle` (ms) : la recharge en continu, pour un tableau de bord « en direct ». */
export function useRessource(chemin, { intervalle } = {}) {
  const { getToken, deconnecter } = useSession()
  const [etat, setEtat] = useState(DEPART)
  const [version, setVersion] = useState(0)

  useEffect(() => {
    const controleur = new AbortController()
    getToken()
      .then((token) => api(chemin, { token, signal: controleur.signal }))
      .then((donnees) => setEtat({ donnees, erreur: null, le: Date.now() }))
      .catch((erreur) => {
        if (erreur.name === 'AbortError') return
        if (erreur.status === 401) deconnecter()
        else setEtat({ donnees: null, erreur })
      })
    return () => controleur.abort()
  }, [chemin, getToken, deconnecter, version])

  // recharger garde l'affichage actuel ; reessayer repart de l'écran d'attente.
  const recharger = useCallback(() => setVersion((valeur) => valeur + 1), [])
  const reessayer = useCallback(() => {
    setEtat(DEPART)
    recharger()
  }, [recharger])
  useIntervalle(recharger, intervalle)

  return { ...etat, recharger, reessayer }
}
