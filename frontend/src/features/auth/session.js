import { api } from '../../shared/api/client'

// Simple indice « une session native existe » : aucun jeton n'est écrit dans le navigateur.
const INDICE = 'skinlens.session-native'
const MARGE_MS = 10_000

let acces = null
let rafraichissement = null

export function sessionProbable() {
  try {
    return localStorage.getItem(INDICE) === '1'
  } catch {
    return false
  }
}

export function ouvrirSession(jetonAcces) {
  acces = jetonAcces
  localStorage.setItem(INDICE, '1')
}

export function fermerSession() {
  acces = null
  localStorage.removeItem(INDICE)
}

function expireBientot(jeton) {
  const charge = jeton.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
  return JSON.parse(atob(charge)).exp * 1000 < Date.now() + MARGE_MS
}

/** Le refresh part tout seul dans le cookie ; les appels simultanés partagent la même requête. */
export async function jetonNatif() {
  if (acces && !expireBientot(acces)) return acces

  rafraichissement ??= api('/auth/rafraichir/', { methode: 'POST' })
    .then((reponse) => {
      acces = reponse.access
      return acces
    })
    .finally(() => {
      rafraichissement = null
    })
  return rafraichissement
}
