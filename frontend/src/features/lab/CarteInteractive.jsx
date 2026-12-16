import { useState } from 'react'
import { pourcent } from '../../shared/format'
import { useFichier } from '../auth/useFichier'

/** Carte d'attention par classe, superposée à l'image, opacité réglable. */
export default function CarteInteractive({ id, classes, scores }) {
  const [classe, setClasse] = useState(classes[0])
  const [opacite, setOpacite] = useState(70)
  const fond = useFichier(`/revue/analyses/${id}/vue-modele/`)
  const carte = useFichier(`/revue/analyses/${id}/carte/?classe=${classe}`)
  const score = Object.fromEntries(scores.map((s) => [s.code, s]))

  return (
    <div className="space-y-3">
      <div role="radiogroup" aria-label="Classe expliquée" className="join flex flex-wrap">
        {classes.map((code) => (
          <button
            key={code}
            type="button"
            role="radio"
            aria-checked={classe === code}
            onClick={() => setClasse(code)}
            className={`btn btn-sm join-item ${classe === code ? 'btn-primary' : ''}`}
          >
            {score[code]?.libelle ?? code} · {pourcent(score[code]?.valeur ?? 0)}
          </button>
        ))}
      </div>
      <figure>
        <div className="relative aspect-square overflow-hidden rounded-box bg-base-200">
          {fond.source && (
            <img src={fond.source} alt="Image vue par le modèle" className="absolute inset-0 size-full [image-rendering:pixelated]" />
          )}
          {carte.source && (
            <img
              src={carte.source}
              alt={`Zones qui font pencher vers « ${score[classe]?.libelle ?? classe} »`}
              style={{ opacity: opacite / 100 }}
              className="absolute inset-0 size-full"
            />
          )}
          {(fond.echec || carte.echec) && (
            <p className="absolute inset-0 grid place-items-center text-sm text-base-content/70">Carte indisponible</p>
          )}
        </div>
        <figcaption className="mt-1.5 text-xs text-base-content/70">
          En rouge : les zones qui font pencher vers « {score[classe]?.libelle ?? classe} ».
        </figcaption>
      </figure>
      <label className="flex items-center gap-3 text-xs text-base-content/70">
        Opacité de la carte
        <input
          type="range"
          min="0"
          max="100"
          step="10"
          value={opacite}
          onChange={(evenement) => setOpacite(Number(evenement.target.value))}
          className="range range-xs range-primary flex-1"
        />
        <span className="w-9 text-right tabular-nums">{opacite} %</span>
      </label>
    </div>
  )
}
