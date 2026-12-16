import { useAuth, useSignIn } from '@clerk/react'
import { Google } from '../../shared/ui/icones'

export default function BoutonGoogle({ rang }) {
  const { isLoaded } = useAuth()
  const { signIn } = useSignIn()

  const continuer = () =>
    signIn.sso({
      strategy: 'oauth_google',
      redirectCallbackUrl: '/sso-callback',
      redirectUrl: '/espace',
    })

  return (
    <button
      type="button"
      onClick={continuer}
      disabled={!isLoaded}
      className="btn btn-outline w-full border-base-300 font-normal"
      style={{ '--rang': rang }}
    >
      <Google />
      Continuer avec Google
    </button>
  )
}
