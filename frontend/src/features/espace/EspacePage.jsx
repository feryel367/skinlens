import { useOutletContext } from 'react-router'
import TableauDeBordPage from '../tableau/TableauDeBordPage'
import AccueilPatient from './AccueilPatient'
import AccueilPraticien from './AccueilPraticien'

/** Chaque rôle arrive sur ce qu'il a à faire, pas sur des chiffres décoratifs. */
export default function EspacePage() {
  const moi = useOutletContext()
  if (moi.role === 'admin') return <TableauDeBordPage />
  if (moi.role === 'praticien') return <AccueilPraticien moi={moi} />
  return <AccueilPatient moi={moi} />
}
