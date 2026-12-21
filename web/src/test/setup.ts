// Runs once before every test file: extends vitest's expect with the
// Testing Library matchers (toBeInTheDocument, toBeDisabled, ...) and
// registers DOM cleanup after every test. The cleanup must be explicit
// because vitest globals are off — without it, every render() leaks into
// the next test and queries find "multiple elements".
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

afterEach(() => {
  cleanup()
})
