import { delai } from './delai'

/** Compte à rebours en anneau ; le texte à côté dit la même chose sans la couleur. */
export default function AnneauDelai({ creeLe, maintenant }) {
  const { ratio, couleur, texte } = delai(creeLe, maintenant)
  const c = 2 * Math.PI * 9
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs tabular-nums">
      <svg viewBox="0 0 24 24" className={`size-5 -rotate-90 ${couleur}`} aria-hidden="true">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeOpacity="0.2" strokeWidth="3" />
        <circle
          cx="12"
          cy="12"
          r="9"
          fill="none"
          stroke="currentColor"
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray={`${ratio * c} ${c}`}
          className="transition-[stroke-dasharray] duration-700"
        />
      </svg>
      <span className={ratio >= 1 ? 'font-medium text-error' : 'text-base-content/70'}>{texte}</span>
    </span>
  )
}
