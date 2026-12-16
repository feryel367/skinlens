import { useState } from 'react'

/** Filtres d'une liste paginée : changer un filtre ramène à la page 1. */
export function useFiltres(depart = {}) {
  const [filtres, setFiltres] = useState({ ...depart, page: 1 })

  const filtrer = (changement) => setFiltres((actuels) => ({ ...actuels, ...changement, page: 1 }))
  const allerA = (page) => setFiltres((actuels) => ({ ...actuels, page }))
  const requete = new URLSearchParams(Object.entries(filtres).filter(([, valeur]) => valeur !== ''))

  return { filtres, filtrer, allerA, requete }
}
