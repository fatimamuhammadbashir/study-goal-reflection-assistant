import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  Clock3,
  Compass,
  Info,
  ListChecks,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react'
import { api, ApiError } from '../api'
import type { GoalDetail, Meta, Proposal } from '../types'
import {
  focusConfidenceLabel,
  formatMinutes,
  pluralise,
  weekLabel,
} from '../utils'
import { Pill } from './Pill'
import { useToast } from './ToastProvider'
import { saveGoalDetail } from '../storage'
import type { JournalFormValues } from './JournalComposer'

export function ProposalView({
  proposal,
  values,
  meta,
  onBack,
}: {
  proposal: Proposal
  values: JournalFormValues
  meta: Meta
  onBack: () => void
}) {
  const navigate = useNavigate()
  const { pushToast } = useToast()
  const [title, setTitle] = useState(proposal.goal.title)
  const [outcome, setOutcome] = useState(
    proposal.goal.outcome || values.motivation,
  )
  const [plannedSessions, setPlannedSessions] = useState(
    proposal.goal.planned_sessions,
  )
  const [confirming, setConfirming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const sessionMinutes = values.sessionMinutes
  const maxSessions = Math.min(
    meta.planning.max_sessions,
    Math.max(1, proposal.planning.capacity_sessions),
  )
  const plannedMinutes = plannedSessions * sessionMinutes

  async function confirm() {
    if (!title.trim()) {
      setError('Give the goal a short title before confirming.')
      return
    }
    if (!outcome.trim()) {
      setError('Describe the result that would make the week worthwhile.')
      return
    }
    setConfirming(true)
    setError(null)
    try {
      const detail: GoalDetail = await api.confirm({
        journal_text: values.journalText,
        available_minutes: values.availableMinutes,
        session_minutes: sessionMinutes,
        confidence: values.confidence,
        week_start: values.weekStart,
        focus_area_id: proposal.goal.focus_area_id,
        title: title.trim(),
        outcome: outcome.trim(),
        motivation: values.motivation.trim(),
        planned_sessions: plannedSessions,
      })
      saveGoalDetail(detail)
      pushToast(
        'success',
        'Weekly goal confirmed',
        `${detail.goal.title} Â· ${pluralise(detail.goal.planned_sessions, 'session')}.`,
      )
      navigate(`/goals/${detail.goal.goal_id}`)
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : 'The goal could not be confirmed.',
      )
    } finally {
      setConfirming(false)
    }
  }

  return (
    <div className="page-stack">
      <button type="button" className="back-link" onClick={onBack}>
        <ArrowLeft size={15} /> Edit the journal
      </button>

      <section className="proposal-hero" aria-labelledby="proposal-title">
        <div>
          <span className="eyebrow">Step 2 Â· Confirm the week</span>
          <h1 id="proposal-title">{proposal.goal.title}</h1>
          <p>
            {weekLabel(proposal.week_start)} Â·{' '}
            {focusConfidenceLabel(proposal.goal.focus_confidence)} Â·{' '}
            {proposal.goal.focus_source === 'journal_cue'
              ? 'suggested by the journal'
              : 'chosen by you'}
          </p>
        </div>
        <Pill tone="accent">
          <Target size={12} aria-hidden="true" /> {proposal.goal.focus_area_name}
        </Pill>
      </section>

      <div className="proposal-layout">
        <div className="proposal-main">
          <section className="panel" aria-labelledby="confirm-title">
            <div className="panel-head">
              <div>
                <span className="eyebrow">Your decision</span>
                <h2 id="confirm-title">Make the goal yours</h2>
              </div>
              <span className="panel-badge">Nothing saved yet</span>
            </div>

            <div className="proposal-summary-stats">
              <div>
                <Clock3 size={16} aria-hidden="true" />
                <span>Available</span>
                <strong>{formatMinutes(values.availableMinutes)}</strong>
              </div>
              <div>
                <ListChecks size={16} aria-hidden="true" />
                <span>Planned</span>
                <strong>{formatMinutes(plannedMinutes)}</strong>
              </div>
              <div>
                <CalendarDays size={16} aria-hidden="true" />
                <span>Buffer</span>
                <strong>{formatMinutes(values.availableMinutes - plannedMinutes)}</strong>
              </div>
              <div>
                <Sparkles size={16} aria-hidden="true" />
                <span>Confidence</span>
                <strong>{values.confidence}/5</strong>
              </div>
            </div>

            <div className="field">
              <label htmlFor="goal-title-confirm">Goal title</label>
              <input
                id="goal-title-confirm"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                maxLength={meta.input.max_title_characters}
              />
            </div>
            <div className="field">
              <label htmlFor="goal-outcome-confirm">
                What would make this week worthwhile?
              </label>
              <textarea
                id="goal-outcome-confirm"
                value={outcome}
                onChange={(event) => setOutcome(event.target.value)}
                maxLength={meta.input.max_outcome_characters}
                rows={3}
              />
            </div>
            <div className="field">
              <label htmlFor="planned-sessions">Planned sessions</label>
              <select
                id="planned-sessions"
                value={plannedSessions}
                onChange={(event) => setPlannedSessions(Number(event.target.value))}
              >
                {Array.from({ length: maxSessions }, (_, index) => index + 1).map(
                  (count) => (
                    <option key={count} value={count}>
                      {count} Ã— {sessionMinutes} minutes ({formatMinutes(count * sessionMinutes)})
                    </option>
                  ),
                )}
              </select>
              <span className="field-help">
                {proposal.planning.confidence_cap_sessions < maxSessions
                  ? `The proposal suggested ${proposal.goal.planned_sessions} because of your confidence report, but you may confirm up to ${maxSessions}.`
                  : `Up to ${maxSessions} sessions fit inside your reported time.`}
              </span>
            </div>

            {error ? (
              <div className="inline-alert" role="alert">
                <AlertTriangle size={17} aria-hidden="true" />
                <div>
                  <strong>That goal cannot be confirmed yet</strong>
                  <p>{error}</p>
                </div>
              </div>
            ) : null}

            <div className="form-actions">
              <button type="button" className="button button-secondary" onClick={onBack}>
                Keep editing
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => void confirm()}
                disabled={confirming}
              >
                {confirming ? (
                  <LoaderCircle size={16} className="spin" aria-hidden="true" />
                ) : (
                  <CheckCircle2 size={16} />
                )}
                {confirming ? 'Confirming' : 'Confirm weekly goal'}
                {!confirming ? <ArrowRight size={15} /> : null}
              </button>
            </div>
          </section>

          <section className="panel" aria-labelledby="criteria-title">
            <span className="eyebrow">Success looks like</span>
            <h2 id="criteria-title">Process goals, not performance claims</h2>
            <ul className="criteria-list">
              {proposal.goal.success_criteria.map((criterion) => (
                <li key={criterion}>
                  <CheckCircle2 size={15} aria-hidden="true" />
                  {criterion}
                </li>
              ))}
            </ul>
            <p className="fine-print">
              These criteria describe actions and reflection. They do not claim a
              grade, mastery or ability level.
            </p>
          </section>

          <section className="panel" aria-labelledby="prompts-title">
            <div className="panel-head">
              <div>
                <span className="eyebrow">Reflective prompts</span>
                <h2 id="prompts-title">Questions for this week</h2>
              </div>
              <Pill tone="info">Selected by focus and barriers</Pill>
            </div>
            <div className="prompt-list">
              {proposal.prompts.map((prompt) => (
                <article key={prompt.prompt_id} className="prompt-card">
                  <Pill tone="neutral">{prompt.phase}</Pill>
                  <p>{prompt.text}</p>
                  <span>{prompt.rationale}</span>
                  <em>{prompt.match_reasons.join(' Â· ')}</em>
                </article>
              ))}
            </div>
          </section>
        </div>

        <aside className="proposal-aside" aria-label="Journal evidence and assumptions">
          <section className="panel compact-panel">
            <span className="eyebrow">From your journal</span>
            <h2>What the proposal noticed</h2>
            <Pill tone={proposal.journal.focus_confidence === 'clear' ? 'success' : 'warning'}>
              {focusConfidenceLabel(proposal.journal.focus_confidence)}
            </Pill>
            <div className="cue-scores">
              {proposal.journal.focus_scores.map((score) => (
                <div key={score.focus_area_id}>
                  <span>{score.focus_area_name}</span>
                  <strong>{score.score}</strong>
                  <div className="cue-bar" aria-hidden="true">
                    <span
                      style={{
                        width: `${Math.min(
                          100,
                          (score.score /
                            Math.max(1, proposal.journal.focus_scores[0].score)) *
                            100,
                        )}%`,
                      }}
                    />
                  </div>
                  <em>
                    {[...score.matched_phrases, ...score.matched_keywords]
                      .slice(0, 4)
                      .join(', ') || 'No literal match'}
                  </em>
                </div>
              ))}
            </div>
            {proposal.journal.barriers.length > 0 ? (
              <div className="barrier-list">
                <strong>Reported barriers</strong>
                {proposal.journal.barriers.map((barrier) => (
                  <Pill key={barrier.id} tone="warning">
                    {barrier.name}
                  </Pill>
                ))}
              </div>
            ) : null}
          </section>

          {proposal.journal.signals.length > 0 ? (
            <section className="panel compact-panel">
              <span className="eyebrow">Literal cues</span>
              <h2>Sentences that shaped the plan</h2>
              <ul className="cue-list">
                {proposal.journal.signals.map((signal) => (
                  <li key={signal}>{signal}</li>
                ))}
              </ul>
              <p className="fine-print">
                These are excerpts selected by cue words, not an interpretation of
                your ability. They are not saved after confirmation.
              </p>
            </section>
          ) : null}

          <section className="panel compact-panel assumptions-panel">
            <span className="eyebrow">Assumptions</span>
            <h2>How the week was sized</h2>
            <ul>
              {proposal.planning.assumptions.map((assumption) => (
                <li key={assumption}>{assumption}</li>
              ))}
            </ul>
            <div className="guardrail-note">
              <ShieldCheck size={16} aria-hidden="true" />
              <span>{proposal.disclaimer}</span>
            </div>
          </section>

          <section className="panel compact-panel">
            <Compass size={19} className="rail-icon" aria-hidden="true" />
            <h2>Not sure?</h2>
            <p className="fine-print">
              Go back and reduce the available time or choose a shorter session.
              A smaller confirmed plan is better than an ambitious plan you cannot
              use.
            </p>
            <p className="fine-print">
              <Info size={13} aria-hidden="true" /> The proposal is not saved until
              you confirm it.
            </p>
          </section>
        </aside>
      </div>
    </div>
  )
}

