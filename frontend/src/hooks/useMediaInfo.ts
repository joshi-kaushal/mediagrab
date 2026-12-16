import { useEffect, useState } from 'react'
import { getMediaInfo, type MediaInfo } from '#/lib/api'
import { isValidUrl } from '#/lib/utils'

export function useMediaInfo(url: string) {
  const [data, setData] = useState<MediaInfo | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!url || !isValidUrl(url)) {
      setData(null)
      setLoading(false)
      setError(null)
      return
    }

    const controller = new AbortController()
    let active = true

    const fetchInfo = async () => {
      setLoading(true)
      setError(null)
      try {
        const info = await getMediaInfo(url, controller.signal)
        if (!active) return
        setData(info)
      } catch (err) {
        if (!active || (err instanceof DOMException && err.name === 'AbortError')) {
          return
        }
        setError(err instanceof Error ? err.message : 'Failed to fetch media info')
        setData(null)
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    fetchInfo()

    return () => {
      active = false
      controller.abort()
    }
  }, [url])

  return { data, loading, error }
}
