import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Clock3,
  Info,
  Lightbulb,
  ListChecks,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react'
import type { GoalDetail } from '../types'
import {
  formatConfidence,
  formatMinutes,
  formatPercent,
  phaseLabel,
  trendLabel,
  trendTone,
} from '../utils'
import { Pill } from './Pill'

export function ProgressPanel({ detail }: { detail: GoalDetail }) {
  const summary = detail.summary
  const sparse = summary.checkin_count < 2
  const progressWidth = Math.min(100, summary.completion_percent)
  return (
    <>
      <section className="panel progress-panel" aria-labelledby="progress-title">
        <div className="panel-head">
          <div>
            <span className="eyebrow">Self-reported progress</span>
            <h2 id="progress-title">This week so far</h2>
          </div>
          <Pill tone={trendTone(summary.trend)}>{trendLabel(summary.trend)}</Pill>
        </div>

        <div className="progress-bar-wrap">
          <div
            className="progress-bar"
            role="img"
            aria-label={`${summary.sessions_logged} of ${summary.planned_sessions} sessions logged`}
          >
            <span style={{ width: `${progressWidth}%` }} />
          </div>
          <div className="progress-caption">
            <strong>
              {summary.sessions_logged} of {summary.planned_sessions} sessions
            </strong>
            <span>{formatPercent(summary.completion_percent)} of the planned sessions</span>
          </div>
        </div>

        <div className="progress-stats">
          <div>
            <Clock3 size={15} aria-hidden="true" />
            <span>Minutes logged</span>
            <strong>
              {formatMinutes(summary.minutes_logged)} /{' '}
              {formatMinutes(summary.planned_minutes)}
            </strong>
          </div>
          <div>
            <ListChecks size={15} aria-hidden="true" />
            <span>Check-ins</span>
            <strong>{summary.checkin_count}</strong>
          </div>
          <div>
            <Target size={15} aria-hidden="true" />
            <span>Expected by today</span>
            <strong>{summary.expected_sessions_by_today} sessions</strong>
          </div>
          <div>
            <BarChart3 size={15} aria-hidden="true" />
            <span>Confidence</span>
            <strong>{formatConfidence(summary.latest_confidence)}</strong>
          </div>
        </div>

        {sparse ? (
          <div className="data-caveat">
            <Info size={16} aria-hidden="true" />
            <div>
              <strong>
                {summary.checkin_count === 0
                  ? 'No check-ins yet'
                  : 'One check-in is not a trend'}
              </strong>
              <p>
                Study Lantern withholds pace and confidence trends until at least
                two check-ins exist. This avoids pretending to know more than the
                data supports.
              </p>
            </div>
          </div>
        ) : null}

        <ul className="observation-list">
          {summary.observations.map((observation) => (
            <li key={observation}>{observation}</li>
          ))}
        </ul>
        <p className="fine-print">{summary.disclaimer}</p>
      </section>

      <section className="panel next-action-panel" aria-labelledby="next-action-title">
        <div className="next-action-icon" aria-hidden="true">
          <Lightbulb size={22} />
        </div>
        <div>
          <span className="eyebrow">Next action</span>
          <h2 id="next-action-title">{detail.next_action.action}</h2>
          <p>{detail.next_action.rationale}</p>
          <div className="next-action-meta">
            <Pill tone="info">Rule: {detail.next_action.rule_id}</Pill>
            {detail.next_action.minutes > 0 ? (
              <Pill tone="neutral">
                {formatMinutes(detail.next_action.minutes)}
              </Pill>
            ) : null}
            <span>{detail.next_action.disclaimer}</span>
          </div>
        </div>
        <ArrowRight size={18} className="next-action-arrow" aria-hidden="true" />
      </section>

      <section className="panel" aria-labelledby="prompts-title">
        <div className="panel-head">
          <div>
            <span className="eyebrow">Reflective prompts</span>
            <h2 id="prompts-title">Questions for the rest of the week</h2>
          </div>
          <Sparkles size={18} className="rail-icon" aria-hidden="true" />
        </div>
        <div className="prompt-list">
          {detail.prompts.map((prompt) => (
            <article key={prompt.prompt_id} className="prompt-card">
              <Pill tone="neutral">{phaseLabel(prompt.phase)}</Pill>
              <p>{prompt.text}</p>
              <span>{prompt.rationale}</span>
            </article>
          ))}
        </div>
        <p className="fine-print">
          <ShieldCheck size={13} aria-hidden="true" /> Prompts are selected from a
          reviewed bank using the focus area and barriers you reported.
        </p>
      </section>
    </>
  )
}

export function DataGuardrail() {
  return (
    <section className="guardrail-note guardrail-large">
      <AlertTriangle size={18} aria-hidden="true" />
      <div>
        <strong>What this summary can and cannot tell you</strong>
        <p>
          It can show what you logged. It cannot measure ability, effort,
          intelligence or your likely result. Two check-ins are treated as a
          pattern only because they are more than one; they are still a very small
          sample.
        </p>
      </div>
      <CheckCircle2 size={16} aria-hidden="true" />
    </section>
  )
}

