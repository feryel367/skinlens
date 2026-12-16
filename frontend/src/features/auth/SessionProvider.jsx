import { useAuth, useClerk } from '@clerk/react'
import { useCallback, useMemo, useState } from 'react'
import { api } from '../../shared/api/client'
import { fermerSession, jetonNatif, ouvrirSession, sessionProbable } from './session'
import { SessionContext } from './useSession'

/** Une seule interface pour le reste de l'application, que le compte soit natif ou Google. */
export default function SessionProvider({ children }) {
  const { isLoaded, isSignedIn, getToken: jetonClerk, signOut } = useAuth()
  const { status } = useClerk()
  const [natif, setNatif] = useState(sessionProbable)

  const connecter = useCallback(({ access }) => {
    ouvrirSession(access)
    setNatif(true)
  }, [])

  const deconnecter = useCallback(async () => {
    if (!sessionProbable()) {
      await signOut({ redirectUrl: '/connexion' })
      return
    }
    // Seul le serveur peut effacer un cookie HttpOnly.
    await api('/auth/deconnexion/', { methode: 'POST' }).catch(() => {})
    fermerSession()
    setNatif(false)
  }, [signOut])

  const getToken = useCallback(
    () => (sessionProbable() ? jetonNatif() : jetonClerk()),
    [jetonClerk],
  )

  const valeur = useMemo(
    () => ({
      // Si Clerk est injoignable, la connexion native doit rester possible.
      pret: natif || isLoaded || status === 'error',
      connecte: natif || Boolean(isSignedIn),
      connecter,
      deconnecter,
      getToken,
    }),
    [natif, isLoaded, status, isSignedIn, connecter, deconnecter, getToken],
  )

  return <SessionContext value={valeur}>{children}</SessionContext>
}
