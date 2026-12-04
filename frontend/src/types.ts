export interface ApiErrorShape {
  error: {
    type: string
    message: string
    field?: string
    details?: unknown
  }
}

export interface HealthResponse {
  status: string
  service: string
  app: string
  version: string
  goal_count: number
  active_goals: number
  completed_goals: number
  checkin_count: number
}

export interface FocusArea {
  id: string
  name: string
  description: string
  default_action: string
  strategies: string[]
}

export interface SampleJournal {
  id: string
  title: string
  text: string
  available_minutes: number
  session_minutes: number
  confidence: number
  motivation: string
}

export interface Meta {
  service: string
  app: string
  version: string
  schema_version: string
  input: {
    min_journal_characters: number
    max_journal_characters: number
    max_title_characters: number
    max_outcome_characters: number
    max_note_characters: number
    max_checkins: number
  }
  planning: {
    min_available_minutes: number
    max_available_minutes: number
    default_available_minutes: number
    min_session_minutes: number
    max_session_minutes: number
    session_minute_options: number[]
    max_sessions: number
    max_prompts: number
    confidence_caps: Record<string, number>
  }
  focus_areas: FocusArea[]
  samples: SampleJournal[]
  prompt_count: number
  counts: {
    goals: number
    active_goals: number
    completed_goals: number
    checkins: number
  }
  guardrails: {
    ability_inference: boolean
    raw_journal_stored: boolean
    checkins_are_self_reported: boolean
    trend_requires_two_checkins: boolean
  }
}

export interface FocusScore {
  focus_area_id: string
  focus_area_name: string
  score: number
  matched_phrases: string[]
  matched_keywords: string[]
}

export interface BarrierCue {
  id: string
  name: string
  matched_phrases: string[]
  matched_keywords: string[]
}

export interface JournalCue {
  focus_area_id: string | null
  focus_area_name: string | null
  focus_confidence: 'clear' | 'tentative' | 'ambiguous' | 'none'
  focus_scores: FocusScore[]
  barriers: BarrierCue[]
  signals: string[]
  characters: number
  note: string
}

export interface ReflectivePrompt {
  prompt_id: string
  phase: 'plan' | 'checkin' | 'reflect'
  focus_area_id: string | null
  text: string
  rationale: string
  match_reasons: string[]
}

export interface ProposalGoal {
  title: string
  focus_area_id: string
  focus_area_name: string
  focus_source: 'journal_cue' | 'user_selected'
  focus_confidence: string
  outcome: string
  motivation: string
  success_criteria: string[]
  planned_sessions: number
  session_minutes: number
  planned_minutes: number
  available_minutes: number
  confidence: number
  week_start: string
  status: string
}

export interface ProposalPlanning {
  capacity_sessions: number
  confidence_cap_sessions: number
  buffer_sessions: number
  buffer_minutes: number
  assumptions: string[]
}

export interface Proposal {
  proposal_id: string
  created_at: string
  week_start: string
  goal: ProposalGoal
  journal: JournalCue
  planning: ProposalPlanning
  prompts: ReflectivePrompt[]
  requires_confirmation: boolean
  disclaimer: string
}

export interface CheckIn {
  checkin_id: string
  session_date: string
  minutes: number
  sessions: number
  confidence_after: number
  completed: boolean
  note: string
  created_at: string
}

export interface SavedGoal {
  schema_version: string
  goal_id: string
  created_at: string
  updated_at: string
  status: 'active' | 'completed'
  completed_at?: string
  week_start: string
  focus_area_id: string
  focus_area_name: string
  focus_source: string
  title: string
  outcome: string
  motivation: string
  planned_sessions: number
  session_minutes: number
  planned_minutes: number
  available_minutes: number
  confidence: number
  success_criteria: string[]
  assumptions: string[]
  journal: {
    characters: number
    focus_confidence: string
    focus_scores: FocusScore[]
    barriers: BarrierCue[]
    signal_count: number
    note: string
  }
  checkins: CheckIn[]
}

export type Trend =
  | 'complete'
  | 'not_enough_data'
  | 'single_checkin'
  | 'ahead'
  | 'on_track'
  | 'slightly_behind'
  | 'behind'

export interface ProgressSummary {
  goal_id: string
  week_start: string
  status: string
  checkin_count: number
  sessions_logged: number
  minutes_logged: number
  planned_sessions: number
  planned_minutes: number
  sessions_remaining: number
  completion_percent: number
  days_elapsed: number
  days_remaining: number
  expected_sessions_by_today: number
  latest_confidence: number | null
  average_confidence: number | null
  confidence_change: number | null
  data_status: 'none' | 'single_checkin' | 'enough_for_pattern'
  trend: Trend
  observations: string[]
  ability_inference: boolean
  disclaimer: string
}

export interface NextAction {
  rule_id: string
  action: string
  rationale: string
  minutes: number
  based_on: Record<string, number>
  disclaimer: string
}

export interface GoalDetail {
  goal: SavedGoal
  summary: ProgressSummary
  next_action: NextAction
  prompts: ReflectivePrompt[]
}

export interface GoalListItem {
  goal_id: string
  title: string
  focus_area_id: string
  focus_area_name: string
  week_start: string
  status: 'active' | 'completed'
  planned_sessions: number
  session_minutes: number
  planned_minutes: number
  checkin_count: number
  sessions_logged: number
  minutes_logged: number
  completion_percent: number
  trend: Trend
  created_at: string
  updated_at: string
}

export interface GoalsResponse {
  count: number
  total: number
  limit: number
  goals: GoalListItem[]
}

export interface ProposePayload {
  journal_text: string
  available_minutes: number
  session_minutes: number
  confidence: number
  week_start: string
  focus_area_id?: string
  title?: string
  motivation?: string
}

export interface ConfirmPayload extends ProposePayload {
  title: string
  outcome: string
  planned_sessions: number
}

export interface CheckInPayload {
  session_date?: string
  minutes: number
  sessions: number
  confidence_after: number
  completed?: boolean
  note?: string
}
