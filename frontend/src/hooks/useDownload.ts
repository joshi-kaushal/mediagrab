import { useState, useEffect, useCallback, useRef } from 'react';
import { startDownload, getJobStatus, cancelJob, getFileUrl, type DownloadRequest, type JobStatus } from '#/lib/api';

export function useDownload() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [isDownloading, setIsDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollingIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const pollStatus = useCallback(async (id: string) => {
    try {
      const jobStatus = await getJobStatus(id);
      setStatus(jobStatus);

      if (jobStatus.status === 'done') {
        setIsDownloading(false);
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
        
        // Trigger download
        const fileUrl = getFileUrl(id);
        const a = document.createElement('a');
        a.href = fileUrl;
        a.download = jobStatus.filename || '';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
      } else if (jobStatus.status === 'error') {
        setIsDownloading(false);
        setError(jobStatus.error || 'Download failed');
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get job status');
      setIsDownloading(false);
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
    }
  }, []);

  const startNewDownload = useCallback(async (request: DownloadRequest) => {
    setError(null);
    setIsDownloading(true);
    setStatus(null);
    
    try {
      const { job_id } = await startDownload(request);
      setJobId(job_id);
      
      // Start polling for status
      pollingIntervalRef.current = setInterval(() => {
        pollStatus(job_id);
      }, 1000);
      
      // Initial poll
      pollStatus(job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start download');
      setIsDownloading(false);
    }
  }, [pollStatus]);

  const cancel = useCallback(async () => {
    if (jobId) {
      try {
        await cancelJob(jobId);
        if (pollingIntervalRef.current) {
          clearInterval(pollingIntervalRef.current);
          pollingIntervalRef.current = null;
        }
        setIsDownloading(false);
        setJobId(null);
        setStatus(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to cancel download');
      }
    }
  }, [jobId]);

  const reset = useCallback(() => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
    setJobId(null);
    setStatus(null);
    setIsDownloading(false);
    setError(null);
  }, []);

  useEffect(() => {
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, []);

  return {
    jobId,
    status,
    isDownloading,
    error,
    startDownload: startNewDownload,
    cancel,
    reset,
  };
}
