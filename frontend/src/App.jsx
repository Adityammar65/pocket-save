import { useEffect, useState } from 'react';
import { FiClock, FiDownload, FiFileText, FiTrash2, SiFacebook, SiInstagram, SiTiktok, SiYoutube } from './assets/index.js';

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
const resolutions = ['144', '240', '360', '480', '720', '1080', '1440', '2160', 'native'];

function App() {
  const [selectedPlatform, setSelectedPlatform] = useState('YouTube');
  const [selectedFormat, setSelectedFormat] = useState('video');
  const [selectedResolution, setSelectedResolution] = useState('native');
  const [mediaUrl, setMediaUrl] = useState('');
  const [status, setStatus] = useState('');
  const [jobs, setJobs] = useState([]);
  const [activePage, setActivePage] = useState('home');
  const [logLines, setLogLines] = useState([]);
  const [logError, setLogError] = useState('');
  const [clearError, setClearError] = useState('');
  const [logRefreshKey, setLogRefreshKey] = useState(0);

  async function readResponse(response) {
    const body = await response.text();
    try {
      return body ? JSON.parse(body) : {};
    } catch {
      throw new Error(`Server returned non-JSON response (${response.status}).`);
    }
  }

  async function refreshLogs() {
    try {
      const response = await fetch('/api/logs?limit=200');
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not load application logs.');
      setLogLines(result.lines);
      setLogError('');
    } catch (error) {
      setLogError(error.message);
    }
  }

  async function refreshJobs() {
    try {
      const response = await fetch('/api/jobs');
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not load download history.');
      setJobs(result);
    } catch {
      setJobs([]);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!mediaUrl.trim()) {
      setStatus('Enter a media link to continue.');
      return;
    }

    try {
      const response = await fetch('/api/jobs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: mediaUrl,
          platform: selectedPlatform,
          format: selectedFormat === 'video' ? 'mp4' : 'mp3',
          resolution: selectedFormat === 'video' ? selectedResolution : null,
        }),
      });
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not start download.');
      setStatus('Download job queued.');
      setMediaUrl('');
      await refreshJobs();
    } catch (error) {
      setStatus(error.message);
    }
  }

  async function clearHistory() {
    if (!window.confirm('Clear terminal download history? Downloaded files will remain in the downloads folder.')) return;
    setClearError('');
    try {
      const response = await fetch('/api/jobs/history', { method: 'DELETE' });
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not clear download history.');
      await refreshJobs();
    } catch (error) {
      setClearError(error.message);
    }
  }

  async function clearLogs() {
    if (!window.confirm('Clear the application log file?')) return;
    setClearError('');
    try {
      const response = await fetch('/api/logs', { method: 'DELETE' });
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not clear application logs.');
      setLogLines([]);
      setLogRefreshKey((key) => key + 1);
    } catch (error) {
      setClearError(error.message);
    }
  }

  async function cancelJob(jobId) {
    try {
      const response = await fetch(`/api/jobs/${jobId}/cancel`, { method: 'POST' });
      const result = await readResponse(response);
      if (!response.ok) throw new Error(result.detail || 'Could not cancel download.');
      setStatus('Cancellation requested.');
      await refreshJobs();
    } catch (error) {
      setStatus(error.message);
    }
  }

  useEffect(() => {
    refreshJobs();
    const intervalId = window.setInterval(refreshJobs, 1500);
    return () => window.clearInterval(intervalId);
  }, []);

  useEffect(() => {
    if (activePage !== 'logs') return;
    refreshLogs();
    const intervalId = window.setInterval(refreshLogs, 3000);
    return () => window.clearInterval(intervalId);
  }, [activePage, logRefreshKey]);

  const activeJobs = jobs.filter(({ status: jobStatus }) => ['queued', 'running', 'cancelling'].includes(jobStatus));
  const completedJobs = jobs.filter(({ status: jobStatus }) => !['queued', 'running', 'cancelling'].includes(jobStatus));

  return (
    <main className="min-h-screen bg-[#101810] text-[#f4f3e8]">
      <aside className="fixed inset-y-0 left-0 z-10 flex w-16 flex-col items-center border-r border-white/10 bg-[#101810] py-5" aria-label="Main navigation">
        <a href="#home" aria-label="Pocket Save home" title="Pocket Save home" className="mb-8 grid size-10 place-items-center rounded-xl focus-visible:outline-2 focus-visible:outline-lime-200">
          <img src="/logo.png" alt="" className="size-9 rounded-lg object-cover" />
        </a>
        <nav className="flex flex-col gap-2">
          {[
            { id: 'home', label: 'Home', Icon: FiDownload },
            { id: 'history', label: 'Download history', Icon: FiClock },
            { id: 'logs', label: 'Logs', Icon: FiFileText },
          ].map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              aria-label={label}
              aria-current={activePage === id ? 'page' : undefined}
              title={label}
              onClick={() => setActivePage(id)}
              className={`grid size-10 place-items-center rounded-xl transition focus-visible:outline-2 focus-visible:outline-lime-200 ${activePage === id ? 'bg-lime-300/10 text-lime-200' : 'text-white/50 hover:bg-white/5 hover:text-white'}`}
            >
              <Icon aria-hidden="true" className="size-5" />
            </button>
          ))}
        </nav>
      </aside>

      <div className="ml-16">
        {activePage === 'home' && (
          <>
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
            {selectedFormat === 'video' && (
              <label className="sr-only" htmlFor="video-resolution">Maximum video resolution</label>
            )}
            {selectedFormat === 'video' && (
              <select
                id="video-resolution"
                value={selectedResolution}
                onChange={(event) => setSelectedResolution(event.target.value)}
                aria-label="Maximum video resolution"
                className="rounded-xl border border-white/10 bg-[#172015] px-3 py-2 text-xs text-white focus-visible:outline-2 focus-visible:outline-lime-200"
              >
                {resolutions.map((resolution) => (
                  <option key={resolution} value={resolution}>
                    {resolution === 'native' ? 'Native' : `${resolution}p`}
                  </option>
                ))}
              </select>
            )}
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

        {activeJobs.length > 0 && (
          <section className="mt-8 max-w-3xl" aria-labelledby="active-jobs-heading">
            <h2 id="active-jobs-heading" className="text-sm font-semibold">Active downloads</h2>
            <div className="mt-3 space-y-3">
              {activeJobs.map((job) => (
                <article key={job.id} className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium">{job.platform} · {job.format.toUpperCase()}{job.format === 'mp4' && job.resolution ? ` · ${job.resolution === 'native' ? 'Native' : `${job.resolution}p`}` : ''}</p>
                      <p className="mt-1 break-all text-xs text-white/45">{job.url}</p>
                    </div>
                    {job.status !== 'cancelling' && (
                      <button type="button" onClick={() => cancelJob(job.id)} className="rounded-lg border border-white/15 px-3 py-1.5 text-xs hover:border-red-300 hover:text-red-200 focus-visible:outline-2 focus-visible:outline-lime-200">
                        Cancel
                      </button>
                    )}
                  </div>
                  <p className="mt-3 text-xs text-lime-200">{job.status} · {job.progress.message}</p>
                  <dl className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-white/45">
                    {job.progress.downloaded_bytes != null && <div><dt className="inline">Downloaded: </dt><dd className="inline">{(job.progress.downloaded_bytes / 1048576).toFixed(1)} MB</dd></div>}
                    {job.progress.total_bytes != null && <div><dt className="inline">Total: </dt><dd className="inline">{(job.progress.total_bytes / 1048576).toFixed(1)} MB</dd></div>}
                    {job.progress.speed_bytes_per_second != null && <div><dt className="inline">Speed: </dt><dd className="inline">{(job.progress.speed_bytes_per_second / 1048576).toFixed(2)} MB/s</dd></div>}
                    {job.progress.eta_seconds != null && <div><dt className="inline">ETA: </dt><dd className="inline">{Math.ceil(job.progress.eta_seconds)} sec</dd></div>}
                  </dl>
                </article>
              ))}
            </div>
          </section>
        )}

            </section>
          </>
        )}

        {activePage === 'history' && (
          <section className="mx-auto max-w-6xl px-6 pb-20 pt-12 sm:px-10" aria-labelledby="history-page-heading">
            <div className="mb-8 flex items-center justify-between gap-4">
              <div>
                <h1 id="history-page-heading" className="text-3xl font-semibold tracking-tight">Download history</h1>
                <p className="mt-2 text-sm text-white/55">Completed and interrupted download jobs.</p>
              </div>
              <button type="button" onClick={clearHistory} className="inline-flex items-center gap-2 rounded-xl border border-white/15 px-3 py-2 text-sm text-white/70 hover:border-red-300 hover:text-red-200 focus-visible:outline-2 focus-visible:outline-lime-200">
                <FiTrash2 aria-hidden="true" className="size-4" />
                Clear history
              </button>
            </div>
            {clearError && <p className="mb-4 text-sm text-red-300" role="alert">{clearError}</p>}
            {completedJobs.length === 0 ? (
              <p className="rounded-xl border border-white/10 p-5 text-sm text-white/50">No download history.</p>
            ) : (
              <div className="space-y-3">
                {completedJobs.map((job) => (
                  <article key={job.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <div className="min-w-0">
                      <p className="text-sm font-medium">{job.platform} · {job.format.toUpperCase()}{job.format === 'mp4' && job.resolution ? ` · ${job.resolution === 'native' ? 'Native' : `${job.resolution}p`}` : ''}</p>
                      <p className="mt-1 break-all text-xs text-white/45">{job.url}</p>
                      <p className="mt-2 text-xs text-white/55">{job.status}{job.error ? ` · ${job.error}` : ''}</p>
                    </div>
                    {job.result_available && <a href={`/api/jobs/${job.id}/result`} className="rounded-lg bg-lime-300 px-3 py-2 text-xs font-semibold text-[#172015] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lime-200">Download file</a>}
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {activePage === 'logs' && (
          <section className="mx-auto max-w-6xl px-6 pb-20 pt-12 sm:px-10" aria-labelledby="logs-page-heading">
            <div className="mb-8 flex items-center justify-between gap-4">
              <div>
                <h1 id="logs-page-heading" className="text-3xl font-semibold tracking-tight">Application logs</h1>
                <p className="mt-2 text-sm text-white/55">Latest 200 lines · refreshes automatically</p>
              </div>
              <button type="button" onClick={clearLogs} className="inline-flex items-center gap-2 rounded-xl border border-white/15 px-3 py-2 text-sm text-white/70 hover:border-red-300 hover:text-red-200 focus-visible:outline-2 focus-visible:outline-lime-200">
                <FiTrash2 aria-hidden="true" className="size-4" />
                Clear logs
              </button>
            </div>
            {clearError && <p className="mb-4 text-sm text-red-300" role="alert">{clearError}</p>}
            {logError && <p className="mb-4 text-sm text-red-300" role="alert">{logError}</p>}
            <pre className="max-h-[70vh] overflow-auto rounded-xl border border-white/10 bg-black/25 p-4 font-mono text-xs leading-6 text-white/70">{logLines.length ? logLines.join('\n') : 'No log entries.'}</pre>
          </section>
        )}
      </div>
    </main>
  );
}

export default App;
