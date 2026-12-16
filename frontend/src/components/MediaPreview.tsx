import { useEffect, useState } from 'react'
import { type MediaInfo } from '#/lib/api'
import { getPlatformDisplay } from '#/lib/constants'
import { cn } from '#/lib/utils'
import {
  Clock,
  Disc3,
  FileText,
  Images,
  ListMusic,
  User,
} from 'lucide-react'
import { Card, CardContent } from './ui/card'

interface MediaPreviewProps {
  media: MediaInfo
}

export function MediaPreview({ media }: MediaPreviewProps) {
  const [imgFailed, setImgFailed] = useState(false)
  const platform = getPlatformDisplay(media.source, media.source_label)

  useEffect(() => {
    setImgFailed(false)
  }, [media.thumbnail])

  const countLabel =
    media.media_kind === 'gallery'
      ? `${media.track_count} ${media.track_count === 1 ? 'file' : 'files'}`
      : media.source === 'podcast'
        ? `${media.track_count} episodes`
        : `${media.track_count} items (ZIP)`

  return (
    <Card className="w-full overflow-hidden border-border/90 bg-card/95 shadow-sm">
      <CardContent className="p-4 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:gap-5">
          {/* Thumbnail */}
          <div className="shrink-0">
            {media.thumbnail && !imgFailed ? (
              <img
                key={media.thumbnail}
                src={media.thumbnail}
                alt={`Preview for ${media.title}`}
                onError={() => setImgFailed(true)}
                className="aspect-video w-full rounded-xl border border-border/60 object-cover sm:h-36 sm:w-52"
              />
            ) : (
              <div className="flex aspect-video w-full items-center justify-center rounded-xl border border-border/60 bg-muted sm:h-36 sm:w-52">
                {media.media_kind === 'article' ? (
                  <FileText className="h-10 w-10 text-muted-foreground" aria-hidden="true" />
                ) : media.media_kind === 'gallery' ? (
                  <Images className="h-10 w-10 text-muted-foreground" aria-hidden="true" />
                ) : (
                  <Disc3 className="h-10 w-10 text-muted-foreground" aria-hidden="true" />
                )}
              </div>
            )}
          </div>

          {/* Info */}
          <div className="min-w-0 flex-1 space-y-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={cn(
                  'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
                  platform.badgeClass,
                )}
              >
                {platform.label}
              </span>
              {(media.is_playlist || (media.track_count && media.track_count > 1)) && (
                <span className="inline-flex items-center gap-1 rounded-full border border-border bg-secondary px-2.5 py-0.5 text-xs font-medium text-secondary-foreground">
                  <ListMusic className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{media.track_count ? countLabel : 'Collection (ZIP)'}</span>
                </span>
              )}
            </div>

            <h2 className="font-display text-base font-bold leading-snug text-foreground line-clamp-2 sm:text-xl">
              {media.title}
            </h2>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm text-muted-foreground">
              {media.uploader && (
                <div className="inline-flex max-w-full min-w-0 items-center gap-1.5">
                  <User className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                  <span className="truncate">{media.uploader}</span>
                </div>
              )}

              {media.duration && (
                <div className="inline-flex items-center gap-1.5 font-mono text-xs tabular-nums">
                  <Clock className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                  <span>{media.duration}</span>
                </div>
              )}
            </div>

            {media.description && (
              <p className="text-sm leading-relaxed text-muted-foreground line-clamp-2">
                {media.description}
              </p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
