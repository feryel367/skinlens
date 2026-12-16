import { useEffect, useState } from 'react'
import { api } from '../../shared/api/client'

const ETATS = {
  chargement: { couleur: 'status-warning', texte: 'Vérification du serveur' },
  ok: { couleur: 'status-success', texte: 'Serveur et base de données connectés' },
  erreur: { couleur: 'status-error', texte: 'Serveur indisponible' },
}

export default function EtatApi() {
  const [etat, setEtat] = useState('chargement')

  useEffect(() => {
    const controller = new AbortController()
    api('/health/', { signal: controller.signal })
      .then(() => setEtat('ok'))
      .catch((erreur) => {
        if (erreur.name !== 'AbortError') setEtat('erreur')
      })
    return () => controller.abort()
  }, [])

  const { couleur, texte } = ETATS[etat]
  return <span role="status" aria-label={texte} data-etat={etat} className={`status ${couleur}`} />
}
