import { createBrowserRouter } from 'react-router'
import AccueilPage from '../features/accueil/AccueilPage'
import HistoriquePage from '../features/analyses/HistoriquePage'
import NouvelleAnalysePage from '../features/analyses/NouvelleAnalysePage'
import AuthLayout from '../features/auth/AuthLayout'
import ConnexionPage from '../features/auth/ConnexionPage'
import InscriptionPage from '../features/auth/InscriptionPage'
import RetourGooglePage from '../features/auth/RetourGooglePage'
import RouteProtegee from '../features/auth/RouteProtegee'
import RouteRole from '../features/auth/RouteRole'
import ComptesPage from '../features/comptes/ComptesPage'
import NouveauPraticienPage from '../features/comptes/NouveauPraticienPage'
import EspaceLayout from '../features/espace/EspaceLayout'
import EspacePage from '../features/espace/EspacePage'
import JournalPage from '../features/journal/JournalPage'
import LabPage from '../features/lab/LabPage'
import ModelesPage from '../features/modeles/ModelesPage'
import LesionDetailPage from '../features/lesions/LesionDetailPage'
import LesionsPage from '../features/lesions/LesionsPage'
import ModifierLesionPage from '../features/lesions/ModifierLesionPage'
import NouvelleLesionPage from '../features/lesions/NouvelleLesionPage'
import MessagesPage from '../features/messagerie/MessagesPage'
import MesDonneesPage from '../features/compte/MesDonneesPage'
import RevueDetailPage from '../features/revue/RevueDetailPage'
import RevuePage from '../features/revue/RevuePage'
import Racine from './Racine'

export const router = createBrowserRouter([
  {
    element: <Racine />,
    children: [
      { path: '/', element: <AccueilPage /> },
      { path: '/sso-callback', element: <RetourGooglePage /> },
      {
        element: <AuthLayout />,
        children: [
          { path: '/connexion', element: <ConnexionPage /> },
          { path: '/inscription', element: <InscriptionPage /> },
        ],
      },
      {
        element: <RouteProtegee />,
        children: [
          {
            path: '/espace',
            element: <EspaceLayout />,
            children: [
              { index: true, element: <EspacePage /> },
              {
                element: <RouteRole roles={['patient']} />,
                children: [
                  { path: 'lesions', element: <LesionsPage /> },
                  { path: 'lesions/nouvelle', element: <NouvelleLesionPage /> },
                  { path: 'lesions/:id', element: <LesionDetailPage /> },
                  { path: 'lesions/:id/modifier', element: <ModifierLesionPage /> },
                  { path: 'lesions/:id/analyses/nouvelle', element: <NouvelleAnalysePage /> },
                  { path: 'historique', element: <HistoriquePage /> },
                  { path: 'mes-donnees', element: <MesDonneesPage /> },
                ],
              },
              {
                element: <RouteRole roles={['praticien']} />,
                children: [
                  { path: 'revue', element: <RevuePage /> },
                  { path: 'revue/:id', element: <RevueDetailPage /> },
                  { path: 'revue/:id/lab', element: <LabPage /> },
                ],
              },
              {
                element: <RouteRole roles={['patient', 'praticien']} />,
                children: [{ path: 'messages', element: <MessagesPage /> }],
              },
              {
                element: <RouteRole roles={['praticien', 'admin']} />,
                children: [{ path: 'modeles', element: <ModelesPage /> }],
              },
              {
                element: <RouteRole roles={['admin']} />,
                children: [
                  { path: 'comptes', element: <ComptesPage /> },
                  { path: 'comptes/nouveau-praticien', element: <NouveauPraticienPage /> },
                  { path: 'journal', element: <JournalPage /> },
                ],
              },
            ],
          },
        ],
      },
    ],
  },
])
