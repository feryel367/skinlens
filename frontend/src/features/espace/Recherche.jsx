import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router'

const MAX = 6
const sansAccents = (texte) => texte.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/** Recherche « Aller à… » parmi les pages et actions. Ctrl+K pour y aller. */
export default function Recherche({ destinations }) {
  const [texte, setTexte] = useState('')
  const [ouvert, setOuvert] = useState(false)
  const champ = useRef(null)
  const naviguer = useNavigate()

  useEffect(() => {
    const raccourci = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        champ.current?.focus()
      }
    }
    window.addEventListener('keydown', raccourci)
    return () => window.removeEventListener('keydown', raccourci)
  }, [])

  const cherche = sansAccents(texte.trim())
  const resultats = cherche ? destinations.filter((d) => sansAccents(d.libelle).includes(cherche)).slice(0, MAX) : []
  const fermer = () => {
    setTexte('')
    setOuvert(false)
  }

  return (
    <div
      className="relative w-full max-w-sm"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOuvert(false)
      }}
    >
      <form
        role="search"
        onSubmit={(e) => {
          e.preventDefault()
          if (!resultats.length) return
          void naviguer(resultats[0].vers)
          fermer()
          champ.current?.blur()
        }}
      >
        <label className="input input-sm w-full bg-base-100/70">
          <svg viewBox="0 0 24 24" className="size-4 opacity-60" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            ref={champ}
            type="search"
            value={texte}
            onChange={(e) => {
              setTexte(e.target.value)
              setOuvert(true)
            }}
            onFocus={() => setOuvert(true)}
            onKeyDown={(e) => e.key === 'Escape' && fermer()}
            placeholder="Aller à une page…"
            aria-label="Aller à une page"
          />
          <kbd className="kbd kbd-xs hidden sm:inline-flex">Ctrl K</kbd>
        </label>
      </form>
      {ouvert && cherche && (
        <ul className="absolute inset-x-0 top-full z-40 mt-1 overflow-hidden rounded-box border border-base-300 bg-base-100 py-1 shadow-lg">
          {resultats.length === 0 && <li className="px-3 py-2 text-sm text-base-content/70">Aucune page ne correspond.</li>}
          {resultats.map((d) => (
            <li key={d.vers}>
              <Link to={d.vers} viewTransition onClick={fermer} className="flex justify-between gap-3 px-3 py-2 text-sm hover:bg-base-200">
                {d.libelle}
                <span className="text-xs text-base-content/70">{d.section}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
