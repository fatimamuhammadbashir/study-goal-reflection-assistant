import { Link } from 'react-router-dom'
import {
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  Clock3,
  Target,
} from 'lucide-react'
import type { GoalListItem } from '../types'
import {
  formatDate,
  formatMinutes,
  formatPercent,
  pluralise,
  trendLabel,
  trendTone,
  weekLabel,
} from '../utils'
import { Pill } from './Pill'

export function GoalCard({ goal }: { goal: GoalListItem }) {
  return (
    <Link
      to={`/goals/${encodeURIComponent(goal.goal_id)}`}
      className="deck-card goal-card"
    >
      <div className="deck-card-head">
        <Pill tone={trendTone(goal.trend)}>{trendLabel(goal.trend)}</Pill>
        {goal.status === 'completed' ? (
          <Pill tone="success">
            <CheckCircle2 size={12} aria-hidden="true" /> Completed
          </Pill>
        ) : (
          <Pill tone="neutral">Active</Pill>
        )}
      </div>
      <h2>{goal.title}</h2>
      <p className="deck-source">
        <Target size={14} aria-hidden="true" /> {goal.focus_area_name}
      </p>
      <div className="deck-meta">
        <span>
          <CalendarDays size={13} aria-hidden="true" />
          {weekLabel(goal.week_start)}
        </span>
        <span>
          <Clock3 size={13} aria-hidden="true" />
          {formatMinutes(goal.planned_minutes)}
        </span>
      </div>
      <div className="goal-card-progress">
        <div className="progress-bar" aria-hidden="true">
          <span style={{ width: `${Math.min(100, goal.completion_percent)}%` }} />
        </div>
        <div>
          <span>
            {goal.sessions_logged}/{goal.planned_sessions} sessions
          </span>
          <span>{formatPercent(goal.completion_percent)}</span>
        </div>
      </div>
      <div className="deck-card-foot">
        <span className="review-counts">
          {pluralise(goal.checkin_count, 'check-in')} · latest{' '}
          {formatDate(goal.updated_at)}
        </span>
        <span className="open-deck">
          Open goal <ArrowRight size={14} aria-hidden="true" />
        </span>
      </div>
    </Link>
  )
}
