import { Navigate, Outlet } from 'react-router'
import Attente from '../../shared/ui/Attente'
import { useSession } from './useSession'

export default function RouteProtegee() {
  const { pret, connecte } = useSession()

  if (!pret) return <Attente />
  return connecte ? <Outlet /> : <Navigate to="/connexion" replace />
}
