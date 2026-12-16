import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { ilYaTemps } from '../../shared/format'
import { Bulle, Cloche } from '../../shared/ui/icones'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import { useEvenements, useToast } from './contextes'

/** La cloche : nombre de non lues, liste des dernières, et une annonce à chaque nouveauté. */
export default function CentreNotifications() {
  const appeler = useApi()
  const naviguer = useNavigate()
  const { pathname, search } = useLocation()
  const montrer = useToast()
  const { donnees, recharger } = useRessource('/notifications/')
  const [ouvert, setOuvert] = useState(false)
  const [maintenant, setMaintenant] = useState(Date.now)
  const zone = useRef(null)

  useEvenements((evenement) => {
    if (evenement.type === 'notifications_lues') recharger()
    if (evenement.type !== 'notification') return
    recharger()
    const { notification } = evenement
    // Déjà sur la page concernée, ou dans la boîte de réception qui se met à jour seule : pas d'annonce.
    const dansMessages = notification.sujet === 'message' && pathname === '/espace/messages'
    if (notification.lien !== pathname + search && !dansMessages) montrer(notification)
  })

  useEffect(() => {
    if (!ouvert) return undefined
    const fermer = (e) => !zone.current?.contains(e.target) && setOuvert(false)
    const echap = (e) => e.key === 'Escape' && setOuvert(false)
    document.addEventListener('pointerdown', fermer)
    document.addEventListener('keydown', echap)
    return () => {
      document.removeEventListener('pointerdown', fermer)
      document.removeEventListener('keydown', echap)
    }
  }, [ouvert])

  const nonLues = donnees?.non_lues ?? 0
  const ouvrir = async (notification) => {
    setOuvert(false)
    if (!notification.lue) {
      await appeler('/notifications/lues/', { methode: 'POST', corps: { ids: [notification.id] } })
      recharger()
    }
    void naviguer(notification.lien)
  }
  const toutLire = async () => {
    await appeler('/notifications/lues/', { methode: 'POST' })
    recharger()
  }

  return (
    <div className="relative" ref={zone}>
      <button
        type="button"
        onClick={() => {
          setMaintenant(Date.now())
          setOuvert((o) => !o)
        }}
        aria-expanded={ouvert}
        aria-label={nonLues ? `Notifications : ${nonLues} non lue${nonLues > 1 ? 's' : ''}` : 'Notifications'}
        className="btn btn-ghost btn-sm btn-square relative"
      >
        <Cloche />
        {nonLues > 0 && (
          <span className="absolute -top-0.5 -right-0.5 grid min-w-4 place-items-center rounded-full bg-error px-1 text-[10px] font-semibold text-error-content">
            {nonLues > 9 ? '9+' : nonLues}
          </span>
        )}
      </button>
      {ouvert && (
        <div className="absolute right-0 z-40 mt-2 w-80 max-w-[calc(100vw-2rem)] overflow-hidden rounded-box border border-base-300 bg-base-100 shadow-xl">
          <div className="flex items-center justify-between border-b border-base-300 px-4 py-2">
            <p className="text-sm font-semibold">Notifications</p>
            {nonLues > 0 && (
              <button type="button" onClick={toutLire} className="link text-xs">
                Tout marquer comme lu
              </button>
            )}
          </div>
          {donnees?.results.length ? (
            <ul className="max-h-96 divide-y divide-base-200 overflow-y-auto">
              {donnees.results.map((n) => (
                <li key={n.id}>
                  <button
                    type="button"
                    onClick={() => ouvrir(n)}
                    className={`flex w-full gap-3 px-4 py-3 text-left hover:bg-base-200 ${n.lue ? '' : 'bg-primary/5'}`}
                  >
                    <span className="mt-0.5 text-primary">{n.sujet === 'message' ? <Bulle /> : <Cloche className="size-4" />}</span>
                    <span className="min-w-0 flex-1">
                      <span className={`block text-sm ${n.lue ? '' : 'font-semibold'}`}>{n.titre}</span>
                      {n.texte && <span className="line-clamp-2 block text-xs text-base-content/70">{n.texte}</span>}
                      <span className="block text-xs text-base-content/70">{ilYaTemps(n.cree_le, maintenant)}</span>
                    </span>
                    {!n.lue && <span className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" aria-label="non lue" />}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="px-4 py-6 text-center text-sm text-base-content/70">Aucune notification.</p>
          )}
        </div>
      )}
    </div>
  )
}
