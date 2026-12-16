import { useState } from 'react'
import { formaterDate, STATUTS } from '../../shared/format'
import Panneau from '../../shared/ui/Panneau'
import { useFichier } from '../auth/useFichier'
import { useRessource } from '../auth/useRessource'

/** Ce que le patient a le droit de lire pour une photo : l'avis du praticien d'abord. */
function constat(analyse) {
  if (analyse.validation) return analyse.validation.classe.libelle
  if (analyse.resultat) return analyse.resultat.classe.libelle
  return STATUTS[analyse.statut]
}

function Photo({ analyse, className = '', style }) {
  const { source } = useFichier(`/analyses/${analyse.id}/image/`)
  if (!source) return <div className={`size-full bg-base-200 ${className}`} style={style} />
  return (
    <img
      src={source}
      alt={`Photo du ${formaterDate(analyse.cree_le)}`}
      className={`size-full object-cover ${className}`}
      style={style}
    />
  )
}

/** Surveiller l'évolution (le « E » de la règle ABCDE) : deux photos de la même lésion, côte à côte. */
export default function EvolutionLesion({ lesionId }) {
  const { donnees } = useRessource(`/lesions/${lesionId}/analyses/`)
  const photos = [...(donnees?.results ?? [])].reverse() // de la plus ancienne à la plus récente
  const [choix, setChoix] = useState({ avant: 0, apres: null })
  const [position, setPosition] = useState(50)

  if (photos.length < 2) return null
  const avant = photos[choix.avant]
  const indexApres = choix.apres ?? photos.length - 1
  const apres = photos[indexApres]

  return (
    <Panneau titre="Évolution de la lésion" className="mt-4">
      <ol className="mb-4 flex flex-wrap gap-2" aria-label="Photos de la plus ancienne à la plus récente">
        {photos.map((analyse, rang) => {
          const role = rang === choix.avant ? 'Avant' : rang === indexApres ? 'Après' : null
          return (
            <li key={analyse.id}>
              <button
                type="button"
                onClick={() => setChoix(rang < indexApres ? { ...choix, avant: rang } : { ...choix, apres: rang })}
                aria-pressed={Boolean(role)}
                className={`rounded-box border px-3 py-1.5 text-left text-xs ${role ? 'border-primary bg-primary/5' : 'border-base-300'}`}
              >
                <span className="block font-medium">
                  {formaterDate(analyse.cree_le)}
                  {role && <span className="ml-1.5 text-primary">{role}</span>}
                </span>
                <span className="text-base-content/70">{constat(analyse)}</span>
              </button>
            </li>
          )
        })}
      </ol>
      <div className="relative mx-auto aspect-square max-w-md overflow-hidden rounded-box">
        <Photo analyse={apres} />
        <Photo
          analyse={avant}
          className="absolute inset-0"
          style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
        />
        <span aria-hidden="true" className="absolute inset-y-0 w-0.5 bg-base-100" style={{ left: `${position}%` }} />
        <span className="badge badge-sm absolute left-2 top-2">Avant · {formaterDate(avant.cree_le)}</span>
        <span className="badge badge-sm absolute right-2 top-2">Après · {formaterDate(apres.cree_le)}</span>
      </div>
      <label className="mx-auto mt-3 block max-w-md text-xs text-base-content/70">
        Glissez pour comparer avant et après
        <input
          type="range"
          min="0"
          max="100"
          value={position}
          onChange={(e) => setPosition(Number(e.target.value))}
          className="range range-primary range-xs mt-1"
        />
      </label>
      <p className="mt-3 text-xs text-base-content/70">
        Une lésion qui change de taille, de forme ou de couleur doit être montrée à un médecin.
      </p>
    </Panneau>
  )
}
