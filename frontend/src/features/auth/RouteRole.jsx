import { Navigate, Outlet, useOutletContext } from 'react-router'

/** Confort d'affichage seulement : la vraie vérification du rôle est faite par l'API. */
export default function RouteRole({ roles }) {
  const moi = useOutletContext()
  return roles.includes(moi.role) ? <Outlet context={moi} /> : <Navigate to="/espace" replace />
}
