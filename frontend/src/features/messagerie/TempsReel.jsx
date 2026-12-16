import { useEffect, useMemo, useRef, useState } from 'react'
import { useSession } from '../auth/useSession'
import { TempsReelContexte } from './contextes'

const DELAI_MAX = 30_000
const STABLE = 20_000 // une connexion qui tient 20 s remet l'attente à 1 s

/** WebSocket de l'espace connecté. Jeton dans le premier message, reconnexion de 1 à 30 s. */
export function TempsReelProvider({ children }) {
  const { getToken } = useSession()
  const abonnes = useRef(new Set())
  const canal = useRef(null)
  const [connecte, setConnecte] = useState(false)

  useEffect(() => {
    let arrete = false
    let delai = 1000
    let minuteur
    let stable

    const ouvrir = () => {
      const protocole = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(`${protocole}://${window.location.host}/ws/`)
      canal.current = ws
      ws.onopen = async () => ws.send(JSON.stringify({ type: 'auth', jeton: await getToken() }))
      ws.onmessage = (e) => {
        const evenement = JSON.parse(e.data)
        if (evenement.type === 'pret') {
          setConnecte(true)
          stable = setTimeout(() => {
            delai = 1000
          }, STABLE)
          return
        }
        abonnes.current.forEach((rappel) => rappel(evenement))
      }
      ws.onclose = () => {
        setConnecte(false)
        clearTimeout(stable)
        if (arrete) return
        minuteur = setTimeout(ouvrir, delai * (0.75 + Math.random() * 0.5))
        delai = Math.min(delai * 2, DELAI_MAX)
      }
    }

    ouvrir()
    return () => {
      arrete = true
      clearTimeout(minuteur)
      clearTimeout(stable)
      canal.current?.close()
    }
  }, [getToken])

  const valeur = useMemo(
    () => ({
      connecte,
      abonner: (rappel) => {
        abonnes.current.add(rappel)
        return () => abonnes.current.delete(rappel)
      },
      envoyer: (contenu) => {
        if (canal.current?.readyState === WebSocket.OPEN) canal.current.send(JSON.stringify(contenu))
      },
    }),
    [connecte],
  )
  return <TempsReelContexte.Provider value={valeur}>{children}</TempsReelContexte.Provider>
}
