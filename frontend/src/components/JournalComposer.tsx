import { useState } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  FileText,
  Lightbulb,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api, ApiError } from '../api'
import type { Meta, Proposal, SampleJournal } from '../types'
import { formatMinutes, mondayFor, pluralise } from '../utils'

export interface JournalFormValues {
  journalText: string
  title: string
  motivation: string
  availableMinutes: number
  sessionMinutes: number
  confidence: number
  weekStart: string
  focusAreaId: string
}

export function JournalComposer({
  meta,
  onProposed,
}: {
  meta: Meta
  onProposed: (proposal: Proposal, values: JournalFormValues) => void
}) {
  const [values, setValues] = useState<JournalFormValues>({
    journalText: '',
    title: '',
    motivation: '',
    availableMinutes: meta.planning.default_available_minutes,
    sessionMinutes: 25,
    confidence: 3,
    weekStart: mondayFor(),
    focusAreaId: '',
  })
  const [proposing, setProposing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [activeSample, setActiveSample] = useState<string | null>(null)

  function update<K extends keyof JournalFormValues>(
    key: K,
    value: JournalFormValues[K],
  ) {
    setValues((current) => ({ ...current, [key]: value }))
    setError(null)
    setActiveSample(null)
  }

  function loadSample(sample: SampleJournal) {
    setValues({
      journalText: sample.text,
      title: sample.title,
      motivation: sample.motivation,
      availableMinutes: sample.available_minutes,
      sessionMinutes: sample.session_minutes,
      confidence: sample.confidence,
      weekStart: values.weekStart,
      focusAreaId: '',
    })
    setActiveSample(sample.id)
    setError(null)
  }

  async function propose() {
    const text = values.journalText.trim()
    if (text.length < meta.input.min_journal_characters) {
      setError(
        `Write at least ${meta.input.min_journal_characters} characters so the reflection has context.`,
      )
      return
    }
    if (text.length > meta.input.max_journal_characters) {
      setError(
        `Keep the journal entry under ${meta.input.max_journal_characters.toLocaleString('en-GB')} characters.`,
      )
      return
    }
    setProposing(true)
    setError(null)
    try {
      const proposal = await api.propose({
        journal_text: text,
        available_minutes: values.availableMinutes,
        session_minutes: values.sessionMinutes,
        confidence: values.confidence,
        week_start: values.weekStart,
        ...(values.focusAreaId ? { focus_area_id: values.focusAreaId } : {}),
        title: values.title.trim(),
        motivation: values.motivation.trim(),
      })
      onProposed(proposal, values)
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : 'The journal could not be read into a proposal.',
      )
    } finally {
      setProposing(false)
    }
  }

  const characters = values.journalText.length
  const underLimit = characters > 0 && characters < meta.input.min_journal_characters

  return (
    <section className="panel" aria-labelledby="journal-title">
      <div className="panel-head">
        <div>
          <span className="eyebrow">Step 1 Â· Journal</span>
          <h2 id="journal-title">What is the week asking of you?</h2>
        </div>
        <span className="panel-badge">
          {characters.toLocaleString('en-GB')} /{' '}
          {meta.input.max_journal_characters.toLocaleString('en-GB')}
        </span>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          void propose()
        }}
      >
        <div className="field">
          <label htmlFor="journal-text">Journal entry</label>
          <textarea
            id="journal-text"
            className="lesson-textarea journal-textarea"
            value={values.journalText}
            onChange={(event) => update('journalText', event.target.value)}
            rows={10}
            placeholder="What are you trying to study? What has been getting in the way? What time and energy do you actually have this week?"
            aria-describedby="journal-help"
          />
          <div className="field-label-row">
            <p id="journal-help" className="field-help">
              Write in your own words. The tool extracts literal cues; it does not
              grade the writing or estimate ability.
            </p>
            <span className={`character-count ${underLimit ? 'under' : ''}`}>
              {pluralise(characters, 'character')}
            </span>
          </div>
        </div>

        <div className="form-grid">
          <div className="field">
            <label htmlFor="available-minutes">Minutes available this week</label>
            <input
              id="available-minutes"
              type="number"
              min={meta.planning.min_available_minutes}
              max={meta.planning.max_available_minutes}
              value={values.availableMinutes}
              onChange={(event) =>
                update('availableMinutes', Number(event.target.value))
              }
            />
            <span className="field-help">
              {formatMinutes(values.availableMinutes)} reported Â·{' '}
              {meta.planning.min_available_minutes}â€“{meta.planning.max_available_minutes}
            </span>
          </div>
          <div className="field">
            <label htmlFor="session-minutes">Preferred session length</label>
            <select
              id="session-minutes"
              value={values.sessionMinutes}
              onChange={(event) =>
                update('sessionMinutes', Number(event.target.value))
              }
            >
              {meta.planning.session_minute_options.map((minutes) => (
                <option key={minutes} value={minutes}>
                  {minutes} minutes
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="confidence">Self-reported confidence</label>
            <select
              id="confidence"
              value={values.confidence}
              onChange={(event) =>
                update('confidence', Number(event.target.value))
              }
            >
              <option value={1}>1 Â· Very low</option>
              <option value={2}>2 Â· Low</option>
              <option value={3}>3 Â· Medium</option>
              <option value={4}>4 Â· High</option>
              <option value={5}>5 Â· Very high</option>
            </select>
            <span className="field-help">
              Used only to size the week. It is not an ability score.
            </span>
          </div>
          <div className="field">
            <label htmlFor="week-start">Week starting</label>
            <input
              id="week-start"
              type="date"
              value={values.weekStart}
              onChange={(event) => update('weekStart', event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="focus-area">Focus area</label>
            <select
              id="focus-area"
              value={values.focusAreaId}
              onChange={(event) => update('focusAreaId', event.target.value)}
            >
              <option value="">Use the journal cues</option>
              {meta.focus_areas.map((area) => (
                <option key={area.id} value={area.id}>
                  {area.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="goal-title">Working title (optional)</label>
            <input
              id="goal-title"
              value={values.title}
              onChange={(event) => update('title', event.target.value)}
              maxLength={meta.input.max_title_characters}
              placeholder="A short name for this week"
            />
          </div>
          <div className="field form-span-2">
            <label htmlFor="motivation">What would make the week worthwhile?</label>
            <input
              id="motivation"
              value={values.motivation}
              onChange={(event) => update('motivation', event.target.value)}
              maxLength={meta.input.max_outcome_characters}
              placeholder="One sentence about the result you care about"
            />
          </div>
        </div>

        {error ? (
          <div className="inline-alert" role="alert">
            <AlertTriangle size={17} aria-hidden="true" />
            <div>
              <strong>That entry needs a small adjustment</strong>
              <p>{error}</p>
            </div>
          </div>
        ) : null}

        <div className="composer-note">
          <ShieldCheck size={15} aria-hidden="true" />
          <span>
            The raw journal is not stored. After confirmation, Study Lantern keeps
            only matched cues, counts and barriers.
          </span>
        </div>

        <div className="form-actions">
          <button
            type="submit"
            className="button button-primary"
            disabled={proposing}
          >
            {proposing ? (
              <LoaderCircle size={16} className="spin" aria-hidden="true" />
            ) : (
              <Sparkles size={16} />
            )}
            {proposing ? 'Reading the journal' : 'Propose a weekly goal'}
            {!proposing ? <ArrowRight size={15} /> : null}
          </button>
        </div>
      </form>

      <div className="sample-rail" aria-labelledby="journal-samples-title">
        <div className="sample-rail-head">
          <div>
            <span className="eyebrow">Synthetic starts</span>
            <h3 id="journal-samples-title">Try a sample journal</h3>
          </div>
          <span className="muted small">No learner data</span>
        </div>
        <div className="sample-grid">
          {meta.samples.map((sample) => (
            <button
              key={sample.id}
              type="button"
              className={`sample-card ${activeSample === sample.id ? 'active' : ''}`}
              onClick={() => loadSample(sample)}
              aria-label={`Load sample: ${sample.title}`}
            >
              <span className="sample-card-top">
                <strong>{sample.title}</strong>
                <FileText size={15} aria-hidden="true" />
              </span>
              <span className="sample-meta">
                {formatMinutes(sample.available_minutes)} Â·{' '}
                {sample.session_minutes}-min sessions Â· confidence {sample.confidence}
                /5
              </span>
              <span className="sample-preview">{sample.text}</span>
            </button>
          ))}
        </div>
        <p className="fine-print">
          <Lightbulb size={13} aria-hidden="true" /> Confidence is your own report.
          The tool never upgrades it into a claim about your ability.
        </p>
      </div>
    </section>
  )
}

