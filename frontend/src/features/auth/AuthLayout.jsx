import { Link, Navigate, Outlet, useMatch } from 'react-router'
import Graduations from '../../shared/ui/Graduations'
import { Logo } from '../../shared/ui/icones'
import { useSession } from './useSession'

export default function AuthLayout() {
  const { connecte } = useSession()
  const inscription = useMatch('/inscription')

  if (connecte) return <Navigate to="/espace" replace />

  return (
    <main className="auth" data-mode={inscription ? 'inscription' : 'connexion'}>
      <div className="auth-lentille" aria-hidden="true">
        <Graduations />
      </div>
      <section className="auth-panneau">
        <Link to="/" viewTransition aria-label="Accueil" className="self-start text-primary">
          <Logo />
        </Link>
        <div className="formulaire my-auto w-full max-w-sm self-center py-8">
          <Outlet />
        </div>
      </section>
    </main>
  )
}
