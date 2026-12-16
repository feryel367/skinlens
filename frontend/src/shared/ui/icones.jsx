const trait = {
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.6,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
}

export function Logo({ className = 'size-9' }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden="true">
      <circle cx="20" cy="20" r="18" fill="none" stroke="currentColor" strokeWidth="1.6" />
      <circle cx="20" cy="20" r="12" fill="none" stroke="currentColor" strokeDasharray="1 3" />
      <path d="M25 13c4 3 4 9 1 13-3 3-9 4-12 1-3-4-1-8 2-11 3-3 6-5 9-3Z" fill="currentColor" />
    </svg>
  )
}

export function Fleche() {
  return (
    <svg viewBox="0 0 24 24" className="size-7" {...trait}>
      <path d="M4 12h16M14 6l6 6-6 6" />
    </svg>
  )
}

export function Personne() {
  return (
    <svg viewBox="0 0 24 24" className="size-6" {...trait}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c1-5 4-7 8-7s7 2 8 7" />
    </svg>
  )
}

export function Sortie() {
  return (
    <svg viewBox="0 0 24 24" className="size-5" {...trait}>
      <path d="M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4M10 8l-4 4 4 4M6 12h10" />
    </svg>
  )
}

export function Google() {
  return (
    <svg viewBox="0 0 24 24" className="size-5" aria-hidden="true">
      <path fill="#4285F4" d="M22.5 12.3c0-.8-.1-1.5-.2-2.3H12v4.3h5.9a5 5 0 0 1-2.2 3.3v2.8h3.5c2.1-1.9 3.3-4.7 3.3-8.1Z" />
      <path fill="#34A853" d="M12 23c3 0 5.5-1 7.2-2.7l-3.5-2.7c-1 .7-2.2 1-3.7 1-2.8 0-5.2-1.9-6.1-4.5H2.3v2.8A11 11 0 0 0 12 23Z" />
      <path fill="#FBBC05" d="M5.9 14.1a6.6 6.6 0 0 1 0-4.2V7.1H2.3a11 11 0 0 0 0 9.8l3.6-2.8Z" />
      <path fill="#EA4335" d="M12 5.4c1.6 0 3 .6 4.1 1.6l3.1-3.1A11 11 0 0 0 2.3 7.1l3.6 2.8C6.8 7.3 9.2 5.4 12 5.4Z" />
    </svg>
  )
}

const petit = { ...trait, strokeWidth: 1.8 }

export function Envoi({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M12 16V4M7 9l5-5 5 5M5 20h14" />
    </svg>
  )
}

export function Oeil({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  )
}

export function Coche({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="m5 12.5 4.5 4.5L19 7.5" />
    </svg>
  )
}

export function Livre({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4H11v16H5.5A1.5 1.5 0 0 1 4 18.5ZM20 5.5A1.5 1.5 0 0 0 18.5 4H13v16h5.5a1.5 1.5 0 0 0 1.5-1.5Z" />
    </svg>
  )
}

export function Document({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z" />
      <path d="M14 3v5h5M9 13h6M9 17h4" />
    </svg>
  )
}

export function Corbeille({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" />
    </svg>
  )
}

export function Alerte({ className = 'size-3.5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M12 3 2 20h20Z" />
      <path d="M12 10v4M12 17h.01" />
    </svg>
  )
}

export function Chevron({ className = 'size-3.5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="m9 6 6 6-6 6" />
    </svg>
  )
}

export function Horloge({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  )
}

export function Puce({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <rect x="6" y="6" width="12" height="12" rx="2" />
      <path d="M10 10h4v4h-4ZM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4" />
    </svg>
  )
}

export function Appareil({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z" />
      <circle cx="12" cy="13" r="3.5" />
    </svg>
  )
}

export function HautParleur({ className = 'size-3.5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 9h4l5-4v14l-5-4H4Z" />
      <path d="M16.5 9a4 4 0 0 1 0 6M19 6.5a7.5 7.5 0 0 1 0 11" />
    </svg>
  )
}

export function Pause({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M9 6v12M15 6v12" />
    </svg>
  )
}

export function Lecture({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M8 5v14l11-7Z" />
    </svg>
  )
}

export function Utilisateur({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0 1 16 0" />
    </svg>
  )
}

export function Cloche({ className = 'size-5' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9Z" />
      <path d="M10 20a2 2 0 0 0 4 0" />
    </svg>
  )
}

export function Bulle({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 5h16v11H9l-5 4Z" />
    </svg>
  )
}

export function Maison({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M4 10.5 12 4l8 6.5V20a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1Z" />
    </svg>
  )
}

export function Grille({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <rect x="4" y="4" width="7" height="9" rx="1.5" />
      <rect x="13" y="4" width="7" height="5" rx="1.5" />
      <rect x="13" y="11" width="7" height="9" rx="1.5" />
      <rect x="4" y="15" width="7" height="5" rx="1.5" />
    </svg>
  )
}

/** Une lésion vue à la loupe : le cercle de la lentille et une tache. */
export function Tache({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <circle cx="12" cy="12" r="9" strokeDasharray="2 2.2" />
      <path d="M9.5 9.2c1.6-1.4 4.6-.9 5.2 1.2.6 2.2-.9 4.6-3.3 4.4-2.3-.2-3.6-3.9-1.9-5.6Z" />
    </svg>
  )
}

export function Liste({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <rect x="5" y="4" width="14" height="17" rx="2" />
      <path d="M9 4.5V3h6v1.5M9 10h6M9 14h6M9 18h3" />
    </svg>
  )
}

export function Bouclier({ className = 'size-4' }) {
  return (
    <svg viewBox="0 0 24 24" className={className} {...petit}>
      <path d="M12 3 5 6v5c0 4.5 3 8.3 7 10 4-1.7 7-5.5 7-10V6Z" />
      <path d="m9 12 2 2 4-4" />
    </svg>
  )
}
