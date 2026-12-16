import { useState } from 'react'
import { Link, useOutletContext, useSearchParams } from 'react-router'
import { ilYaTemps } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import { Bulle } from '../../shared/ui/icones'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'
import { LOCALISATIONS } from '../lesions/localisations'
import { useEvenements } from './contextes'
import Conversation from './Conversation'

const RECHARGER = new Set(['message', 'notification', 'notifications_lues'])

function Vide({ patient }) {
  return (
    <div className="flex flex-col items-center gap-3 p-8 text-center text-sm text-base-content/70">
      <span className="grid size-12 place-items-center rounded-full bg-primary/10 text-primary">
        <Bulle className="size-6" />
      </span>
      {patient ? (
        <>
          <p>Aucun échange pour le moment. Pour poser une question, ouvrez une analyse et choisissez « Contacter le praticien ».</p>
          <Link to="/espace/lesions" viewTransition className="btn btn-sm btn-primary">
            Mes lésions
          </Link>
        </>
      ) : (
        <p>Aucun message de patient pour le moment.</p>
      )}
    </div>
  )
}

/** La boîte de réception : les échanges à gauche, la discussion choisie à droite, en direct. */
export default function MessagesPage() {
  const moi = useOutletContext()
  const patient = moi.role === 'patient'
  const [parametres, setParametres] = useSearchParams()
  const { donnees: boite, erreur, reessayer, recharger } = useRessource('/conversations/')
  const [ouvertes, setOuvertes] = useState(() => new Set())
  const [maintenant] = useState(Date.now)
  useEvenements((evenement) => RECHARGER.has(evenement.type) && recharger())

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!boite) return <Attente />

  const choisie = boite.find((c) => c.analyse === parametres.get('analyse')) ?? boite[0]
  const ouvrir = (analyse) => {
    setOuvertes((avant) => new Set(avant).add(analyse))
    setParametres({ analyse }, { replace: true })
  }
  const nonLus = (c) => (ouvertes.has(c.analyse) || c === choisie ? 0 : c.non_lus)

  return (
    <>
      <EntetePage
        titre="Messages"
        sousTitre={patient ? 'Vos échanges avec les praticiens, analyse par analyse' : 'Les questions de vos patients'}
      />
      {boite.length === 0 ? (
        <Panneau titre="Boîte de réception">
          <Vide patient={patient} />
        </Panneau>
      ) : (
        <div className="grid items-start gap-4 lg:grid-cols-[22rem_1fr]">
          <Panneau titre={`Conversations · ${boite.length}`} plein>
            <ul className="divide-y divide-base-200">
              {boite.map((c) => {
                const n = nonLus(c)
                return (
                  <li key={c.analyse}>
                    <button
                      type="button"
                      onClick={() => ouvrir(c.analyse)}
                      aria-current={c === choisie ? 'true' : undefined}
                      className={`flex w-full gap-3 px-4 py-3 text-left transition-colors ${
                        c === choisie ? 'bg-primary/10' : 'hover:bg-base-200'
                      }`}
                    >
                      <span className="grid size-9 shrink-0 place-items-center rounded-full bg-primary text-xs font-semibold text-primary-content" aria-hidden="true">
                        {c.interlocuteur.replace('Dr ', '').split(' ').map((m) => m[0]).join('').slice(0, 2).toUpperCase()}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-baseline justify-between gap-2">
                          <span className={`truncate text-sm ${n ? 'font-semibold' : 'font-medium'}`}>{c.interlocuteur}</span>
                          <span className="shrink-0 text-xs tabular-nums text-base-content/70">{ilYaTemps(c.dernier.le, maintenant)}</span>
                        </span>
                        <span className="block text-xs text-base-content/70">Lésion : {LOCALISATIONS[c.localisation] ?? c.localisation}</span>
                        <span className="mt-0.5 flex items-center gap-2">
                          <span className={`min-w-0 flex-1 truncate text-sm ${n ? 'text-base-content' : 'text-base-content/70'}`}>
                            {c.dernier.de_moi && 'Vous : '}
                            {c.dernier.texte}
                          </span>
                          {n > 0 && (
                            <span className="badge badge-sm border-none bg-error text-error-content">
                              {n}
                              <span className="sr-only"> non lu{n > 1 ? 's' : ''}</span>
                            </span>
                          )}
                        </span>
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </Panneau>
          <Panneau
            titre={`Lésion : ${LOCALISATIONS[choisie.localisation] ?? choisie.localisation}`}
            action={
              <Link to={choisie.lien} viewTransition className="link text-sm">
                Voir l'analyse
              </Link>
            }
          >
            <Conversation key={choisie.analyse} analyseId={choisie.analyse} />
          </Panneau>
        </div>
      )}
    </>
  )
}
