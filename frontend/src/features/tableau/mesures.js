/** Mesures de test de la version en service : la dermoscopie d'abord, sinon le premier domaine. */
export function mesuresEnService(versions) {
  const active = versions?.find((v) => v.active)
  const test = active?.metriques?.test
  if (!test) return active ? { active, mesures: null } : null
  const domaine = test.dermoscopique ? 'dermoscopique' : Object.keys(test)[0]
  return { active, domaine, mesures: test[domaine] }
}
