import { useState } from 'react'

const ERREUR_RESEAU = { detail: 'Service indisponible, réessayez dans un instant.' }

/** Exécute une action : état d'attente et erreurs renvoyées par l'API. */
export function useAction(action) {
  const [erreurs, setErreurs] = useState({})
  const [enCours, setEnCours] = useState(false)

  const executer = async (...parametres) => {
    setEnCours(true)
    setErreurs({})
    try {
      await action(...parametres)
    } catch (erreur) {
      setErreurs(erreur.details ?? ERREUR_RESEAU)
    } finally {
      setEnCours(false)
    }
  }

  return { erreurs, enCours, executer }
}

/** Même chose pour un formulaire : l'action reçoit ses valeurs, puis le FormData brut. */
export function useSoumission(action) {
  const { erreurs, enCours, executer } = useAction(action)

  const soumettre = (evenement) => {
    evenement.preventDefault()
    const donnees = new FormData(evenement.currentTarget)
    return executer(Object.fromEntries(donnees), donnees)
  }

  return { erreurs, enCours, soumettre }
}
