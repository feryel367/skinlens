import { useNavigate } from 'react-router'
import { useSoumission } from '../../shared/hooks/useAction'
import Champ from '../../shared/ui/Champ'
import EntetePage from '../../shared/ui/EntetePage'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { useApi } from '../auth/useApi'

export default function NouveauPraticienPage() {
  const appeler = useApi()
  const naviguer = useNavigate()
  const { erreurs, enCours, soumettre } = useSoumission(async (corps) => {
    await appeler('/comptes/', { methode: 'POST', corps })
    void naviguer('/espace/comptes', { replace: true })
  })

  return (
    <>
      <EntetePage titre="Nouveau praticien" />
      <form onSubmit={soumettre} className="max-w-lg space-y-5">
        <div className="grid grid-cols-2 gap-4">
          <Champ nom="first_name" libelle="Prénom" maxLength={150} erreurs={erreurs} />
          <Champ nom="last_name" libelle="Nom" maxLength={150} erreurs={erreurs} />
        </div>
        <Champ nom="email" libelle="E-mail" type="email" autoComplete="off" erreurs={erreurs} />
        <Champ nom="specialite" libelle="Spécialité" maxLength={100} erreurs={erreurs} />
        <Champ
          nom="password"
          libelle="Mot de passe temporaire"
          type="password"
          autoComplete="new-password"
          minLength={8}
          erreurs={erreurs}
        />
        <ErreurFormulaire erreurs={erreurs} />
        <button type="submit" disabled={enCours} className="btn btn-primary">
          Créer le compte
        </button>
      </form>
    </>
  )
}
