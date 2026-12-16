import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router'
import { formaterDate, formaterDateHeure } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { Alerte, Coche, Document, Oeil } from '../../shared/ui/icones'
import Panneau from '../../shared/ui/Panneau'
import PanneauConsentement from '../analyses/PanneauConsentement'
import { useTelechargement } from '../analyses/useTelechargement'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import { useSession } from '../auth/useSession'
import { LOCALISATIONS } from '../lesions/localisations'

const s = (n) => (n > 1 ? 's' : '')

/** Consentement : état, historique, retrait. */
function MonConsentement({ historique, onChange }) {
  const appeler = useApi()
  const { donnees: etat, recharger } = useRessource('/consentement/')
  const [confirmer, setConfirmer] = useState(false)
  const retrait = useAction(async () => {
    await appeler('/consentement/', { methode: 'DELETE' })
    setConfirmer(false)
    recharger()
    onChange()
  })
  if (!etat) return <p className="text-sm text-base-content/70">Chargement…</p>

  return (
    <div className="space-y-4">
      {etat.actif ? (
        <p className="flex items-center gap-2 text-sm">
          <Coche className="size-4 text-success" />
          Consentement actif depuis le {formaterDate(etat.donne_le)} : vous pouvez envoyer des images.
        </p>
      ) : (
        <>
          <p className="flex items-center gap-2 text-sm">
            <Alerte className="size-4 text-warning" />
            Aucun consentement actif : vous ne pouvez pas envoyer de nouvelle image.
          </p>
          <PanneauConsentement
            onDonne={() => {
              recharger()
              onChange()
            }}
          />
        </>
      )}

      {etat.actif && !confirmer && (
        <button type="button" onClick={() => setConfirmer(true)} className="btn btn-sm btn-outline">
          Retirer mon consentement
        </button>
      )}
      {confirmer && (
        <div role="alertdialog" aria-labelledby="titre-retrait" className="space-y-3 rounded-box border border-warning/60 bg-warning/10 p-4 text-sm">
          <p id="titre-retrait" className="font-semibold">
            Retirer votre consentement ?
          </p>
          <ul className="list-disc space-y-1 pl-5">
            <li>Vous ne pourrez plus envoyer de nouvelle image.</li>
            <li>Les images déjà envoyées restent visibles par le praticien qui les examine, pour terminer leur suivi.</li>
            <li>Pour tout effacer, utilisez « Supprimer mon compte » plus bas.</li>
          </ul>
          <ErreurFormulaire erreurs={retrait.erreurs} />
          <div className="flex gap-2">
            <button type="button" onClick={() => retrait.executer()} disabled={retrait.enCours} className="btn btn-sm btn-warning">
              Confirmer le retrait
            </button>
            <button type="button" onClick={() => setConfirmer(false)} className="btn btn-sm btn-ghost">
              Annuler
            </button>
          </div>
        </div>
      )}

      {historique.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-xs text-base-content/70">Historique de mes consentements ({historique.length})</summary>
          <ul className="mt-2 space-y-1">
            {historique.map((c) => (
              <li key={c.donne_le} className="tabular-nums">
                Version {c.version} : donné le {formaterDateHeure(c.donne_le)}
                {c.retire_le ? `, retiré le ${formaterDateHeure(c.retire_le)}` : ' (en cours)'}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

function Acces({ acces }) {
  if (!acces.length) {
    return <p className="p-4 text-sm text-base-content/70">Personne d'autre que vous n'a encore consulté vos images.</p>
  }
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th>Qui</th>
          <th>Action</th>
          <th>Lésion</th>
          <th>Quand</th>
        </tr>
      </thead>
      <tbody>
        {acces.map((a) => (
          <tr key={`${a.le}-${a.action}`}>
            <td>{a.qui}</td>
            <td>{a.action}</td>
            <td>{LOCALISATIONS[a.localisation] ?? a.localisation}</td>
            <td className="whitespace-nowrap tabular-nums">{formaterDateHeure(a.le)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Droit à l'effacement : on retape son adresse pour confirmer, puis on est déconnecté. */
function Suppression() {
  const moi = useOutletContext()
  const appeler = useApi()
  const { deconnecter } = useSession()
  const naviguer = useNavigate()
  const [email, setEmail] = useState('')
  const suppression = useAction(async () => {
    await appeler('/mes-donnees/suppression/', { methode: 'POST', corps: { email } })
    await deconnecter()
    void naviguer('/connexion', { replace: true })
  })
  const pret = email.trim().toLowerCase() === moi.email.toLowerCase()

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (pret) void suppression.executer()
      }}
      className="space-y-3 text-sm"
    >
      <ul className="list-disc space-y-1 pl-5 text-base-content/80">
        <li>Vos images, lésions, analyses, avis et messages sont supprimés définitivement.</li>
        <li>Votre compte est anonymisé : le journal d'audit garde seulement que des actions ont eu lieu, sans votre nom.</li>
        <li>Pensez à télécharger vos données avant : cette action est irréversible.</li>
      </ul>
      <label className="block">
        <span className="text-base-content/70">
          Pour confirmer, retapez votre adresse e-mail : <strong className="text-base-content">{moi.email}</strong>
        </span>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          autoComplete="off"
          className="input input-sm champ mt-1 w-full max-w-sm"
        />
      </label>
      <ErreurFormulaire erreurs={suppression.erreurs} />
      <button type="submit" disabled={!pret || suppression.enCours} className="btn btn-sm btn-error">
        Supprimer définitivement mon compte
      </button>
    </form>
  )
}

/** Les droits du patient sur ses données : consentement, accès, portabilité, effacement. */
export default function MesDonneesPage() {
  const { donnees: resume, erreur, reessayer, recharger } = useRessource('/mes-donnees/')
  const archive = useTelechargement()
  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!resume) return <Attente />

  return (
    <>
      <EntetePage titre="Mes données" sousTitre="Vos droits sur vos informations de santé (RGPD et loi tunisienne 2004-63)" />
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Panneau titre="Mon consentement" rang={1}>
          <MonConsentement historique={resume.consentements} onChange={recharger} />
        </Panneau>

        <Panneau titre="Télécharger mes données" rang={2}>
          <div className="space-y-3 text-sm">
            <p className="text-base-content/80">
              Une archive ZIP avec un fichier lisible (vos lésions, analyses, avis, messages et consentements) et vos images
              originales.
            </p>
            <p className="tabular-nums text-base-content/70">
              {resume.lesions} lésion{s(resume.lesions)} · {resume.analyses} analyse{s(resume.analyses)} · {resume.messages}{' '}
              message{s(resume.messages)}
            </p>
            <ErreurFormulaire erreurs={archive.erreurs} />
            <button
              type="button"
              onClick={() => archive.executer('/mes-donnees/export/', `skinlens-mes-donnees-${new Date().toLocaleDateString('en-CA')}.zip`)}
              disabled={archive.enCours}
              className="btn btn-sm btn-primary"
            >
              <Document />
              {archive.enCours ? 'Préparation…' : 'Télécharger mes données'}
            </button>
          </div>
        </Panneau>

        <Panneau
          titre="Qui a consulté mes images"
          plein
          className="lg:col-span-2"
          rang={3}
          action={
            <span className="flex items-center gap-1 text-xs text-base-content/70">
              <Oeil className="size-3.5" />
              Tiré du journal d'audit
            </span>
          }
        >
          <Acces acces={resume.acces} />
        </Panneau>

        <Panneau titre="Supprimer mon compte" className="border-error/40 lg:col-span-2" rang={4}>
          <Suppression />
        </Panneau>
      </div>
    </>
  )
}
