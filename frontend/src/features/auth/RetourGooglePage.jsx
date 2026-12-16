import { AuthenticateWithRedirectCallback } from '@clerk/react'
import Attente from '../../shared/ui/Attente'

export default function RetourGooglePage() {
  return (
    <>
      <Attente />
      <AuthenticateWithRedirectCallback />
    </>
  )
}
