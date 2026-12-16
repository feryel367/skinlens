import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router'
import { pourcent } from '../../shared/format'
import { useTheme } from '../../shared/hooks/useTheme'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import { Bouclier, Bulle, Grille, Horloge, Liste, Livre, Logo, Maison, Puce, Sortie, Tache, Utilisateur } from '../../shared/ui/icones'
import { useRessource } from '../auth/useRessource'
import { useEvenements } from '../messagerie/contextes'
import { useSession } from '../auth/useSession'
import CentreNotifications from '../messagerie/CentreNotifications'
import { TempsReelProvider } from '../messagerie/TempsReel'
import { ToastsProvider } from '../messagerie/Toasts'
import { mesuresEnService } from '../tableau/mesures'
import Recherche from './Recherche'

const ROLES = { patient: 'Patient', praticien: 'Praticien', admin: 'Administrateur' }
const EN_DIRECT = 60_000

/** Le menu de chaque rôle, rangé par sections comme un logiciel SaaS. */
const NAVIGATION = {
  patient: [
    {
      section: 'Mon suivi',
      liens: [
        { vers: '/espace', libelle: 'Accueil', Icone: Maison },
        { vers: '/espace/lesions', libelle: 'Mes lésions', Icone: Tache },
        { vers: '/espace/historique', libelle: 'Historique', Icone: Horloge },
        { vers: '/espace/messages', libelle: 'Messages', badge: 'messages', Icone: Bulle },
      ],
    },
    { section: 'Confidentialité', liens: [{ vers: '/espace/mes-donnees', libelle: 'Mes données', Icone: Bouclier }] },
  ],
  praticien: [
    {
      section: 'Revue',
      liens: [
        { vers: '/espace', libelle: 'Accueil', Icone: Maison },
        { vers: '/espace/revue', libelle: 'Analyses', badge: 'file', Icone: Liste },
        { vers: '/espace/messages', libelle: 'Messages', badge: 'messages', Icone: Bulle },
      ],
    },
    { section: 'Intelligence artificielle', liens: [{ vers: '/espace/modeles', libelle: 'Modèles IA', Icone: Puce }] },
  ],
  admin: [
    {
      section: 'Pilotage',
      liens: [
        { vers: '/espace', libelle: 'Tableau de bord', Icone: Grille },
        { vers: '/espace/journal', libelle: "Journal d'audit", Icone: Livre },
      ],
    },
    {
      section: 'Gestion',
      liens: [
        { vers: '/espace/comptes', libelle: 'Comptes', Icone: Utilisateur },
        { vers: '/espace/modeles', libelle: 'Modèles IA', Icone: Puce },
      ],
    },
  ],
}

/** Actions trouvables par la recherche, en plus des pages du menu. */
const ACTIONS = {
  patient: [{ vers: '/espace/lesions/nouvelle', libelle: 'Nouvelle lésion', section: 'Action' }],
  praticien: [],
  admin: [{ vers: '/espace/comptes/nouveau-praticien', libelle: 'Créer un compte praticien', section: 'Action' }],
}

const lien = ({ isActive }) =>
  `flex items-center gap-3 rounded-field px-3 py-2 text-sm transition-colors ${
    isActive ? 'bg-primary text-primary-content font-medium shadow-sm' : 'text-base-content/80 hover:bg-base-200 hover:text-base-content'
  }`

/** Nombre d'analyses en attente, sur le lien « Analyses » du praticien. */
function BadgeFile() {
  const { donnees } = useRessource('/revue/statistiques/', { intervalle: EN_DIRECT })
  if (!donnees?.attente) return null
  return (
    <span className="badge badge-sm ml-auto border-none bg-error text-error-content" aria-label={`${donnees.attente} en attente`}>
      {donnees.attente}
    </span>
  )
}

/** Messages non lus, toutes conversations confondues : se met à jour en direct. */
function BadgeMessages() {
  const { donnees, recharger } = useRessource('/conversations/', { intervalle: EN_DIRECT })
  useEvenements((evenement) => {
    if (['message', 'notification', 'notifications_lues'].includes(evenement.type)) recharger()
  })
  const total = donnees?.reduce((somme, c) => somme + c.non_lus, 0)
  if (!total) return null
  return (
    <span className="badge badge-sm ml-auto border-none bg-error text-error-content" aria-label={`${total} non lu${total > 1 ? 's' : ''}`}>
      {total}
    </span>
  )
}

/** Le modèle en service, rappelé en bas du menu (praticien et administrateur). */
function CarteModele() {
  const { donnees } = useRessource('/modeles/')
  const enService = mesuresEnService(donnees)
  if (!enService) return null
  const auc = enService.mesures?.auc_macro
  return (
    <Link to="/espace/modeles" viewTransition className="block rounded-box border border-base-300 bg-base-100 p-3 hover:border-primary">
      <span className="text-[11px] font-medium uppercase tracking-wide text-base-content/70">Modèle en service</span>
      <span className="mt-0.5 block truncate font-mono text-sm font-semibold">{enService.active.version}</span>
      {auc != null && (
        <span className="mt-2 block">
          <span className="flex justify-between text-xs text-base-content/70">
            AUC <span className="tabular-nums">{pourcent(auc)}</span>
          </span>
          <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-base-300">
            <span className="etire block h-full rounded-full bg-accent" style={{ width: `${auc * 100}%` }} />
          </span>
        </span>
      )}
    </Link>
  )
}

