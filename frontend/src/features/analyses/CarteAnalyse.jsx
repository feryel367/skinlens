import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { formaterDate, STATUTS, TYPES_IMAGE } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import BoutonConfirmation from '../../shared/ui/BoutonConfirmation'
import BoutonEcoute from '../../shared/ui/BoutonEcoute'
import { Bulle } from '../../shared/ui/icones'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { useApi } from '../auth/useApi'
import { useFichier } from '../auth/useFichier'
import Conversation from '../messagerie/Conversation'
import { texteAEcouter } from './aVoixHaute'
import ResultatAnalyse from './ResultatAnalyse'
import { useTelechargement } from './useTelechargement'

const SUPPRIMABLES = ['soumise', 'analysee']
const AVEC_AVIS = ['validee', 'cloturee']

export default function CarteAnalyse({ analyse, onChange, avecLienLesion = false }) {
  const appeler = useApi()
  // Arrivée depuis une notification (?analyse=…) : la conversation s'ouvre d'elle-même.
  const [parametres] = useSearchParams()
  const [discussion, setDiscussion] = useState(parametres.get('analyse') === analyse.id)
  const { source, echec } = useFichier(`/analyses/${analyse.id}/image/`)
  const suppression = useAction(async () => {
    await appeler(`/analyses/${analyse.id}/`, { methode: 'DELETE' })
    onChange()
  })
  const lecture = useAction(async () => {
    await appeler(`/analyses/${analyse.id}/lecture/`, { methode: 'POST' })
    onChange()
  })
  const pdf = useTelechargement()
  const telecharger = () =>
    pdf.executer(`/analyses/${analyse.id}/pdf/`, `skinlens-${analyse.cree_le.slice(0, 10)}.pdf`)

  return (
    <li className="flex items-start gap-4 py-4">
      {source ? (
        <img src={source} alt="Lésion photographiée" className="vignette" />
      ) : (
        <span className="vignette grid place-items-center bg-base-200 text-xs text-base-content/70">
          {echec ? 'Indisponible' : ''}
        </span>
      )}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="badge badge-outline badge-primary">{STATUTS[analyse.statut]}</span>
          <BoutonEcoute texte={texteAEcouter(analyse)} />
        </div>
        <p className="mt-1 text-sm text-base-content/70">
          {TYPES_IMAGE[analyse.type_image]} · {formaterDate(analyse.cree_le)}
          {avecLienLesion && (
            <>
              {' · '}
              <Link to={`/espace/lesions/${analyse.lesion}`} viewTransition className="link">
                Voir la lésion
              </Link>
            </>
          )}
        </p>
        <ResultatAnalyse analyse={analyse} onChange={onChange} />
        {analyse.statut !== 'soumise' && (
          <button
            type="button"
            onClick={() => setDiscussion((d) => !d)}
            aria-expanded={discussion}
            className="btn btn-outline btn-sm mt-3 gap-1.5"
          >
            <Bulle /> {discussion ? 'Fermer la discussion' : 'Contacter le praticien'}
          </button>
        )}
        {discussion && (
          <div className="mt-3">
            <Conversation analyseId={analyse.id} />
          </div>
        )}
        {AVEC_AVIS.includes(analyse.statut) && (
          <div className="mt-3 flex flex-wrap gap-2">
            {analyse.statut === 'validee' && (
              <button onClick={lecture.executer} disabled={lecture.enCours} className="btn btn-primary btn-sm">
                J'ai pris connaissance
              </button>
            )}
            <button onClick={telecharger} disabled={pdf.enCours} className="btn btn-ghost btn-sm">
              Télécharger le PDF
            </button>
          </div>
        )}
        <ErreurFormulaire erreurs={{ ...suppression.erreurs, ...lecture.erreurs, ...pdf.erreurs }} />
      </div>
      {SUPPRIMABLES.includes(analyse.statut) && (
        <BoutonConfirmation
          libelle="Supprimer"
          question="Supprimer définitivement cette image et son résultat ?"
          onConfirmer={suppression.executer}
          disabled={suppression.enCours}
          className="btn btn-ghost btn-sm text-error"
        />
      )}
    </li>
  )
}
