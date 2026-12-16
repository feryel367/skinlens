import { useEffect, useState } from 'react'
import { useMouvementReduit } from '../hooks/useMouvement'

/** Anneau gradué rempli selon `ratio` ; `objectif` place un repère. */
export default function JaugeLentille({ ratio, objectif, libelle, children, className = 'size-44' }) {
  const rayon = 40
  const circonference = 2 * Math.PI * rayon
  const plein = ratio == null ? 0 : Math.min(Math.max(ratio, 0), 1)
  // L'arc part de zéro et se remplit à l'affichage.
  const reduit = useMouvementReduit()
  const [pret, setPret] = useState(false)
  useEffect(() => {
    const image = requestAnimationFrame(() => setPret(true))
    return () => cancelAnimationFrame(image)
  }, [])
  const affiche = reduit || pret ? plein : 0
  const angleObjectif = objectif * 360 - 90

  return (
    <div className={`relative shrink-0 ${className}`} role="img" aria-label={libelle}>
      <svg viewBox="0 0 100 100" className="size-full -rotate-90" aria-hidden="true">
        <circle cx="50" cy="50" r="48.5" fill="none" stroke="currentColor" strokeOpacity="0.3" strokeWidth="0.4" />
        <circle
          cx="50"
          cy="50"
          r="46"
          fill="none"
          stroke="currentColor"
          strokeOpacity="0.45"
          strokeWidth="2.2"
          strokeDasharray="0.35 2.06"
        />
        <circle cx="50" cy="50" r="46" fill="none" stroke="currentColor" strokeWidth="3.6" strokeDasharray="0.5 14" />
        <circle cx="50" cy="50" r={rayon} fill="none" stroke="currentColor" strokeOpacity="0.15" strokeWidth="5" />
        <circle
          cx="50"
          cy="50"
          r={rayon}
          fill="none"
          stroke="var(--jauge, currentColor)"
          strokeWidth="5"
          strokeLinecap="round"
          strokeDasharray={`${affiche * circonference} ${circonference}`}
          className="transition-[stroke-dasharray] duration-1000 ease-out"
        />
      </svg>
      {objectif != null && (
        <span
          className="absolute top-1/2 left-1/2 h-[2px] w-1/2 origin-left"
          style={{ rotate: `${angleObjectif}deg` }}
          aria-hidden="true"
        >
          <span className="absolute top-0 left-[80%] h-[2px] w-[16%] -translate-x-1/2 rounded bg-current" />
        </span>
      )}
      <div className="absolute inset-0 grid place-content-center text-center">{children}</div>
    </div>
  )
}
