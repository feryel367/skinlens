import { useState } from 'react'
import { useIntervalle } from '../hooks/useMouvement'

function depuis(secondes) {
  if (secondes < 5) return "à l'instant"
  if (secondes < 60) return `il y a ${secondes} s`
  return `il y a ${Math.round(secondes / 60)} min`
}

/** Indique que les chiffres se mettent à jour seuls, et quand ils l'ont été pour la dernière fois. */
export default function EnDirect({ le }) {
  const [maintenant, setMaintenant] = useState(Date.now)
  useIntervalle(() => setMaintenant(Date.now()), 5000)
  const secondes = le ? Math.max(0, Math.round((maintenant - le) / 1000)) : null
  return (
    <p className="flex items-center gap-2 text-xs text-base-content/70">
      <span className="pulsation size-2 rounded-full bg-success text-success" aria-hidden="true" />
      En direct{secondes != null && ` · mis à jour ${depuis(secondes)}`}
    </p>
  )
}
