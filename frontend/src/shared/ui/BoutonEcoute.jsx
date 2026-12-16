import { useEffect, useState } from 'react'
import { HautParleur, Pause } from './icones'

const voix = typeof window !== 'undefined' ? window.speechSynthesis : undefined

/** Lit un texte à voix haute avec la synthèse vocale du navigateur (gratuite, sans serveur). */
export default function BoutonEcoute({ texte }) {
  const [enLecture, setEnLecture] = useState(false)

  useEffect(() => () => voix?.cancel(), [])

  if (!voix) return null

  const basculer = () => {
    voix.cancel()
    if (enLecture) {
      setEnLecture(false)
      return
    }
    const phrase = new SpeechSynthesisUtterance(texte)
    phrase.lang = 'fr-FR'
    phrase.rate = 0.95
    phrase.onend = phrase.onerror = () => setEnLecture(false)
    setEnLecture(true)
    voix.speak(phrase)
  }

  return (
    <button type="button" onClick={basculer} aria-pressed={enLecture} className="btn btn-ghost btn-xs gap-1">
      {enLecture ? <Pause className="size-3.5" /> : <HautParleur />}
      {enLecture ? 'Arrêter' : 'Écouter'}
    </button>
  )
}
