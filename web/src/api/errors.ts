// The one error type the api layer throws. Callers can branch on `status`
// without string-matching messages, which is how callers tell "not logged
// in" (401) apart from "daemon is down" (network failure).
export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}
