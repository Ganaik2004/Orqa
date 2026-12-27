// The one error type the api layer throws. Callers can branch on `status`
// without string-matching messages, which is how callers tell "not logged
// in" (401) apart from "daemon is down" (network failure).
export class ApiError extends Error {
  status: number
  // The daemon's own explanation, when it gave one ({"detail": "..."}).
  // Callers show this to the user instead of inventing a vague message.
  detail: string | null

  constructor(message: string, status: number, detail: string | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}
