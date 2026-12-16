import { api } from '../../shared/api/client'
import Champ from '../../shared/ui/Champ'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import BoutonGoogle from './BoutonGoogle'
import EnteteAuth from './EnteteAuth'
import { useSession } from './useSession'
import { useSoumission } from '../../shared/hooks/useAction'

export default function InscriptionPage() {
  const { connecter } = useSession()
  const { erreurs, enCours, soumettre } = useSoumission(async (corps) => {
    connecter(await api('/auth/inscription/', { methode: 'POST', corps }))
  })

  return (
    <>
      <EnteteAuth
        titre="Créer un compte"
        question="Déjà inscrit·e ?"
        lien="Se connecter"
        vers="/connexion"
      />
      <form onSubmit={soumettre} className="space-y-5">
        <BoutonGoogle rang={2} />
        <div className="divider text-sm text-base-content/70" style={{ '--rang': 3 }}>
          ou
        </div>
        <div className="grid grid-cols-2 gap-4" style={{ '--rang': 4 }}>
          <Champ nom="first_name" libelle="Prénom" autoComplete="given-name" maxLength={150} erreurs={erreurs} />
          <Champ nom="last_name" libelle="Nom" autoComplete="family-name" maxLength={150} erreurs={erreurs} />
        </div>
        <Champ nom="email" libelle="E-mail" type="email" autoComplete="email" erreurs={erreurs} rang={5} />
        <Champ
          nom="password"
          libelle="Mot de passe"
          type="password"
          autoComplete="new-password"
          minLength={8}
          erreurs={erreurs}
          rang={6}
        />
        <ErreurFormulaire erreurs={erreurs} />
        <button type="submit" disabled={enCours} className="btn btn-primary w-full" style={{ '--rang': 7 }}>
          {enCours ? <span aria-label="Envoi en cours" className="loading loading-spinner loading-sm" /> : 'Créer mon compte'}
        </button>
      </form>
    </>
  )
}
