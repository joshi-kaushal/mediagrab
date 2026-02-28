import { useState, useMemo } from 'react';
import { createFileRoute } from '@tanstack/react-router';
import { UrlInput } from '#/components/UrlInput';
import { MediaPreview } from '#/components/MediaPreview';
import { DownloadOptions } from '#/components/DownloadOptions';
import { ProgressCard } from '#/components/ProgressCard';
import { useMediaInfo } from '#/hooks/useMediaInfo';
import { useDownload } from '#/hooks/useDownload';
import { debounce } from '#/lib/utils';

export const Route = createFileRoute('/')({ component: App });

function App() {
  const [url, setUrl] = useState('');
  const [debouncedUrl, setDebouncedUrl] = useState('');

  // Debounce URL changes for media info fetch
  const debouncedSetUrl = useMemo(
    () => debounce((value: string) => setDebouncedUrl(value), 800),
    []
  );

  const handleUrlSubmit = (newUrl: string) => {
    setUrl(newUrl);
    debouncedSetUrl(newUrl);
    // Clear any previous download state/errors when entering new URL
    reset();
  };

  const handleUrlChange = (newUrl: string) => {
    // Clear errors immediately when user starts typing
    if (newUrl !== url) {
      reset();
    }
  };

  const { data: mediaInfo, loading: loadingInfo, error: infoError } = useMediaInfo(debouncedUrl);
  const {
    status,
    isDownloading,
    error: downloadError,
    startDownload,
    cancel,
    reset,
  } = useDownload();

  return (
    <main className="min-h-[calc(100vh-(104px+68px))] bg-background">
      {/* Main Content */}
      <div className="container mx-auto px-4 py-12 space-y-8">
        {/* URL Input */}
        <UrlInput
          onSubmit={handleUrlSubmit}
          onChange={handleUrlChange}
          isLoading={loadingInfo}
          source={mediaInfo?.source}
        />

        {/* Loading State */}
        {loadingInfo && (
          <div className="text-center text-muted-foreground">
            Fetching media information...
          </div>
        )}

        {/* Error State */}
        {infoError && (
          <div className="max-w-3xl mx-auto p-4 bg-red-50 dark:bg-red-950 text-red-600 dark:text-red-400 rounded-lg">
            {infoError}
          </div>
        )}

        {/* Media Preview */}
        {mediaInfo && !isDownloading && !status && (
          <>
            <MediaPreview media={mediaInfo} />
            <DownloadOptions
              url={url}
              onDownload={startDownload}
              isDownloading={isDownloading}
            />
          </>
        )}

        {/* Download Progress */}
        {status && (
          <ProgressCard status={status} onCancel={cancel} onReset={reset} />
        )}

        {/* Download Error */}
        {downloadError && !status && (
          <div className="max-w-3xl mx-auto p-4 bg-red-50 dark:bg-red-950 text-red-600 dark:text-red-400 rounded-lg">
            {downloadError}
          </div>
        )}
      </div>

    </main>
  );
}
