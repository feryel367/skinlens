import { ClerkProvider } from '@clerk/react'
import { Outlet } from 'react-router'
import SessionProvider from '../features/auth/SessionProvider'

export default function Racine() {
  return (
    <ClerkProvider publishableKey={import.meta.env.VITE_CLERK_PUBLISHABLE_KEY}>
      <SessionProvider>
        <Outlet />
      </SessionProvider>
    </ClerkProvider>
  )
}
