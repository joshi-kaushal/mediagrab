import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '#/components/ui/card'
import { Button } from '#/components/ui/button'
import { DEFAULT_MAX_PLAYLIST_TRACKS } from '#/lib/constants'
import type {
  DownloadFormat,
  DownloadMode,
  DownloadRequest,
  MediaInfo,
} from '#/lib/api'
import { cn } from '#/lib/utils'
import { AlertTriangle, Download, FileText, Images, Info, Music, Video } from 'lucide-react'

interface DownloadOptionsProps {
  onDownload: (request: DownloadRequest) => void
  isDownloading: boolean
  url: string
  media: MediaInfo
  maxPlaylistTracks?: number
}

const AUDIO_FORMATS: Array<{
  value: 'mp3' | 'm4a' | 'flac'
  label: string
  hint: string
}> = [
  { value: 'mp3', label: 'MP3', hint: 'Universal' },
  { value: 'm4a', label: 'M4A', hint: 'AAC · Compact' },
  { value: 'flac', label: 'FLAC', hint: 'Uncompressed' },
]

function isLossyAudioSource(source: string, rawUrl: string): boolean {
  if (source === 'bandcamp') return false
  if (source === 'direct') {
    try {
      const pathname = new URL(rawUrl).pathname
      return !/\.(flac|wav|aif|aiff|alac)$/i.test(pathname)
    } catch {
      return true
    }
  }
  return true
}