const initiales = (moi) =>
  ((moi.first_name?.[0] ?? '') + (moi.last_name?.[0] ?? '')).toUpperCase() || moi.email[0].toUpperCase()

function BarreLaterale({ moi, nom, sombre, setSombre, quitter, fermerMenu }) {
  return (
    <aside className="barre-laterale flex h-dvh w-64 flex-col border-r border-base-300">
      <Link to="/espace" viewTransition onClick={fermerMenu} className="flex h-16 items-center gap-2 px-5 font-semibold text-primary">
        <Logo className="size-8" />
        <span className="leading-tight">
          SkinLens
          <span className="block text-[11px] font-normal text-base-content/70">Dermatologie assistée</span>
        </span>
      </Link>

      <nav aria-label="Navigation principale" className="flex-1 space-y-5 overflow-y-auto px-3 py-2">
        {NAVIGATION[moi.role].map(({ section, liens }) => (
          <div key={section}>
            <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-base-content/60">{section}</p>
            <ul className="space-y-0.5">
              {liens.map(({ vers, libelle, badge, Icone }) => (
                <li key={vers}>
                  <NavLink to={vers} end={vers === '/espace'} viewTransition onClick={fermerMenu} className={lien}>
                    <Icone className="size-[18px] shrink-0" />
                    {libelle}
                    {badge === 'file' && <BadgeFile />}
                    {badge === 'messages' && <BadgeMessages />}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      <div className="space-y-3 border-t border-base-300 p-3">
        {moi.role !== 'patient' && <CarteModele />}
        <label className="flex cursor-pointer items-center justify-between gap-2 px-1 text-sm">
          Verre sombre
          <input
            type="checkbox"
            role="switch"
            checked={sombre}
            onChange={(e) => setSombre(e.target.checked)}
            className="toggle toggle-sm toggle-primary"
          />
        </label>
        <div className="flex items-center gap-3 rounded-box bg-base-200 p-2">
          <span className="grid size-9 shrink-0 place-items-center rounded-full bg-primary text-sm font-semibold text-primary-content" aria-hidden="true">
            {initiales(moi)}
          </span>
          <span className="min-w-0 flex-1 text-sm leading-tight">
            <span className="block truncate font-medium">{nom}</span>
            <span className="block text-xs text-base-content/70">{ROLES[moi.role]}</span>
          </span>
          <button onClick={quitter} aria-label="Se déconnecter" className="btn btn-ghost btn-sm btn-square">
            <Sortie />
          </button>
        </div>
      </div>
    </aside>
  )
}

export default function EspaceLayout() {
  const { deconnecter } = useSession()
  const naviguer = useNavigate()
  const { donnees: moi, erreur, reessayer } = useRessource('/moi/')
  const [sombre, setSombre] = useTheme()
  const [menu, setMenu] = useState(false)
  const [jour] = useState(() => new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' }))

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!moi) return <Attente />
  const nom = `${moi.first_name} ${moi.last_name}`.trim() || moi.email
  // Session fermée d'abord : la page de connexion renverrait vers l'espace un utilisateur encore connecté.
  const quitter = async () => {
    await deconnecter()
    void naviguer('/connexion', { replace: true })
  }
  const destinations = [
    ...NAVIGATION[moi.role].flatMap(({ section, liens }) => liens.map((l) => ({ ...l, section }))),
    ...ACTIONS[moi.role],
  ]
  const aujourdhui = jour

  return (
    <TempsReelProvider>
      <ToastsProvider>
        <div data-theme={sombre ? 'clinique-sombre' : 'clinique'} className="fond-argent min-h-dvh text-base-content">
          <div className="drawer lg:drawer-open">
            <input
              id="menu-espace"
              type="checkbox"
              className="drawer-toggle"
              checked={menu}
              onChange={(e) => setMenu(e.target.checked)}
              aria-hidden="true"
              tabIndex={-1}
            />
            <div className="drawer-content min-w-0">
              <header className="sticky top-0 z-30 border-b border-base-300 bg-base-100/80 backdrop-blur-md">
                <div className="flex h-16 items-center gap-3 px-4 md:px-6">
                  <button type="button" onClick={() => setMenu(true)} aria-label="Ouvrir le menu" className="btn btn-ghost btn-sm btn-square lg:hidden">
                    <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                      <path d="M4 7h16M4 12h16M4 17h16" />
                    </svg>
                  </button>
                  <p className="hidden shrink-0 text-sm leading-tight md:block">
                    <span className="font-medium">Espace {ROLES[moi.role].toLowerCase()}</span>
                    <span className="block text-xs first-letter:uppercase text-base-content/70">{aujourdhui}</span>
                  </p>
                  <div className="flex min-w-0 flex-1 justify-center">
                    <Recherche destinations={destinations} />
                  </div>
                  <CentreNotifications />
                </div>
              </header>
              <main className="mx-auto max-w-7xl px-4 py-6 md:px-6">
                <Outlet context={moi} />
              </main>
            </div>
            <div className="drawer-side z-40 lg:sticky lg:top-0 lg:h-dvh">
              <button type="button" onClick={() => setMenu(false)} aria-label="Fermer le menu" className="drawer-overlay lg:hidden" />
              <BarreLaterale
                moi={moi}
                nom={nom}
                sombre={sombre}
                setSombre={setSombre}
                quitter={quitter}
                fermerMenu={() => setMenu(false)}
              />
            </div>
          </div>
        </div>
      </ToastsProvider>
    </TempsReelProvider>
  )
}
