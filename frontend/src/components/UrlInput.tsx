import { useState } from 'react';
import { Button } from '#/components/ui/button';
import { Search, Youtube, Music, Radio, Podcast } from 'lucide-react';
import { Input } from './ui/input';

interface UrlInputProps {
  onSubmit: (url: string) => void;
  onChange?: (url: string) => void;
  isLoading?: boolean;
  source?: 'youtube' | 'spotify' | 'soundcloud' | 'podcast' | null;
}

const sourceIcons = {
  youtube: <Youtube className="w-4 h-4 text-red-500" />,
  spotify: <Music className="w-4 h-4 text-green-500" />,
  soundcloud: <Radio className="w-4 h-4 text-orange-500" />,
  podcast: <Podcast className="w-4 h-4 text-purple-500" />,
};

const sourceLabels = {
  youtube: 'YouTube',
  spotify: 'Spotify',
  soundcloud: 'SoundCloud',
  podcast: 'Podcast',
};

export function UrlInput({ onSubmit, onChange, isLoading, source }: UrlInputProps) {
  const [url, setUrl] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (url.trim()) {
      onSubmit(url.trim());
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newUrl = e.target.value;
    setUrl(newUrl);
    onChange?.(newUrl);
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      <div className="flex flex-col gap-2">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Input
              type="text"
              placeholder="Paste YouTube, Spotify, SoundCloud, or Podcast URL..."
              value={url}
              onChange={handleChange}
              disabled={isLoading}
              className="pr-10"
            />
            {source && (
              <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-1">
                {sourceIcons[source]}
                <span className="text-xs text-muted-foreground">
                  {sourceLabels[source]}
                </span>
              </div>
            )}
          </div>
          <Button type="submit" disabled={!url.trim() || isLoading}>
            <Search className="w-4 h-4 mr-2" />
            Fetch Info
          </Button>
        </div>
        
        <div className="text-xs text-muted-foreground text-center">
          Supports YouTube videos & playlists, Spotify tracks & albums, SoundCloud, and Podcast RSS feeds
        </div>
      </div>
    </form>
  );
}
