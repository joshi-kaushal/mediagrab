import { Card, CardContent, CardHeader, CardTitle } from '#/components/ui/card';
import { Button } from '#/components/ui/button';
import { Progress } from '#/components/ui/progress';
import { type JobStatus } from '#/lib/api';
import { Download, CheckCircle, XCircle, Loader2, X } from 'lucide-react';

interface ProgressCardProps {
  status: JobStatus;
  onCancel: () => void;
  onReset: () => void;
}

export function ProgressCard({ status, onCancel, onReset }: ProgressCardProps) {
  const getStatusIcon = () => {
    switch (status.status) {
      case 'queued':
        return <Loader2 className="w-5 h-5 animate-spin text-blue-500" />;
      case 'downloading':
      case 'processing':
      case 'zipping':
        return <Download className="w-5 h-5 text-blue-500" />;
      case 'done':
        return <CheckCircle className="w-5 h-5 text-green-500" />;
      case 'error':
        return <XCircle className="w-5 h-5 text-red-500" />;
    }
  };

  const getStatusText = () => {
    switch (status.status) {
      case 'queued':
        return 'Queued...';
      case 'downloading':
        return 'Downloading...';
      case 'processing':
        return 'Processing...';
      case 'zipping':
        return 'Creating archive...';
      case 'done':
        return 'Download completed!';
      case 'error':
        return 'Download failed';
    }
  };

  return (
    <Card className="w-full max-w-3xl mx-auto">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {getStatusIcon()}
            <CardTitle className="text-lg">{getStatusText()}</CardTitle>
          </div>
          {(status.status === 'downloading' || status.status === 'processing' || status.status === 'zipping') && (
            <Button variant="ghost" size="sm" onClick={onCancel}>
              <X className="w-4 h-4" />
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Progress Bar */}
        {status.status !== 'done' && status.status !== 'error' && (
          <div className="space-y-2">
            <Progress value={status.progress} />
            <div className="flex justify-between text-sm text-muted-foreground">
              <span>{Math.round(status.progress)}%</span>
              {status.speed && (
                <span>{status.speed}</span>
              )}
              {status.eta && (
                <span>ETA: {status.eta}</span>
              )}
            </div>
          </div>
        )}

        {/* Current Track */}
        {status.current_track && (
          <div className="text-sm text-muted-foreground">
            <span className="font-medium">Downloading: </span>
            <span className="truncate">{status.current_track}</span>
            {status.is_playlist && (
              <span className="ml-2">({status.completed_tracks}/{status.total_tracks})</span>
            )}
          </div>
        )}

        {/* Error Message */}
        {status.status === 'error' && status.error && (
          <div className="text-sm text-red-500 bg-red-50 dark:bg-red-950 p-3 rounded-md">
            {status.error}
          </div>
        )}

        {/* Completed/Failed Actions */}
        {(status.status === 'done' || status.status === 'error') && (
          <div className="space-y-3">
            {status.status === 'done' && status.filename && (
              <div className="text-sm text-green-600 dark:text-green-400 p-3 bg-green-50 dark:bg-green-950 rounded-md">
                ✓ Downloaded: {status.filename}
              </div>
            )}
            <Button onClick={onReset} className="w-full">
              Download Another
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
