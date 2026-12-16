import { Card, CardContent, CardHeader, CardTitle } from '#/components/ui/card'
import { Button } from '#/components/ui/button'
import { Progress } from '#/components/ui/progress'
import { type JobStatus } from '#/lib/api'
import { CheckCircle, Download, Loader2, X, XCircle } from 'lucide-react'

interface ProgressCardProps {
  status: JobStatus
  onCancel: () => void
  onReset: () => void
}

export function ProgressCard({ status, onCancel, onReset }: ProgressCardProps) {
  const isActive =
    status.status === 'queued' ||
    status.status === 'downloading' ||
    status.status === 'processing' ||
    status.status === 'zipping'

  const getStatusIcon = () => {
    switch (status.status) {
      case 'queued':
        return <Loader2 className="h-5 w-5 animate-spin text-primary" aria-hidden="true" />
      case 'downloading':
      case 'processing':
      case 'zipping':
        return <Download className="h-5 w-5 text-primary" aria-hidden="true" />
      case 'done':
        return (
          <CheckCircle
            className="h-5 w-5 text-emerald-600 dark:text-emerald-400"
            aria-hidden="true"
          />
        )
      case 'error':
        return <XCircle className="h-5 w-5 text-destructive" aria-hidden="true" />
    }
  }

  const getStatusText = () => {
    switch (status.status) {
      case 'queued':
        return 'Queued...'
      case 'downloading':
        return 'Downloading media...'
      case 'processing':
        return 'Converting & tagging...'
      case 'zipping':
        return 'Packaging archive...'
      case 'done':
        return 'Download ready!'
      case 'error':
        return 'Download failed'
    }
  }

  return (
    <Card
      className="w-full border-border/90 bg-card/95 shadow-sm"
      aria-live="polite"
    >
      <CardHeader className="px-4 pb-3 sm:px-6">
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2.5">
            {getStatusIcon()}
            <CardTitle className="truncate font-display text-base sm:text-lg">
              {getStatusText()}
            </CardTitle>
          </div>
          {isActive && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="h-9 w-9 shrink-0"
              onClick={onCancel}
              aria-label="Cancel download"
              title="Cancel download"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </Button>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-4 px-4 sm:px-6">
        {/* Progress Bar */}
        {status.status !== 'done' && status.status !== 'error' && (
          <div className="space-y-2">
            <Progress
              value={status.progress}
              aria-label={`Download progress: ${Math.round(status.progress)}%`}
            />
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-xs text-muted-foreground tabular-nums">
              <span className="font-semibold text-foreground">
                {Math.round(status.progress)}%
              </span>
              <div className="flex items-center gap-3">
                {status.speed && <span>{status.speed}</span>}
                {status.eta && <span>ETA {status.eta}</span>}
              </div>
            </div>
          </div>
        )}

        {/* Current Track */}
        {status.current_track && (
          <div className="flex min-w-0 flex-wrap items-center gap-1.5 text-sm text-muted-foreground">
            <span className="shrink-0 font-medium text-foreground">Track:</span>
            <span className="min-w-0 break-words">{status.current_track}</span>
            {status.is_playlist && status.total_tracks > 0 && (
              <span className="font-mono text-xs tabular-nums">
                ({status.completed_tracks}/{status.total_tracks})
              </span>
            )}
          </div>
        )}

        {/* Error Message */}
        {status.status === 'error' && status.error && (
          <div
            role="alert"
            className="break-words rounded-xl border border-destructive/30 bg-destructive/10 p-3.5 text-sm text-destructive"
          >
            {status.error}
          </div>
        )}

        {/* Completed/Failed Actions */}
        {(status.status === 'done' || status.status === 'error') && (
          <div className="space-y-3">
            {status.status === 'done' && status.filename && (
              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 text-sm text-emerald-800 dark:text-emerald-300">
                <p className="font-semibold">
                  Saved: <span className="font-mono break-all">{status.filename}</span>
                </p>
                <p className="mt-1 text-xs opacity-90">
                  Your browser download started automatically; temporary server files
                  are removed right after transfer.
                </p>
              </div>
            )}
            <Button
              type="button"
              onClick={onReset}
              className="h-11 w-full rounded-xl font-semibold"
            >
              Download Another
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
