import { useEffect, useRef, useState } from 'react'
import { useOutletContext } from 'react-router'
import { formaterDateHeure } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { Coche } from '../../shared/ui/icones'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import { useEvenements, useTempsReel } from './contextes'

const MAX = 2000
const RYTHME_ECRIT = 2500 // ms entre deux signaux « en train d'écrire »
const DUREE_ECRIT = 4000

/** Échange en direct entre le patient et son praticien, à propos d'une analyse. */
export default function Conversation({ analyseId }) {
  const moi = useOutletContext()
  const appeler = useApi()
  const { envoyer: signaler, connecte } = useTempsReel()
  const chemin = `/analyses/${analyseId}/conversation/`
  const { donnees, erreur } = useRessource(chemin)
  const [messages, setMessages] = useState(null)
  const [texte, setTexte] = useState('')
  const [ecrit, setEcrit] = useState(false)
  const fil = useRef(null)
  const dernierSignal = useRef(0)
  const finEcrit = useRef(null)

  const recus = messages ?? donnees?.messages ?? []
  const lire = () => appeler(`${chemin}lu/`, { methode: 'POST' }).catch(() => {})

  useEffect(() => {
    if (donnees) appeler(`${chemin}lu/`, { methode: 'POST' }).catch(() => {})
  }, [donnees, appeler, chemin])

  useEffect(() => {
    fil.current?.scrollTo?.({ top: fil.current.scrollHeight, behavior: 'smooth' })
  }, [recus.length, ecrit])

  useEvenements((evenement) => {
    if (evenement.analyse !== analyseId && evenement.message?.analyse !== analyseId) return
    if (evenement.type === 'message') {
      const { message } = evenement
      setMessages((liste) => {
        const base = liste ?? donnees?.messages ?? []
        return base.some((m) => m.id === message.id) ? base : [...base, message]
      })
      if (message.auteur !== moi.id) {
        setEcrit(false)
        void lire()
      }
    } else if (evenement.type === 'lus') {
      const maintenant = new Date().toISOString()
      setMessages((liste) =>
        (liste ?? donnees?.messages ?? []).map((m) => (m.auteur === moi.id && !m.lu_le ? { ...m, lu_le: maintenant } : m)),
      )
    } else if (evenement.type === 'ecrit') {
      setEcrit(true)
      clearTimeout(finEcrit.current)
      finEcrit.current = setTimeout(() => setEcrit(false), DUREE_ECRIT)
    }
  })

  const envoi = useAction(async () => {
    const message = await appeler(chemin, { methode: 'POST', corps: { texte } })
    setTexte('')
    setMessages((liste) => {
      const base = liste ?? donnees?.messages ?? []
      return base.some((m) => m.id === message.id) ? base : [...base, message]
    })
  })

  const frappe = (valeur) => {
    setTexte(valeur)
    if (Date.now() - dernierSignal.current > RYTHME_ECRIT) {
      dernierSignal.current = Date.now()
      signaler({ type: 'ecrit', analyse: analyseId })
    }
  }

  if (erreur) return <p className="text-sm text-base-content/70">Messagerie indisponible pour cette analyse.</p>
  if (!donnees) return <p className="text-sm text-base-content/70">Chargement…</p>

  const patient = moi.role === 'patient'
  const autre = patient ? donnees.praticien || 'le praticien' : donnees.patient
  const dernierLu = [...recus].reverse().find((m) => m.auteur === moi.id && m.lu_le)

  return (
    <section aria-label={`Échange avec ${autre}`} className="flex flex-col rounded-box border border-base-300 bg-base-100">
      <header className="flex items-center justify-between gap-3 border-b border-base-300 px-4 py-2">
        <p className="text-sm">
          <span className="font-medium">{patient ? (donnees.praticien ? `Dr ${donnees.praticien}` : 'Praticien') : donnees.patient}</span>
          {patient && !donnees.praticien && (
            <span className="text-xs text-base-content/70"> · le premier praticien disponible vous répondra</span>
          )}
        </p>
        <span className="flex items-center gap-1.5 text-xs text-base-content/70">
          <span className={`size-2 rounded-full ${connecte ? 'bg-success' : 'bg-base-300'}`} aria-hidden="true" />
          {connecte ? 'En direct' : 'Reconnexion…'}
        </span>
      </header>

      <ol ref={fil} tabIndex={0} aria-label="Fil des messages" className="flex max-h-80 min-h-32 flex-col gap-2 overflow-y-auto px-4 py-3 outline-none focus-visible:ring-2 focus-visible:ring-primary" aria-live="polite">
        {recus.length === 0 && (
          <li className="m-auto text-center text-sm text-base-content/70">
            {patient
              ? 'Une question sur cette image ? Écrivez au praticien : il vous répondra ici.'
              : 'Aucun message du patient pour le moment.'}
          </li>
        )}
        {recus.map((m) => {
          const mien = m.auteur === moi.id
          return (
            <li key={m.id} className={`flex max-w-[85%] flex-col ${mien ? 'items-end self-end' : 'items-start self-start'}`}>
              <p
                className={`rounded-2xl px-3 py-2 text-sm whitespace-pre-line ${
                  mien ? 'rounded-br-sm bg-primary text-primary-content' : 'rounded-bl-sm bg-base-200'
                }`}
              >
                {m.texte}
              </p>
              <span className="mt-0.5 flex items-center gap-1 text-[11px] text-base-content/70">
                {!mien && `${m.nom} · `}
                {formaterDateHeure(m.envoye_le)}
                {mien && m === dernierLu && (
                  <span className="flex items-center gap-0.5 text-primary">
                    <Coche className="size-3" /> Lu
                  </span>
                )}
              </span>
            </li>
          )
        })}
        {ecrit && (
          <li className="self-start text-xs text-base-content/70">
            <span className="loading loading-dots loading-xs align-middle" aria-hidden="true" /> {autre} est en train d'écrire…
          </li>
        )}
      </ol>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          if (texte.trim()) void envoi.executer()
        }}
        className="flex items-end gap-2 border-t border-base-300 p-3"
      >
        <label className="sr-only" htmlFor={`message-${analyseId}`}>
          Votre message
        </label>
        <textarea
          id={`message-${analyseId}`}
          value={texte}
          maxLength={MAX}
          rows={1}
          placeholder="Votre message…"
          onChange={(e) => frappe(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              e.currentTarget.form.requestSubmit()
            }
          }}
          className="textarea textarea-sm max-h-32 min-h-9 flex-1 resize-none"
        />
        <button type="submit" disabled={envoi.enCours || !texte.trim()} className="btn btn-primary btn-sm">
          Envoyer
        </button>
      </form>
      <div className="px-3">
        <ErreurFormulaire erreurs={envoi.erreurs} />
      </div>
    </section>
  )
}
