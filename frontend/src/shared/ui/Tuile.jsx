import { Link } from 'react-router'
import Compteur from './Compteur'
import { Alerte, Chevron, Coche } from './icones'
import Sparkline from './Sparkline'

const STATUTS = {
  ok: { classe: 'text-success', Icone: Coche },
  alerte: { classe: 'text-error', Icone: Alerte },
}

const TONS = { bon: 'text-success', mauvais: 'text-error', neutre: 'text-base-content/70' }

/** Chiffre clé, comparaison et statut (une icône et un mot, jamais la couleur seule). */
export default function Tuile({ libelle, valeur, detail, comparaison, statut, tendance, jauge, lien, rang = 0 }) {
  const etat = statut && STATUTS[statut.niveau]
  const contenu = (
    <>
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-medium uppercase tracking-wide text-base-content/70">{libelle}</p>
        {tendance && <Sparkline valeurs={tendance} className="h-7 w-16 shrink-0" />}
      </div>
      <p className="mt-1 text-3xl font-semibold tracking-tight">
        <Compteur valeur={valeur} />
      </p>
      {jauge != null && (
        <div className="mt-2 h-1.5 rounded-full bg-base-200" role="img" aria-label={`${Math.round(jauge * 100)} %`}>
          <div className="etire h-full rounded-full bg-primary" style={{ width: `${Math.min(jauge, 1) * 100}%` }} />
        </div>
      )}
      <div className="mt-2 space-y-0.5 text-xs">
        {comparaison && <p className={`tabular-nums ${TONS[comparaison.ton]}`}>{comparaison.texte}</p>}
        {etat && (
          <p className={`flex items-center gap-1 font-medium ${etat.classe}`}>
            <etat.Icone />
            {statut.texte}
          </p>
        )}
        {detail && <p className="text-base-content/70">{detail}</p>}
      </div>
      {lien && (
        <p className="mt-auto flex items-center gap-0.5 pt-3 text-xs font-medium text-primary">
          {lien.texte} <Chevron />
        </p>
      )}
    </>
  )

  const classes = 'apparait carte-vivante flex flex-col rounded-box border border-base-300 bg-base-100/90 p-4 backdrop-blur-sm'
  const style = { '--rang': rang }
  if (!lien) return <div className={classes} style={style}>{contenu}</div>
  return (
    <Link
      to={lien.vers}
      viewTransition
      style={style}
      className={`${classes} hover:border-primary/50 focus-visible:outline-2 focus-visible:outline-primary`}
    >
      {contenu}
    </Link>
  )
}
