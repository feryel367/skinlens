export class ErreurApi extends Error {
  constructor(status, details) {
    super(`Erreur ${status}`)
    this.status = status
    this.details = details
  }
}

async function requete(chemin, { methode = 'GET', corps, token, signal } = {}) {
  // Pour un FormData, le navigateur écrit lui-même l'en-tête multipart.
  const estJson = corps && !(corps instanceof FormData)
  const reponse = await fetch(`/api${chemin}`, {
    method: methode,
    signal,
    headers: {
      ...(estJson && { 'Content-Type': 'application/json' }),
      ...(token && { Authorization: `Bearer ${token}` }),
    },
    body: estJson ? JSON.stringify(corps) : corps,
  })
  if (!reponse.ok) {
    throw new ErreurApi(reponse.status, await reponse.json().catch(() => null))
  }
  return reponse
}

export async function api(chemin, options) {
  const reponse = await requete(chemin, options)
  return reponse.json().catch(() => null)
}

export async function apiFichier(chemin, options) {
  const reponse = await requete(chemin, options)
  return reponse.blob()
}
