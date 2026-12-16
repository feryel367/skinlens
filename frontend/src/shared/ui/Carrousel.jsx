import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { useMouvementReduit } from '../hooks/useMouvement'
import { Chevron, Lecture, Pause } from './icones'

// Teintes claires : lisibles (contraste AA) sur le bandeau sombre.
const TONS = {
  info: 'text-[oklch(86%_0.09_78)]',
  succes: 'text-[oklch(86%_0.1_155)]',
  attention: 'text-[oklch(86%_0.12_80)]',
  danger: 'text-[oklch(80%_0.12_25)]',
}

/** Une annonce : une étiquette, un titre, une phrase, une action, et un visuel à droite. */
export function Annonce({ Icone, etiquette, titre, texte, action, visuel, ton = 'info' }) {
  return (
    <div className="flex min-h-36 items-center gap-6">
      <div className="min-w-0 flex-1">
        <p className={`flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider ${TONS[ton]}`}>
          {Icone && <Icone className="size-3.5" />}
          {etiquette}
        </p>
        <h2 className="mt-1.5 text-xl font-semibold leading-snug text-balance">{titre}</h2>
        {texte && <p className="mt-1.5 max-w-prose text-sm text-neutral-content/80">{texte}</p>}
        {action && (
          <Link
            to={action.vers}
            viewTransition
            className="btn btn-sm mt-4 border-none bg-neutral-content text-neutral hover:bg-neutral-content/90"
          >
            {action.texte}
          </Link>
        )}
      </div>
      {visuel && <div className="hidden shrink-0 sm:block">{visuel}</div>}
    </div>
  )
}

const SEUIL_GLISSEMENT = 50 // px

/** Carrousel (modèle W3C) : défile seul, pause au survol, au focus ou au bouton. */
export default function Carrousel({ libelle, diapositives, duree = 4000 }) {
  const reduit = useMouvementReduit()
  const [rang, setRang] = useState(0)
  const [sens, setSens] = useState('avant')
  const [enPause, setEnPause] = useState(false)
  const [survol, setSurvol] = useState(false)
  const depart = useRef(null)
  const n = diapositives.length
  const courant = n ? rang % n : 0
  const auto = n > 1 && !enPause && !survol
  const attente = reduit ? Math.round(duree * 1.5) : duree

  const aller = (cible, direction) => {
    setSens(direction)
    setRang((cible + n) % n)
  }
  const suivant = () => aller(courant + 1, 'avant')
  const precedent = () => aller(courant - 1, 'arriere')

  useEffect(() => {
    if (!auto) return undefined
    const minuteur = setTimeout(() => {
      setSens('avant')
      setRang((r) => (r + 1) % n)
    }, attente)
    return () => clearTimeout(minuteur)
  }, [auto, courant, attente, n])

  if (!n) return null
  const diapo = diapositives[courant]

  return (
    <section
      aria-roledescription="carrousel"
      aria-label={libelle}
      className="bandeau-argent apparait rounded-box text-neutral-content shadow-lg shadow-neutral/20"
      onMouseEnter={() => setSurvol(true)}
      onMouseLeave={() => setSurvol(false)}
      onFocus={() => setSurvol(true)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setSurvol(false)}
      onKeyDown={(e) => {
        if (n < 2 || e.target.closest('a')) return
        if (e.key === 'ArrowRight') suivant()
        if (e.key === 'ArrowLeft') precedent()
      }}
      onPointerDown={(e) => {
        depart.current = e.clientX
      }}
      onPointerUp={(e) => {
        const dx = e.clientX - (depart.current ?? e.clientX)
        if (Math.abs(dx) > SEUIL_GLISSEMENT) (dx < 0 ? suivant : precedent)()
        depart.current = null
      }}
    >
      {n > 1 && (
        <div className="h-0.5 bg-neutral-content/10" aria-hidden="true">
          <div
            key={`${courant}-${auto}`}
            className={auto ? 'progression h-full bg-accent' : 'h-full w-0'}
            style={{ '--duree': `${attente}ms` }}
          />
        </div>
      )}
      <div className="px-6 pt-5 pb-4" aria-live={auto ? 'off' : 'polite'}>
        <div
          key={diapo.cle}
          role="group"
          aria-roledescription="diapositive"
          aria-label={`${courant + 1} sur ${n}`}
          className="diapositive"
          data-sens={sens}
        >
          {diapo.contenu}
        </div>
      </div>
      {n > 1 && (
        <div className="flex items-center gap-1 px-4 pb-3">
          <button
            type="button"
            onClick={() => setEnPause((p) => !p)}
            aria-label={enPause ? 'Reprendre le défilement' : 'Mettre en pause le défilement'}
            className="btn btn-ghost btn-xs btn-square text-neutral-content/80 hover:bg-neutral-content/10"
          >
            {enPause ? <Lecture className="size-3.5" /> : <Pause className="size-3.5" />}
          </button>
          <button
            type="button"
            onClick={precedent}
            aria-label="Diapositive précédente"
            className="btn btn-ghost btn-xs btn-square text-neutral-content/80 hover:bg-neutral-content/10"
          >
            <Chevron className="size-3.5 rotate-180" />
          </button>
          <div className="flex items-center gap-0.5 px-1">
            {diapositives.map((d, i) => (
              <button
                key={d.cle}
                type="button"
                onClick={() => aller(i, i < courant ? 'arriere' : 'avant')}
                aria-label={`Diapositive ${i + 1} : ${d.titre}`}
                aria-current={i === courant ? 'true' : undefined}
                className="group grid h-6 place-items-center px-0.5"
              >
                <span
                  className={`block h-1.5 rounded-full transition-all duration-300 ${
                    i === courant ? 'w-5 bg-accent' : 'w-1.5 bg-neutral-content/40 group-hover:bg-neutral-content/70'
                  }`}
                />
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={suivant}
            aria-label="Diapositive suivante"
            className="btn btn-ghost btn-xs btn-square text-neutral-content/80 hover:bg-neutral-content/10"
          >
            <Chevron className="size-3.5" />
          </button>
          <span className="ml-auto text-xs tabular-nums text-neutral-content/70">
            {courant + 1} / {n}
          </span>
        </div>
      )}
    </section>
  )
}
