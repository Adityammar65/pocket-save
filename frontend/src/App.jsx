import { useState } from 'react';
import { SiFacebook, SiInstagram, SiTiktok, SiYoutube } from './assets/index.js';

const platforms = [
  { name: 'YouTube', Icon: SiYoutube },
  { name: 'Instagram', Icon: SiInstagram },
  { name: 'Facebook', Icon: SiFacebook },
  { name: 'TikTok', Icon: SiTiktok },
];
const formats = [
  { type: 'video', label: 'Video', extension: 'MP4' },
  { type: 'audio', label: 'Audio', extension: 'MP3' },
];

function App() {
  const [selectedPlatform, setSelectedPlatform] = useState('YouTube');
  const [selectedFormat, setSelectedFormat] = useState('video');
  const [mediaUrl, setMediaUrl] = useState('');
  const [status, setStatus] = useState('');

  function handleSubmit(event) {
    event.preventDefault();

    if (!mediaUrl.trim()) {
      setStatus('Enter a media link to continue.');
      return;
    }

    const format = formats.find(({ type }) => type === selectedFormat);
    setStatus(`${selectedPlatform} · ${format.extension} selected. Download service is not connected yet.`);
  }

  return (
    <main className="min-h-screen bg-[#101810] text-[#f4f3e8]">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6 sm:px-10">
        <a href="#home" className="flex items-center gap-3" aria-label="Pocket Save home">
          <img src="/logo.png" alt="" className="size-10 rounded-xl object-cover" />
          <span className="text-lg font-semibold tracking-tight">Pocket Save</span>
        </a>
      </header>

      <section id="home" className="mx-auto flex max-w-6xl flex-col px-6 pb-20 pt-16 sm:px-10 sm:pt-24">
        <div className="mb-5 flex items-center gap-2 text-sm text-lime-300">
          <span className="size-2 rounded-full bg-lime-300" />
          All your media, one place
        </div>
        <h1 className="max-w-3xl text-5xl font-semibold leading-[1.05] tracking-[-0.055em] sm:text-7xl">
          Save what you love<span className="text-lime-300">.</span>
        </h1>
        <p className="mt-6 max-w-xl text-base leading-7 text-white/60 sm:text-lg">
          Download media from your favorite platforms. Paste a link to get started.
        </p>

        <form onSubmit={handleSubmit} className="mt-10 flex max-w-3xl flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3 sm:flex-row">
          <label htmlFor="media-url" className="sr-only">Media link</label>
          <input
            id="media-url"
            type="url"
            value={mediaUrl}
            onChange={(event) => setMediaUrl(event.target.value)}
            placeholder="Paste a video or media link here"
            className="min-w-0 flex-1 rounded-xl bg-transparent px-4 py-3 text-sm text-white outline-none placeholder:text-white/35 focus-visible:ring-2 focus-visible:ring-lime-300"
          />
          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="flex rounded-xl border border-white/10 p-1" role="group" aria-label="Download format">
              {formats.map(({ type, label, extension }) => (
                <button
                  key={type}
                  type="button"
                  aria-pressed={selectedFormat === type}
                  onClick={() => setSelectedFormat(type)}
                  className={`rounded-lg px-3 py-2 text-xs font-medium transition focus-visible:outline-2 focus-visible:outline-lime-200 ${selectedFormat === type ? 'bg-white/15 text-white' : 'text-white/55 hover:text-white'}`}
                >
                  {label} <span className="text-white/45">{extension}</span>
                </button>
              ))}
            </div>
            <button
              type="submit"
              className="rounded-xl bg-lime-300 px-6 py-3 text-sm font-semibold text-[#172015] transition hover:bg-lime-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lime-200"
            >
              Download
            </button>
          </div>
        </form>

        <div className="mt-5 flex flex-wrap gap-2" role="group" aria-label="Select platform">
          {platforms.map(({ name, Icon }) => (
            <button
              key={name}
              type="button"
              aria-pressed={selectedPlatform === name}
              onClick={() => setSelectedPlatform(name)}
              className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lime-200 ${selectedPlatform === name ? 'border-lime-300 bg-lime-300/10 text-lime-200' : 'border-white/10 text-white/55 hover:border-white/30 hover:text-white'}`}
            >
              <Icon aria-hidden="true" className="size-4" />
              {name}
            </button>
          ))}
        </div>
        <p className="mt-4 min-h-5 text-sm text-white/55" role="status" aria-live="polite">
          {status}
        </p>
      </section>
    </main>
  );
}

export default App;
