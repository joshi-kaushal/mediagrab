import { useState, useEffect, useCallback, useRef } from 'react';
import {
  ApiError,
  startDownload,
  getJobStatus,
  getQuota,
  cancelJob,
  getJobEventsUrl,
  getFileUrl,
  type DownloadRequest,
  type JobStatus,
  type QuotaInfo,
} from '#/lib/api';

function triggerBrowserDownload(jobId: string, filename: string | null) {
  const fileUrl = getFileUrl(jobId);
  const a = document.createElement('a');
  a.href = fileUrl;
  a.download = filename || '';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

export function useDownload() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [isDownloading, setIsDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorStatus, setErrorStatus] = useState<number | null>(null);
  const [quota, setQuota] = useState<QuotaInfo | null>(null);

  const eventSourceRef = useRef<EventSource | null>(null);
  const downloadedJobRef = useRef<string | null>(null);
  const errorCountRef = useRef(0);

  const refreshQuota = useCallback(async () => {
    try {
      const next = await getQuota();
      setQuota(next);
    } catch {
      // Ignore silent quota refresh failures (e.g. offline/startup)
    }
  }, []);

  useEffect(() => {
    refreshQuota();
  }, [refreshQuota]);

  const closeStream = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
  }, []);

  const handleJobStatus = useCallback(
    (id: string, jobStatus: JobStatus) => {
      setStatus(jobStatus);

      if (jobStatus.status === 'done') {
        closeStream();
        setIsDownloading(false);
        if (downloadedJobRef.current !== id) {
          downloadedJobRef.current = id;
          triggerBrowserDownload(id, jobStatus.filename);
        }
      } else if (jobStatus.status === 'error') {
        closeStream();
        setIsDownloading(false);
        setError(jobStatus.error || 'Download failed');
      }
    },
    [closeStream]
  );

  const startNewDownload = useCallback(
    async (request: DownloadRequest) => {
      closeStream();
      downloadedJobRef.current = null;
      errorCountRef.current = 0;
      setError(null);
      setErrorStatus(null);
      setIsDownloading(true);
      setStatus(null);

      try {
        const result = await startDownload(request);
        const { job_id, quota: nextQuota } = result;
        if (nextQuota) {
          setQuota(nextQuota);
        } else {
          void refreshQuota();
        }
        setJobId(job_id);

        const es = new EventSource(getJobEventsUrl(job_id));
        eventSourceRef.current = es;

        es.addEventListener('status', (event) => {
          errorCountRef.current = 0;
          try {
            const jobStatus = JSON.parse((event as MessageEvent).data) as JobStatus;
            handleJobStatus(job_id, jobStatus);
          } catch {
            // Ignore malformed event payloads
          }
        });

        es.onerror = async () => {
          // Ignore errors if stream was already closed intentionally
          if (eventSourceRef.current !== es) {
            return;
          }

          errorCountRef.current += 1;

          // Allow brief native EventSource reconnects unless closed or repeated failures
          if (es.readyState === EventSource.CLOSED || errorCountRef.current >= 3) {
            closeStream();
            try {
              const latest = await getJobStatus(job_id);
              handleJobStatus(job_id, latest);
            } catch (err) {
              setError(err instanceof Error ? err.message : 'Lost connection to download stream');
              setIsDownloading(false);
            }
          }
        };
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to start download');
        if (err instanceof ApiError) {
          setErrorStatus(err.status);
          if (err.status === 429) {
            void refreshQuota();
          }
        } else {
          setErrorStatus(null);
        }
        setIsDownloading(false);
      }
    },
    [closeStream, handleJobStatus, refreshQuota]
  );

  const cancel = useCallback(async () => {
    if (jobId) {
      closeStream();
      try {
        await cancelJob(jobId);
        setIsDownloading(false);
        setJobId(null);
        setStatus(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to cancel download');
      }
    }
  }, [closeStream, jobId]);

  const reset = useCallback(() => {
    closeStream();
    downloadedJobRef.current = null;
    errorCountRef.current = 0;
    setJobId(null);
    setStatus(null);
    setIsDownloading(false);
    setError(null);
    setErrorStatus(null);
  }, [closeStream]);

  useEffect(() => {
    return () => {
      closeStream();
    };
  }, [closeStream]);

  return {
    jobId,
    status,
    isDownloading,
    error,
    isRateLimited: errorStatus === 429,
    quota,
    refreshQuota,
    startDownload: startNewDownload,
    cancel,
    reset,
  };
}
