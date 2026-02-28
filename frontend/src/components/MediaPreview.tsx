import { type MediaInfo } from '#/lib/api';
import { ListMusic, Clock, User } from 'lucide-react';
import { Card, CardContent } from './ui/card';

interface MediaPreviewProps {
  media: MediaInfo;
}

export function MediaPreview({ media }: MediaPreviewProps) {
  return (
    <Card className="w-full max-w-3xl mx-auto">
      <CardContent className="p-6">
        <div className="flex gap-4">
          {/* Thumbnail */}
          {media.thumbnail && (
            <div className="shrink-0">
              <img
                src={media.thumbnail}
                alt={media.title}
                className="w-48 h-36 object-cover rounded-md"
              />
            </div>
          )}

          {/* Info */}
          <div className="flex-1 min-w-0">
            <h3 className="text-lg font-semibold line-clamp-2 mb-2">
              {media.title}
            </h3>

            <div className="space-y-1.5 text-sm text-muted-foreground">
              {media.uploader && (
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 shrink-0" />
                  <span className="truncate">{media.uploader}</span>
                </div>
              )}

              {media.duration && (
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 shrink-0" />
                  <span>{media.duration}</span>
                </div>
              )}

              {media.is_playlist && media.track_count && (
                <div className="flex items-center gap-2">
                  <ListMusic className="w-4 h-4 shrink-0" />
                  <span>{media.track_count} tracks</span>
                </div>
              )}
            </div>

            {media.description && (
              <p className="mt-3 text-sm text-muted-foreground line-clamp-3">
                {media.description}
              </p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
