import { apiFichier } from '../../shared/api/client'
import { useAction } from '../../shared/hooks/useAction'
import { useSession } from '../auth/useSession'

/** Le PDF exige le jeton : téléchargé en mémoire, puis proposé au navigateur. */
export function useTelechargement() {
  const { getToken } = useSession()
  return useAction(async (chemin, nom) => {
    const fichier = await apiFichier(chemin, { token: await getToken() })
    const lien = document.createElement('a')
    lien.href = URL.createObjectURL(fichier)
    lien.download = nom
    lien.click()
    setTimeout(() => URL.revokeObjectURL(lien.href), 1000)
  })
}
