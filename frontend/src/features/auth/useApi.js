import { useCallback } from 'react'
import { api } from '../../shared/api/client'
import { useSession } from './useSession'

/** Appelle l'API avec le jeton de la session en cours. */
export function useApi() {
  const { getToken } = useSession()
  return useCallback(
    async (chemin, options) => api(chemin, { ...options, token: await getToken() }),
    [getToken],
  )
}
