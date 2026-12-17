const rawApiUrl =
  import.meta.env.VITE_API_URL ??
  (import.meta.env.DEV ? 'http://localhost:8000' : '')
const API_URL = rawApiUrl.replace(/\/+$/, '')

export type MediaSource = string
export type MediaKind = 'video' | 'audio' | 'gallery' | 'article' | 'file'
export type DownloadMode = 'audio' | 'video' | 'gallery' | 'article' | 'file'
export type DownloadFormat =
  | 'mp3'
  | 'flac'
  | 'm4a'
  | 'mp4'
  | 'original'
  | 'md'
  | 'html'
  | 'txt'

export interface MediaInfo {
  title: string
  thumbnail: string | null
  duration: string | null
  source: MediaSource
  source_label?: string | null
  media_kind: MediaKind
  available_modes: DownloadMode[]
  is_playlist: boolean
  track_count: number | null
  uploader?: string | null
  description?: string | null
}

export interface DownloadRequest {
  url: string
  mode: DownloadMode
  format: DownloadFormat
  quality: 'best' | '1080' | '720' | '480'
}

export interface JobStatus {
  job_id: string
  status: 'queued' | 'downloading' | 'processing' | 'zipping' | 'done' | 'error'
  progress: number
  speed: string
  eta: string
  current_track: string
  total_tracks: number
  completed_tracks: number
  filename: string | null
  is_playlist: boolean
  error: string | null
  source: string
}

export interface QuotaInfo {
  limit: number
  used: number
  remaining: number
  reset_in_seconds: number
  max_playlist_tracks: number
}

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  try {
    const data = await response.json()
    if (typeof data?.detail === 'string') {
      return new ApiError(data.detail, response.status)
    }
  } catch {
    // Ignore JSON parse errors and fall back to status text
  }
  return new ApiError(
    response.statusText || `Request failed (${response.status})`,
    response.status,
  )
}

export async function getQuota(): Promise<QuotaInfo> {
  const response = await fetch(`${API_URL}/api/quota`)
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
  return response.json()
}

export async function getMediaInfo(
  url: string,
  signal?: AbortSignal,
): Promise<MediaInfo> {
  const response = await fetch(`${API_URL}/api/info?url=${encodeURIComponent(url)}`, {
    signal,
  })
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
  return response.json()
}

export async function startDownload(
  request: DownloadRequest,
): Promise<{ job_id: string; quota?: QuotaInfo }> {
  const response = await fetch(`${API_URL}/api/download`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
  return response.json()
}

export async function getJobStatus(jobId: string): Promise<JobStatus> {
  const response = await fetch(`${API_URL}/api/status/${encodeURIComponent(jobId)}`)
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
  return response.json()
}

export async function cancelJob(jobId: string): Promise<void> {
  const response = await fetch(`${API_URL}/api/job/${encodeURIComponent(jobId)}`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
}

export function getJobEventsUrl(jobId: string): string {
  return `${API_URL}/api/events/${encodeURIComponent(jobId)}`
}

export function getFileUrl(jobId: string): string {
  return `${API_URL}/api/file/${encodeURIComponent(jobId)}`
}
