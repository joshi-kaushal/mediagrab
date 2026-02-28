import { useState, useEffect } from 'react';
import { getMediaInfo, type MediaInfo } from '#/lib/api';
import { isValidUrl } from '#/lib/utils';

export function useMediaInfo(url: string) {
  const [data, setData] = useState<MediaInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!url || !isValidUrl(url)) {
      setData(null);
      setError(null);
      return;
    }

    const fetchInfo = async () => {
      setLoading(true);
      setError(null);
      try {
        const info = await getMediaInfo(url);
        setData(info);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch media info');
        setData(null);
      } finally {
        setLoading(false);
      }
    };

    fetchInfo();
  }, [url]);

  return { data, loading, error };
}
