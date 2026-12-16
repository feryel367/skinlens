import { Link } from 'react-router'
import { Coche } from '../../shared/ui/icones'
import { taches } from './taches'

const MAX = 6
const TONS = {
  danger: 'bg-error/10 text-error',
  attention: 'bg-warning/15 text-warning-content',
  info: 'bg-primary/10 text-primary',
}

export default function AFaire({ analyses, notifications, maintenant }) {
  const liste = taches(analyses, notifications, maintenant)
  if (!liste.length) {
    return (
      <p className="flex items-center gap-2 p-4 text-sm text-base-content/70">
        <Coche className="size-4 text-success" />
        Rien d'urgent : aucune lésion suspecte, aucun retard, aucun message en attente.
      </p>
    )
  }
  return (
    <ul className="divide-y divide-base-200" aria-label={`${liste.length} chose${liste.length > 1 ? 's' : ''} à faire`}>
      {liste.slice(0, MAX).map(({ cle, ton, Icone, titre, detail, action }, rang) => (
        <li key={cle} className="apparait flex items-center gap-3 px-4 py-2.5" style={{ '--rang': rang }}>
          <span className={`grid size-8 shrink-0 place-items-center rounded-full ${TONS[ton]}`}>
            <Icone className="size-4" />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium">{titre}</span>
            <span className="block truncate text-xs text-base-content/70">{detail}</span>
          </span>
          <Link to={action.vers} viewTransition className="btn btn-xs btn-outline btn-primary shrink-0">
            {action.texte}
          </Link>
        </li>
      ))}
      {liste.length > MAX && (
        <li className="px-4 py-2 text-xs text-base-content/70">
          Et {liste.length - MAX} autre{liste.length - MAX > 1 ? 's' : ''} dans la{' '}
          <Link to="/espace/revue" viewTransition className="link">
            file de revue
          </Link>
          .
        </li>
      )}
    </ul>
  )
}
