import { useEffect, useState } from 'react'
import { apiFichier } from '../../shared/api/client'
import { useSession } from './useSession'

/** Une balise <img> ne peut pas envoyer le jeton : le fichier est téléchargé puis affiché. */
export function useFichier(chemin) {
  const { getToken } = useSession()
  const [etat, setEtat] = useState({ source: null, echec: false })

  useEffect(() => {
    if (!chemin) return
    const controleur = new AbortController()
    let source
    getToken()
      .then((token) => apiFichier(chemin, { token, signal: controleur.signal }))
      .then((fichier) => {
        source = URL.createObjectURL(fichier)
        setEtat({ source, echec: false })
      })
      .catch((erreur) => {
        if (erreur.name !== 'AbortError') setEtat({ source: null, echec: true })
      })
    return () => {
      controleur.abort()
      if (source) URL.revokeObjectURL(source)
    }
  }, [chemin, getToken])

  return etat
}
