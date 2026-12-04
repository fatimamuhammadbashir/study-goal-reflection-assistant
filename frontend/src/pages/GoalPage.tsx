import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  CalendarDays,
  CheckCircle2,
  CircleHelp,
  ClipboardList,
  Clock3,
  Compass,
  History,
  LoaderCircle,
  ShieldCheck,
  Target,
} from 'lucide-react'
import { api, ApiError } from '../api'
import { CheckInForm } from '../components/CheckInForm'
import { DataGuardrail, ProgressPanel } from '../components/ProgressPanel'
import { PageHeader } from '../components/PageHeader'
import { Pill } from '../components/Pill'
import { ErrorState, LoadingState } from '../components/States'
import { useToast } from '../components/ToastProvider'
import { useGoal, useMeta } from '../hooks/useApiResources'
import { loadGoal, saveGoalDetail } from '../storage'
import type { GoalDetail } from '../types'
import {
  formatConfidence,
  formatDate,
  formatMinutes,
  focusConfidenceLabel,
  pluralise,
  trendLabel,
  trendTone,
  weekLabel,
} from '../utils'

export default function GoalPage() {
  const { goalId = '' } = useParams()
  const goal = useGoal(goalId)
  const meta = useMeta()
  const { pushToast } = useToast()
  const [detail, setDetail] = useState<GoalDetail | null>(null)
  const [completing, setCompleting] = useState(false)
  const [booting, setBooting] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setBooting(true)
    setError(null)
    const stored = loadGoal(goalId)
    async function boot() {
      if (stored) {
        const computed = await api.compute(stored.goal)
        if (!active) return
        setDetail(computed)
        saveGoalDetail(computed)
        return
      }
      if (goal.data) {
        if (!active) return
        setDetail(goal.data)
        saveGoalDetail(goal.data)
        return
      }
      if (goal.error) {
        throw new Error(goal.error)
      }
    }
    void boot()
      .catch((cause: unknown) => {
        if (!active) return
        setError(
          cause instanceof Error ? cause.message : 'The goal could not be opened.',
        )
      })
      .finally(() => {
        if (active) setBooting(false)
      })
    return () => {
      active = false
    }
  }, [goalId, goal.data, goal.error])

  async function markComplete() {
    if (!detail) return
    setCompleting(true)
    setError(null)
    try {
      const updated = await api.compute(detail.goal, { complete: true })
      saveGoalDetail(updated)
      setDetail(updated)
      pushToast('success', 'Goal closed', 'Your weekly record is now complete.')
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : 'The goal could not be closed.',
      )
    } finally {
      setCompleting(false)
    }
  }

  if (booting && !detail) {
    return (
      <>
        <Link to="/goals" className="back-link">
          <ArrowLeft size={15} /> Weekly goals
        </Link>
        <section className="panel">
          <LoadingState label="Opening the weekly goal" rows={6} />
        </section>
      </>
    )
  }

  if (goal.error || !detail) {
    return (
      <>
        <Link to="/goals" className="back-link">
          <ArrowLeft size={15} /> Weekly goals
        </Link>
        <ErrorState
          title="That goal could not be opened"
          message={error ?? goal.error ?? 'The goal was not found.'}
          onRetry={goal.reload}
        />
      </>
    )
  }

  const record = detail.goal
  const completed = record.status === 'completed'

  return (
    <>
      <Link to="/goals" className="back-link">
        <ArrowLeft size={15} /> Weekly goals
      </Link>

      <PageHeader
        eyebrow={`Goal ${record.goal_id}`}
        title={record.title}
        description={
          <>
            {weekLabel(record.week_start)} Â· {record.focus_area_name} Â·{' '}
            {pluralise(record.planned_sessions, 'session')} of{' '}
            {record.session_minutes} minutes Â· confirmed{' '}
            {formatDate(record.created_at)}
          </>
        }
        action={
          <div className="goal-header-actions">
            <Pill tone={trendTone(detail.summary.trend)}>
              {trendLabel(detail.summary.trend)}
            </Pill>
            {completed ? (
              <Pill tone="success">
                <CheckCircle2 size={12} aria-hidden="true" /> Completed
              </Pill>
            ) : (
              <button
                type="button"
                className="button button-secondary"
                onClick={() => void markComplete()}
                disabled={completing}
              >
                {completing ? (
                  <LoaderCircle size={15} className="spin" aria-hidden="true" />
                ) : (
                  <CheckCircle2 size={15} />
                )}
                {completing ? 'Closing goal' : 'Mark complete'}
              </button>
            )}
          </div>
        }
      />

      {error ? (
        <div className="inline-alert" role="alert">
          <AlertTriangle size={16} aria-hidden="true" />
          <p>{error}</p>
        </div>
      ) : null}

      <section className="stats-strip" aria-label="Goal summary">
        <div className="stat">
          <span className="stat-icon" aria-hidden="true">
            <Target size={18} />
          </span>
          <span className="stat-copy">
            <span className="stat-label">Planned</span>
            <strong>{formatMinutes(record.planned_minutes)}</strong>
            <em>
              {record.planned_sessions} Ã— {record.session_minutes} min
            </em>
          </span>
        </div>
        <div className="stat">
          <span className="stat-icon" aria-hidden="true">
            <Clock3 size={18} />
          </span>
          <span className="stat-copy">
            <span className="stat-label">Logged</span>
            <strong>{formatMinutes(detail.summary.minutes_logged)}</strong>
            <em>{detail.summary.completion_percent}% of sessions</em>
          </span>
        </div>
        <div className="stat">
          <span className="stat-icon" aria-hidden="true">
            <ClipboardList size={18} />
          </span>
          <span className="stat-copy">
            <span className="stat-label">Check-ins</span>
            <strong>{detail.summary.checkin_count}</strong>
            <em>All self-reported</em>
          </span>
        </div>
        <div className="stat">
          <span className="stat-icon" aria-hidden="true">
            <CircleHelp size={18} />
          </span>
          <span className="stat-copy">
            <span className="stat-label">Confidence</span>
            <strong>{formatConfidence(detail.summary.latest_confidence)}</strong>
            <em>Latest self-report</em>
          </span>
        </div>
      </section>

      <div className="goal-detail-layout">
        <div className="goal-detail-main">
          <ProgressPanel detail={detail} />

          {completed ? (
            <section className="panel completion-panel">
              <CheckCircle2 size={22} aria-hidden="true" />
              <div>
                <span className="eyebrow">Week closed</span>
                <h2>Write the one sentence before moving on.</h2>
                <p>
                  What helped or got in the way? That reflection is the part a
                  completion percentage cannot capture.
                </p>
              </div>
            </section>
          ) : meta.data ? (
            <CheckInForm
              goal={record}
              meta={meta.data}
              onCheckedIn={(updated) => {
                saveGoalDetail(updated)
                setDetail(updated)
                pushToast(
                  'success',
                  'Check-in saved',
                  'Progress and the next action were recalculated.',
                )
              }}
            />
          ) : (
            <LoadingState label="Loading check-in form" rows={3} />
          )}

          <section className="panel" aria-labelledby="history-title">
            <div className="panel-head">
              <div>
                <span className="eyebrow">Check-in log</span>
                <h2 id="history-title">What you reported</h2>
              </div>
              <History size={18} className="rail-icon" aria-hidden="true" />
            </div>
            {record.checkins.length === 0 ? (
              <p className="muted small">
                No check-ins yet. Log one after a real session â€” a partial session
                counts.
              </p>
            ) : (
              <ol className="checkin-list">
                {record.checkins.map((item) => (
                  <li key={item.checkin_id} className="checkin-item">
                    <div className="checkin-date">
                      <CalendarDays size={15} aria-hidden="true" />
                      <strong>{formatDate(item.session_date)}</strong>
                      <span>{item.checkin_id}</span>
                    </div>
                    <div className="checkin-facts">
                      <Pill tone="neutral">
                        {pluralise(item.sessions, 'session')} Â·{' '}
                        {formatMinutes(item.minutes)}
                      </Pill>
                      <Pill tone={item.confidence_after <= 2 ? 'warning' : 'success'}>
                        Confidence {item.confidence_after}/5
                      </Pill>
                    </div>
                    {item.note ? <p>{item.note}</p> : null}
                  </li>
                ))}
              </ol>
            )}
          </section>

          <DataGuardrail />
        </div>

        <aside className="goal-detail-aside" aria-label="Goal contract and journal cues">
          <section className="panel compact-panel" aria-labelledby="contract-title">
            <span className="eyebrow">Goal contract</span>
            <h2 id="contract-title">What you confirmed</h2>
            <p className="goal-outcome">{record.outcome}</p>
            {record.motivation ? (
              <p className="fine-print">Why: {record.motivation}</p>
            ) : null}
            <ul className="criteria-list criteria-list-small">
              {record.success_criteria.map((criterion) => (
                <li key={criterion}>
                  <CheckCircle2 size={14} aria-hidden="true" />
                  {criterion}
                </li>
              ))}
            </ul>
            <dl className="summary-list summary-list-stack">
              <div>
                <dt>Week</dt>
                <dd>{weekLabel(record.week_start)}</dd>
              </div>
              <div>
                <dt>Available</dt>
                <dd>{formatMinutes(record.available_minutes)}</dd>
              </div>
              <div>
                <dt>Planned</dt>
                <dd>{formatMinutes(record.planned_minutes)}</dd>
              </div>
              <div>
                <dt>Confidence at plan</dt>
                <dd>{record.confidence}/5</dd>
              </div>
            </dl>
          </section>

          <section className="panel compact-panel" aria-labelledby="cues-title">
            <span className="eyebrow">Journal cues kept</span>
            <h2 id="cues-title">Why this focus</h2>
            <Pill tone="info">
              {focusConfidenceLabel(record.journal.focus_confidence)}
            </Pill>
            <div className="kept-cues">
              {record.journal.focus_scores.slice(0, 2).map((score) => (
                <div key={score.focus_area_id}>
                  <strong>{score.focus_area_name}</strong>
                  <span>Score {score.score}</span>
                  <em>
                    {[...score.matched_phrases, ...score.matched_keywords]
                      .slice(0, 4)
                      .join(', ') || 'No literal match'}
                  </em>
                </div>
              ))}
            </div>
            {record.journal.barriers.length > 0 ? (
              <div className="barrier-list">
                <strong>Reported barriers</strong>
                {record.journal.barriers.map((barrier) => (
                  <Pill key={barrier.id} tone="warning">
                    {barrier.name}
                  </Pill>
                ))}
              </div>
            ) : null}
            <p className="fine-print">
              {record.journal.signal_count} literal cue sentences informed the
              proposal. The raw journal and those sentences were not saved.
            </p>
          </section>

          <section className="panel compact-panel" aria-labelledby="assumptions-title">
            <span className="eyebrow">Assumptions</span>
            <h2 id="assumptions-title">How the week was sized</h2>
            <ul className="assumption-list">
              {record.assumptions.map((assumption) => (
                <li key={assumption}>{assumption}</li>
              ))}
            </ul>
            <p className="fine-print">
              <ShieldCheck size={13} aria-hidden="true" /> This is a schedule, not
              a judgement.
            </p>
          </section>

          <section className="panel compact-panel">
            <Compass size={19} className="rail-icon" aria-hidden="true" />
            <h2>Need a new week?</h2>
            <p className="fine-print">
              Close this goal, then start another reflection. Old checks stay in
              the record.
            </p>
            <Link to="/" className="button button-primary">
              New reflection
            </Link>
          </section>
        </aside>
      </div>
    </>
  )
}

