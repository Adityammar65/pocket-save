function App() {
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

        <form className="mt-10 flex max-w-3xl flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3 sm:flex-row">
          <label htmlFor="media-url" className="sr-only">Media link</label>
          <input
            id="media-url"
            type="url"
            placeholder="Paste a video or media link here"
            className="min-w-0 flex-1 rounded-xl bg-transparent px-4 py-3 text-sm text-white outline-none placeholder:text-white/35 focus-visible:ring-2 focus-visible:ring-lime-300"
          />
          <button
            type="button"
            className="rounded-xl bg-lime-300 px-6 py-3 text-sm font-semibold text-[#172015] transition hover:bg-lime-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lime-200"
          >
            Download
          </button>
        </form>

        <div className="mt-5 flex flex-wrap gap-2" aria-label="Supported platforms">
          {['YouTube', 'Instagram', 'Facebook', 'TikTok'].map((platform) => (
            <span key={platform} className="rounded-full border border-white/10 px-3 py-1.5 text-xs text-white/55">
              {platform}
            </span>
          ))}
        </div>
      </section>
    </main>
  );
}

export default App;
