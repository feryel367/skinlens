import { api } from '../../shared/api/client'
import Champ from '../../shared/ui/Champ'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import BoutonGoogle from './BoutonGoogle'
import EnteteAuth from './EnteteAuth'
import { useSession } from './useSession'
import { useSoumission } from '../../shared/hooks/useAction'

export default function ConnexionPage() {
  const { connecter } = useSession()
  const { erreurs, enCours, soumettre } = useSoumission(async (corps) => {
    connecter(await api('/auth/connexion/', { methode: 'POST', corps }))
  })

  return (
    <>
      <EnteteAuth
        titre="Connexion"
        question="Pas encore de compte ?"
        lien="Créer un compte"
        vers="/inscription"
      />
      <form onSubmit={soumettre} className="space-y-5">
        <BoutonGoogle rang={2} />
        <div className="divider text-sm text-base-content/70" style={{ '--rang': 3 }}>
          ou
        </div>
        <Champ nom="email" libelle="E-mail" type="email" autoComplete="email" erreurs={erreurs} rang={4} />
        <Champ
          nom="password"
          libelle="Mot de passe"
          type="password"
          autoComplete="current-password"
          erreurs={erreurs}
          rang={5}
        />
        <ErreurFormulaire erreurs={erreurs} />
        <button type="submit" disabled={enCours} className="btn btn-primary w-full" style={{ '--rang': 6 }}>
          {enCours ? <span aria-label="Envoi en cours" className="loading loading-spinner loading-sm" /> : 'Se connecter'}
        </button>
      </form>
    </>
  )
}
