import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '#/components/ui/card';
import { Button } from '#/components/ui/button';
import { Label } from '#/components/ui/label';
import { Select } from '#/components/ui/select';
import { Download, Music, Video } from 'lucide-react';
import { type DownloadRequest } from '#/lib/api';

interface DownloadOptionsProps {
  onDownload: (request: DownloadRequest) => void;
  isDownloading: boolean;
  url: string;
}

export function DownloadOptions({ onDownload, isDownloading, url }: DownloadOptionsProps) {
  const [mode, setMode] = useState<'audio' | 'video'>('audio');
  const [format, setFormat] = useState<'mp3' | 'flac' | 'm4a' | 'mp4'>('mp3');
  const [quality, setQuality] = useState<'best' | '1080' | '720' | '480'>('best');

  const handleDownload = () => {
    onDownload({
      url,
      mode,
      format,
      quality,
    });
  };

  return (
    <Card className="w-full max-w-3xl mx-auto">
      <CardHeader>
        <CardTitle>Download Options</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Audio/Video Toggle */}
        <div className="space-y-2">
          <Label>Download Type</Label>
          <div className="flex gap-2">
            <Button
              type="button"
              variant={mode === 'audio' ? 'default' : 'outline'}
              onClick={() => {
                setMode('audio');
                setFormat('mp3');
              }}
              className="flex-1"
            >
              <Music className="w-4 h-4 mr-2" />
              Audio Only
            </Button>
            <Button
              type="button"
              variant={mode === 'video' ? 'default' : 'outline'}
              onClick={() => {
                setMode('video');
                setFormat('mp4');
              }}
              className="flex-1"
            >
              <Video className="w-4 h-4 mr-2" />
              Video
            </Button>
          </div>
        </div>

        {/* Format Selection */}
        <div className="space-y-2">
          <Label htmlFor="format">{mode === 'audio' ? 'Audio' : 'Video'} Format</Label>
          <Select
            id="format"
            value={format}
            onChange={(e) => setFormat(e.target.value as any)}
          >
            {mode === 'audio' ? (
              <>
                <option value="mp3">MP3</option>
                <option value="m4a">M4A</option>
                <option value="flac">FLAC</option>
              </>
            ) : (
              <option value="mp4">MP4</option>
            )}
          </Select>
        </div>

        {/* Quality Selection */}
        <div className="space-y-2">
          <Label htmlFor="quality">Quality</Label>
          <Select
            id="quality"
            value={quality}
            onChange={(e) => setQuality(e.target.value as any)}
          >
            <option value="best">Best Available</option>
            {mode === 'video' && (
              <>
                <option value="1080">1080p</option>
                <option value="720">720p</option>
                <option value="480">480p</option>
              </>
            )}
          </Select>
        </div>

        {/* Download Button */}
        <Button
          onClick={handleDownload}
          disabled={isDownloading}
          className="w-full"
          size="lg"
        >
          <Download className="w-4 h-4 mr-2" />
          {isDownloading ? 'Downloading...' : 'Start Download'}
        </Button>
      </CardContent>
    </Card>
  );
}
