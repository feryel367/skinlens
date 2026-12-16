import { useSoumission } from '../../shared/hooks/useAction'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { useApi } from '../auth/useApi'

export default function PanneauConsentement({ onDonne }) {
  const appeler = useApi()
  const { erreurs, enCours, soumettre } = useSoumission(async () => {
    await appeler('/consentement/', { methode: 'POST' })
    onDonne()
  })

  return (
    <form onSubmit={soumettre} className="max-w-xl space-y-5">
      <ul className="list-disc space-y-2 pl-5 text-base-content/80">
        <li>Vos images servent uniquement à l'aide au triage de vos lésions.</li>
        <li>Seuls vous et les praticiens de la plateforme peuvent les consulter.</li>
        <li>Le résultat n'est pas un diagnostic et ne remplace pas un médecin.</li>
        <li>Vous pouvez retirer votre consentement à tout moment.</li>
      </ul>
      <label className="flex items-start gap-3">
        <input type="checkbox" required className="checkbox checkbox-primary mt-0.5" />
        <span>J'ai lu ces informations et je consens au traitement de mes images.</span>
      </label>
      <ErreurFormulaire erreurs={erreurs} />
      <button type="submit" disabled={enCours} className="btn btn-primary">
        Donner mon consentement
      </button>
    </form>
  )
}
