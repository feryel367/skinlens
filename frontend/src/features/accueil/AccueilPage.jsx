import { Link } from 'react-router'
import Graduations from '../../shared/ui/Graduations'
import { Fleche, Logo, Personne } from '../../shared/ui/icones'
import EtatApi from '../sante/EtatApi'
import { useLentille } from './useLentille'

export default function AccueilPage() {
  const { lentille, vue } = useLentille()

  return (
    <main className="min-h-dvh">
      <div className="peau" />

      <div className="accueil-titre">
        <h1 className="font-titre text-6xl font-medium tracking-tight xl:text-8xl">SkinLens</h1>
        <p className="mt-3 max-w-xs text-lg md:text-xl" style={{ '--rang': 2 }}>
          L'aide au triage des lésions cutanées, validée par un praticien.
        </p>
      </div>

      <div ref={lentille} className="lentille" aria-hidden="true">
        <div ref={vue} className="lentille-vue" />
        <Graduations />
      </div>

      <header className="fixed inset-x-0 top-0 flex items-center justify-between p-5 text-base-content md:p-8">
        <Logo className="size-11" />
        <div className="flex items-center gap-3">
          <EtatApi />
          <Link
            to="/connexion"
            viewTransition
            aria-label="Se connecter"
            className="btn btn-circle btn-ghost"
          >
            <Personne />
          </Link>
        </div>
      </header>

      <Link to="/inscription" viewTransition aria-label="Créer un compte" className="ouverture">
        <Fleche />
      </Link>
    </main>
  )
}
