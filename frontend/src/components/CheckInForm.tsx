import { useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  Plus,
  ShieldCheck,
} from 'lucide-react'
import { api, ApiError } from '../api'
import type { GoalDetail, Meta, SavedGoal } from '../types'
import { formatMinutes } from '../utils'

export function CheckInForm({
  goal,
  meta,
  onCheckedIn,
}: {
  goal: SavedGoal
  meta: Meta
  onCheckedIn: (detail: GoalDetail) => void
}) {
  const today = new Date().toISOString().slice(0, 10)
  const initialDate = today < goal.week_start ? goal.week_start : today
  const [sessionDate, setSessionDate] = useState(initialDate)
  const [minutes, setMinutes] = useState(goal.session_minutes)
  const [sessions, setSessions] = useState(1)
  const [confidence, setConfidence] = useState(3)
  const [note, setNote] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  async function submit() {
    if (!sessionDate) {
      setError('Choose the date of the session.')
      return
    }
    if (minutes < 1) {
      setError('Minutes must be at least 1.')
      return
    }
    setSaving(true)
    setError(null)
    setSuccess(false)
    try {
      const detail = await api.compute(goal, {
        checkin: {
          session_date: sessionDate,
          minutes,
          sessions,
          confidence_after: confidence,
          completed: true,
          note: note.trim(),
        },
      })
      onCheckedIn(detail)
      setNote('')
      setSuccess(true)
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : 'The check-in could not be saved.',
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="panel checkin-panel" aria-labelledby="checkin-title">
      <div className="panel-head">
        <div>
          <span className="eyebrow">Self-report</span>
          <h2 id="checkin-title">Log a check-in</h2>
        </div>
        <PillLike />
      </div>
      <p className="muted small">
        Log what happened, including a partial session. This is your report, not a
        measurement taken by the tool.
      </p>

      <div className="checkin-grid">
        <div className="field">
          <label htmlFor="checkin-date">Session date</label>
          <input
            id="checkin-date"
            type="date"
            value={sessionDate}
            min={goal.week_start}
            max={today}
            onChange={(event) => setSessionDate(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="checkin-minutes">Minutes</label>
          <input
            id="checkin-minutes"
            type="number"
            min={1}
            max={600}
            value={minutes}
            onChange={(event) => setMinutes(Number(event.target.value))}
          />
          <span className="field-help">{formatMinutes(minutes)}</span>
        </div>
        <div className="field">
          <label htmlFor="checkin-sessions">Sessions completed</label>
          <select
            id="checkin-sessions"
            value={sessions}
            onChange={(event) => setSessions(Number(event.target.value))}
          >
            <option value={1}>1 session</option>
            <option value={2}>2 sessions</option>
            <option value={3}>3 sessions</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="checkin-confidence">Confidence after</label>
          <select
            id="checkin-confidence"
            value={confidence}
            onChange={(event) => setConfidence(Number(event.target.value))}
          >
            <option value={1}>1 · Very low</option>
            <option value={2}>2 · Low</option>
            <option value={3}>3 · Medium</option>
            <option value={4}>4 · High</option>
            <option value={5}>5 · Very high</option>
          </select>
        </div>
      </div>

      <div className="field">
        <label htmlFor="checkin-note">What did you notice? (optional)</label>
        <textarea
          id="checkin-note"
          value={note}
          onChange={(event) => setNote(event.target.value)}
          maxLength={meta.input.max_note_characters}
          rows={2}
          placeholder="What helped, what got in the way, or what to try next time"
        />
        <span className="field-help">
          {note.length}/{meta.input.max_note_characters} characters
        </span>
      </div>

      {error ? (
        <div className="inline-alert inline-alert-small" role="alert">
          <AlertTriangle size={16} aria-hidden="true" />
          <p>{error}</p>
        </div>
      ) : null}
      {success ? (
        <div className="inline-note" role="status">
          <CheckCircle2 size={16} aria-hidden="true" />
          <span>Check-in saved. The summary and next action are updated.</span>
        </div>
      ) : null}

      <button
        type="button"
        className="button button-primary"
        onClick={() => void submit()}
        disabled={saving}
      >
        {saving ? (
          <LoaderCircle size={16} className="spin" aria-hidden="true" />
        ) : (
          <Plus size={16} />
        )}
        {saving ? 'Saving check-in' : 'Save check-in'}
      </button>

      <p className="fine-print checkin-privacy">
        <ShieldCheck size={13} aria-hidden="true" /> Stored locally with the goal.
        It never edits a definition of your ability.
      </p>
    </section>
  )
}

function PillLike() {
  return (
    <span className="pill pill-neutral">
      <Clock3 size={12} aria-hidden="true" />
      About 1 minute
    </span>
  )
}