const ARTICLE_FORMATS: Array<{
  value: 'md' | 'html' | 'txt'
  label: string
  hint: string
}> = [
  { value: 'md', label: 'Markdown', hint: '.md + Frontmatter' },
  { value: 'html', label: 'Readable HTML', hint: 'Styled Page' },
  { value: 'txt', label: 'Plain Text', hint: 'Clean .txt' },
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

function getDefaultMode(media: MediaInfo): DownloadMode {
  if (media.available_modes.includes('audio') && media.media_kind === 'audio') {
    return 'audio'
  }
  if (media.available_modes.includes('video')) return 'video'
  return media.available_modes[0] || 'audio'
}

function getDefaultFormat(mode: DownloadMode): DownloadFormat {
  switch (mode) {
    case 'audio':
      return 'mp3'
    case 'video':
      return 'mp4'
    case 'article':
      return 'md'
    case 'gallery':
    case 'file':
      return 'original'
  }
}

export function DownloadOptions({
  onDownload,
  isDownloading,
  url,
  media,
  maxPlaylistTracks = DEFAULT_MAX_PLAYLIST_TRACKS,
}: DownloadOptionsProps) {
  const [mode, setMode] = useState<DownloadMode>(() => getDefaultMode(media))
  const [format, setFormat] = useState<DownloadFormat>(() =>
    getDefaultFormat(getDefaultMode(media)),
  )
  const [quality, setQuality] = useState<'best' | '1080' | '720' | '480'>('best')
  const [showFlacConfirm, setShowFlacConfirm] = useState(false)

  useEffect(() => {
    const nextMode = getDefaultMode(media)
    setMode(nextMode)
    setFormat(getDefaultFormat(nextMode))
    setQuality('best')
    setShowFlacConfirm(false)
  }, [media])

  const selectMode = (nextMode: DownloadMode) => {
    if (!media.available_modes.includes(nextMode)) return
    setMode(nextMode)
    setFormat(getDefaultFormat(nextMode))
    setShowFlacConfirm(false)
    if (nextMode !== 'video') {
      setQuality('best')
    }
  }

  const startWithFormat = (chosenFormat: DownloadFormat) => {
    setShowFlacConfirm(false)
    onDownload({
      url,
      mode,
      format: chosenFormat,
      quality,
    })
  }

  const handleDownload = () => {
    if (
      mode === 'audio' &&
      format === 'flac' &&
      isLossyAudioSource(media.source, url)
    ) {
      setShowFlacConfirm(true)
      return
    }
    startWithFormat(format)
  }

  const showPlaylistCapNotice =
    media.is_playlist &&
    media.media_kind !== 'gallery' &&
    typeof media.track_count === 'number' &&
    media.track_count > maxPlaylistTracks

  const isAudioVideo =
    media.available_modes.includes('audio') ||
    media.available_modes.includes('video')
  const supportsVideo = media.available_modes.includes('video')

  return (
    <Card className="w-full border-border/90 bg-card/95 shadow-sm">
      <CardHeader className="pb-4">
        <CardTitle className="font-display text-lg">Download Options</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {isAudioVideo && (
          <>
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
                className="grid grid-cols-2 gap-2 sm:gap-2.5"
              >
                <button
                  type="button"
                  role="radio"
                  aria-checked={mode === 'audio'}
                  onClick={() => selectMode('audio')}
                  className={cn(
                    'flex min-h-11 items-center justify-center gap-1.5 rounded-xl border px-2.5 py-2.5 text-xs font-semibold transition sm:gap-2 sm:px-4 sm:py-3 sm:text-sm',
                    mode === 'audio'
                      ? 'border-primary bg-primary text-primary-foreground shadow-xs'
                      : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent',
                  )}
                >
                  <Music className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>Audio Only</span>
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={mode === 'video'}
                  disabled={!supportsVideo}
                  onClick={() => selectMode('video')}
                  className={cn(
                    'flex min-h-11 items-center justify-center gap-1.5 rounded-xl border px-2.5 py-2.5 text-xs font-semibold transition sm:gap-2 sm:px-4 sm:py-3 sm:text-sm',
                    mode === 'video'
                      ? 'border-primary bg-primary text-primary-foreground shadow-xs'
                      : 'border-border bg-background text-foreground hover:border-primary/40 hover:bg-accent',
                    !supportsVideo &&
                      'cursor-not-allowed opacity-45 hover:border-border hover:bg-background',
                  )}
                >
                  <Video className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>Video (MP4)</span>
                </button>
              </div>
              {!supportsVideo && (
                <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Info className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                  <span>
                    {media.source === 'podcast'
                      ? 'Podcast RSS feeds download as original MP3 episodes.'
                      : 'This source provides audio only.'}
                  </span>
                </p>
              )}
            </div>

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
                  className="grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-2.5"
                >
                  {AUDIO_FORMATS.map((opt) => {
                    const selected = format === opt.value
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        role="radio"
                        aria-checked={selected}
                        onClick={() => {
                          setFormat(opt.value)
                          if (opt.value !== 'flac') {
                            setShowFlacConfirm(false)
                          }
                        }}
                        className={cn(
                          'flex min-h-11 flex-row items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-left transition sm:flex-col sm:items-start sm:justify-start sm:gap-0.5',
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
                          'min-h-11 rounded-xl border px-3.5 py-2.5 text-center font-mono text-sm font-semibold transition',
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
          </>
        )}

        {mode === 'gallery' && (
          <div className="flex items-start gap-3 rounded-xl border border-primary/25 bg-primary/8 p-4 text-sm">
            <Images className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
            <div>
              <p className="font-semibold text-foreground">
                Original Resolution {media.is_playlist ? 'Gallery ZIP' : 'Media'}
              </p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                {media.track_count && media.track_count > 1
                  ? `Downloads all ${media.track_count} items and streams them as a single ZIP archive.`
                  : 'Downloads the full-resolution image or media file directly.'}
              </p>
            </div>
          </div>
        )}

        {mode === 'article' && (
          <div className="space-y-2.5">
            <span
              id="article-format-label"
              className="flex items-center gap-1.5 text-sm font-medium text-foreground"
            >
              <FileText className="h-4 w-4 text-primary" aria-hidden="true" />
              <span>Article Export Format</span>
            </span>
            <div
              role="radiogroup"
              aria-labelledby="article-format-label"
              className="grid grid-cols-1 gap-2 sm:grid-cols-3 sm:gap-2.5"
            >
              {ARTICLE_FORMATS.map((opt) => {
                const selected = format === opt.value
                return (
                  <button
                    key={opt.value}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    onClick={() => setFormat(opt.value)}
                    className={cn(
                      'flex min-h-11 flex-row items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-left transition sm:flex-col sm:items-start sm:justify-start sm:gap-0.5',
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
        )}

        {mode === 'file' && (
          <div className="flex items-start gap-3 rounded-xl border border-primary/25 bg-primary/8 p-4 text-sm">
            <Download className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
            <div>
              <p className="font-semibold text-foreground">Direct File Transfer</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Streams the original file cleanly through MediaGrab to your browser.
              </p>
            </div>
          </div>
        )}

        {showPlaylistCapNotice && (
          <div className="flex items-start gap-2.5 rounded-xl border border-border/80 bg-muted/60 p-3.5 text-xs text-muted-foreground">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
            <span>
              Playlists are capped at {maxPlaylistTracks} tracks per download
              (first {maxPlaylistTracks} of {media.track_count} items will be
              included).
            </span>
          </div>
        )}

        {showFlacConfirm ? (
          <div
            role="alertdialog"
            aria-labelledby="flac-confirm-title"
            aria-describedby="flac-confirm-desc"
            className="space-y-3 rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-sm"
          >
            <div className="flex items-start gap-2.5">
              <AlertTriangle
                className="mt-0.5 h-4.5 w-4.5 shrink-0 text-amber-600 dark:text-amber-400"
                aria-hidden="true"
              />
              <div className="space-y-1">
                <p
                  id="flac-confirm-title"
                  className="font-display font-semibold text-foreground"
                >
                  Source audio is compressed
                </p>
                <p
                  id="flac-confirm-desc"
                  className="text-xs leading-relaxed text-muted-foreground sm:text-sm"
                >
                  True lossless quality only occurs when the source site itself
                  provides lossless audio. {media.source_label || media.source}{' '}
                  streams compressed audio under the hood, so converting to FLAC
                  produces a larger file without restoring lost detail.
                </p>
              </div>
            </div>

            <div className="flex flex-col gap-2 pt-1 sm:flex-row sm:flex-wrap">
              <Button
                type="button"
                onClick={() => {
                  setFormat('mp3')
                  startWithFormat('mp3')
                }}
                disabled={isDownloading}
                className="min-h-11 w-full rounded-xl font-semibold sm:w-auto sm:flex-1"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                <span>Download MP3</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => startWithFormat('flac')}
                disabled={isDownloading}
                className="min-h-11 w-full rounded-xl font-semibold sm:w-auto"
              >
                <span>Download FLAC anyway</span>
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => setShowFlacConfirm(false)}
                disabled={isDownloading}
                className="min-h-11 w-full rounded-xl font-medium sm:w-auto"
              >
                <span>Cancel</span>
              </Button>
            </div>
          </div>
        ) : (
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
        )}
      </CardContent>
    </Card>
  )
}
