import { render } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { TerminalPane } from './TerminalPane'

// The seam: a fake Terminal with exactly the methods we use, so the unit
// tests never need a real canvas. vi.hoisted lifts the fakes above the
// hoisted vi.mock factories.
const h = vi.hoisted(() => {
  const calls = {
    open: vi.fn(),
    write: vi.fn(),
    dispose: vi.fn(),
    loadAddon: vi.fn(),
    fit: vi.fn(),
  }
  class FakeTerminal {
    options: Record<string, unknown> = {}
    unicode: { activeVersion: string } | undefined = { activeVersion: '6' }
    open = calls.open
    write = calls.write
    dispose = calls.dispose
    loadAddon = calls.loadAddon
  }
  class FakeFitAddon {
    fit = calls.fit
  }
  class FakeUnicode11Addon {}
  return { calls, FakeTerminal, FakeFitAddon, FakeUnicode11Addon }
})

vi.mock('@xterm/xterm', () => ({ Terminal: h.FakeTerminal }))
vi.mock('@xterm/addon-fit', () => ({ FitAddon: h.FakeFitAddon }))
vi.mock('@xterm/addon-unicode11', () => ({ Unicode11Addon: h.FakeUnicode11Addon }))

beforeEach(() => {
  h.calls.open.mockClear()
  h.calls.write.mockClear()
  h.calls.dispose.mockClear()
  h.calls.loadAddon.mockClear()
  h.calls.fit.mockClear()
  // jsdom has no ResizeObserver; the component only needs observe/disconnect.
  globalThis.ResizeObserver = class {
    observe = vi.fn()
    unobserve = vi.fn()
    disconnect = vi.fn()
  }
})

describe('TerminalPane', () => {
  it('mounts a terminal into a host and writes the greeting', () => {
    // A JS expression, not a string attribute: JSX attribute strings do not
    // process \n escapes, so "hello term\n" would arrive as literal backslash-n.
    render(<TerminalPane greeting={'hello term\n'} />)
    expect(h.calls.open).toHaveBeenCalledOnce()
    expect(h.calls.write).toHaveBeenCalledWith('hello term\n')
  })

  it('loads the fit and unicode addons and fits to the host', () => {
    render(<TerminalPane />)
    expect(h.calls.loadAddon).toHaveBeenCalledTimes(2)
    expect(h.calls.fit).toHaveBeenCalled()
  })

  it('disposes the terminal on unmount', () => {
    const { unmount } = render(<TerminalPane />)
    unmount()
    expect(h.calls.dispose).toHaveBeenCalledOnce()
  })
})
