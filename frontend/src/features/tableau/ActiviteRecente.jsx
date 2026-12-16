import { useState } from 'react'
import { ilYaTemps } from '../../shared/format'
import { Coche, Corbeille, Document, Envoi, Livre, Oeil } from '../../shared/ui/icones'
import { useRessource } from '../auth/useRessource'

const ICONES = {
  Soumission: Envoi,
  "Consultation de l'image": Oeil,
  Validation: Coche,
  'Lecture du résultat': Livre,
  'Export PDF': Document,
  Suppression: Corbeille,
}

export default function ActiviteRecente() {
  const [maintenant] = useState(Date.now)
  const { donnees } = useRessource('/journal/')
  if (!donnees) return <p className="p-4 text-sm text-base-content/70">Chargement…</p>

  return (
    <ol className="relative px-4 py-3">
      <span className="absolute top-5 bottom-5 left-[1.95rem] w-px bg-base-300" aria-hidden="true" />
      {donnees.results.slice(0, 7).map((trace) => {
        const Icone = ICONES[trace.action] ?? Oeil
        return (
          <li key={trace.id} className="relative flex gap-3 py-2">
            <span className="z-10 grid size-7 shrink-0 place-items-center rounded-full border border-base-300 bg-base-100 text-primary">
              <Icone className="size-3.5" />
            </span>
            <div className="min-w-0 text-sm">
              <p className="truncate">
                <span className="font-medium">{trace.action}</span>
                <span className="text-base-content/70"> · {trace.utilisateur}</span>
              </p>
              <p className="text-xs text-base-content/70">{ilYaTemps(trace.le, maintenant)}</p>
            </div>
          </li>
        )
      })}
    </ol>
  )
}
