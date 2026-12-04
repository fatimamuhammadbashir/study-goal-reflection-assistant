import { describe, expect, it } from 'vitest'
import {
  formatConfidence,
  formatMinutes,
  mondayFor,
  phaseLabel,
  trendLabel,
  trendTone,
  weekLabel,
} from './utils'

describe('Study Lantern formatting', () => {
  it('formats minutes and confidence without implying ability', () => {
    expect(formatMinutes(25)).toBe('25 min')
    expect(formatMinutes(90)).toBe('1h 30m')
    expect(formatMinutes(120)).toBe('2h')
    expect(formatConfidence(3)).toBe('3/5')
    expect(formatConfidence(null)).toBe('Not recorded')
  })

  it('labels each progress trend and safety tone', () => {
    expect(trendLabel('not_enough_data')).toBe('No check-ins yet')
    expect(trendLabel('single_checkin')).toBe('One check-in')
    expect(trendLabel('behind')).toBe('Behind pace')
    expect(trendTone('complete')).toBe('success')
    expect(trendTone('single_checkin')).toBe('info')
    expect(trendTone('behind')).toBe('danger')
  })

  it('labels prompt phases', () => {
    expect(phaseLabel('plan')).toBe('Planning')
    expect(phaseLabel('checkin')).toBe('Check-in')
    expect(phaseLabel('reflect')).toBe('End of week')
  })

  it('calculates the Monday for the current week', () => {
    expect(mondayFor(new Date(2026, 11, 4))).toBe('2026-11-30')
    expect(mondayFor(new Date(2026, 11, 7))).toBe('2026-12-07')
    expect(weekLabel('2026-11-30')).toContain('Nov')
  })
})
