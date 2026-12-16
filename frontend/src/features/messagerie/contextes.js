import { createContext, useContext, useEffect, useRef } from 'react'

export const TempsReelContexte = createContext({ connecte: false, abonner: () => () => {}, envoyer: () => {} })
export const ToastsContexte = createContext(() => {})

export const useTempsReel = () => useContext(TempsReelContexte)
export const useToast = () => useContext(ToastsContexte)

/** Appelle `rappel` à chaque événement reçu ; le dernier rappel est toujours celui utilisé. */
export function useEvenements(rappel) {
  const { abonner } = useTempsReel()
  const dernier = useRef(rappel)
  useEffect(() => {
    dernier.current = rappel
  })
  useEffect(() => abonner((evenement) => dernier.current(evenement)), [abonner])
}
