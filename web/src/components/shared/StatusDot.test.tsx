import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StatusDot } from './StatusDot'

describe('StatusDot', () => {
  it.each([
    ['not_started', '·'],
    ['working', '●'],
    ['idle', '○'],
    ['waiting_for_human', '!'],
    ['done', '✓'],
    ['exited', '×'],
  ] as const)('renders the glyph for %s', (state, glyph) => {
    render(<StatusDot state={state} />)
    const dot = screen.getByLabelText(`status: ${state}`)
    expect(dot).toHaveTextContent(glyph)
    expect(dot).toHaveClass(`status-dot--${state}`)
  })
})
