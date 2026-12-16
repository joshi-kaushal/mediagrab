import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '#/components/ui/card'
import { Button } from '#/components/ui/button'
import { type DownloadRequest, type MediaSource } from '#/lib/api'
import { PLATFORM_META } from '#/lib/constants'
import { cn } from '#/lib/utils'
import { Download, Info, Music, Video } from 'lucide-react'

interface DownloadOptionsProps {
  onDownload: (request: DownloadRequest) => void
  isDownloading: boolean
  url: string
  source?: MediaSource
}

const AUDIO_FORMATS: Array<{
  value: 'mp3' | 'm4a' | 'flac'
  label: string
  hint: string
}> = [
  { value: 'mp3', label: 'MP3', hint: 'Universal' },
  { value: 'm4a', label: 'M4A', hint: 'AAC · Compact' },
  { value: 'flac', label: 'FLAC', hint: 'Lossless' },
]

const VIDEO_QUALITIES: Array<{
  value: 'best' | '1080' | '720' | '480'
  label: string
}> = [
  { value: 'best', label: 'Best' },
  { value: '1080', label: '1080p' },
  { value: '720', label: '720p' },
  { value: '480', label: '480p' },
]

export function DownloadOptions({
  onDownload,
  isDownloading,
  url,
  source,
}: DownloadOptionsProps) {
  const audioOnlySource = source ? PLATFORM_META[source].audioOnly : false

  const [mode, setMode] = useState<'audio' | 'video'>('audio')
  const [format, setFormat] = useState<'mp3' | 'flac' | 'm4a' | 'mp4'>('mp3')
  const [quality, setQuality] = useState<'best' | '1080' | '720' | '480'>('best')

  useEffect(() => {
    if (audioOnlySource && mode === 'video') {
      setMode('audio')
      setFormat('mp3')
      setQuality('best')
    }
  }, [audioOnlySource, mode])

  const selectMode = (nextMode: 'audio' | 'video') => {
    if (nextMode === 'video' && audioOnlySource) return
    setMode(nextMode)
    if (nextMode === 'audio') {
      setFormat((prev) => (prev === 'mp4' ? 'mp3' : prev))
      setQuality('best')
    } else {
      setFormat('mp4')
    }
  }

  const handleDownload = () => {
    onDownload({
      url,
      mode,
      format,
      quality,
    })
  }

  return (
    <Card className="w-full border-border/90 bg-card/95 shadow-sm">
      <CardHeader className="pb-4">
        <CardTitle className="font-display text-lg">Download Options</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Audio / Video Mode */}
        <div className="space-y-2.5">
          <span
            id="mode-group-label"
            className="block text-sm font-medium text-foreground"
          >
            Media Type
          </span>
          <div
            role="radiogroup"
            aria-labelledby="mode-group-label"
            className="grid grid-cols-2 gap-2.5"
          >
            <button
              type="button"
              role="radio"
              aria-checked={mode === 'audio'}
              onClick={() => selectMode('audio')}
              className={cn(
                'flex items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm font-semibold transition',
                mode === 'audio'
                  ? 'border-primary bg-primary text-primary-foreground shadow-xs'
                  : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent',
              )}
            >
              <Music className="h-4 w-4" aria-hidden="true" />
              <span>Audio Only</span>
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={mode === 'video'}
              disabled={audioOnlySource}
              onClick={() => selectMode('video')}
              className={cn(
                'flex items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm font-semibold transition',
                mode === 'video'
                  ? 'border-primary bg-primary text-primary-foreground shadow-xs'
                  : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent',
                audioOnlySource && 'cursor-not-allowed opacity-45 hover:border-border hover:bg-background',
              )}
            >
              <Video className="h-4 w-4" aria-hidden="true" />
              <span>Video (MP4)</span>
            </button>
          </div>
          {audioOnlySource && (
            <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <Info className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
              <span>
                {source === 'podcast'
                  ? 'Podcast RSS feeds download as original MP3 episodes.'
                  : 'Spotify links are audio-only.'}
              </span>
            </p>
          )}
        </div>

        {/* Format Selection */}
        {mode === 'audio' ? (
          <div className="space-y-2.5">
            <span
              id="format-group-label"
              className="block text-sm font-medium text-foreground"
            >
              Audio Format
            </span>
            <div
              role="radiogroup"
              aria-labelledby="format-group-label"
              className="grid grid-cols-3 gap-2.5"
            >
              {AUDIO_FORMATS.map((opt) => {
                const selected = format === opt.value
                return (
                  <button
                    key={opt.value}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    onClick={() => setFormat(opt.value)}
                    className={cn(
                      'flex flex-col items-start rounded-xl border px-3.5 py-2.5 text-left transition',
                      selected
                        ? 'border-primary bg-primary/10 text-foreground ring-1 ring-primary'
                        : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent/60',
                    )}
                  >
                    <span className="font-mono text-sm font-semibold">
                      {opt.label}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {opt.hint}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        ) : (
          <div className="space-y-2.5">
            <span
              id="quality-group-label"
              className="block text-sm font-medium text-foreground"
            >
              Video Quality (MP4)
            </span>
            <div
              role="radiogroup"
              aria-labelledby="quality-group-label"
              className="grid grid-cols-2 gap-2.5 sm:grid-cols-4"
            >
              {VIDEO_QUALITIES.map((opt) => {
                const selected = quality === opt.value
                return (
                  <button
                    key={opt.value}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    onClick={() => setQuality(opt.value)}
                    className={cn(
                      'rounded-xl border px-3.5 py-2.5 text-center font-mono text-sm font-semibold transition',
                      selected
                        ? 'border-primary bg-primary/10 text-foreground ring-1 ring-primary'
                        : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent/60',
                    )}
                  >
                    {opt.label}
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Start Download */}
        <Button
          type="button"
          onClick={handleDownload}
          disabled={isDownloading}
          className="h-12 w-full rounded-xl text-base font-semibold shadow-sm"
          size="lg"
        >
          <Download className="h-4.5 w-4.5" aria-hidden="true" />
          <span>{isDownloading ? 'Starting Download...' : 'Start Download'}</span>
        </Button>
      </CardContent>
    </Card>
  )
}
