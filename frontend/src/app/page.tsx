import Image from "next/image";

export default function Home() {
  return (
    <div className="min-h-screen bg-white text-slate-950">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6 lg:px-8">
        <div className="flex items-center gap-3">
          <Image src="/logo.png" alt="Sank logo" width={44} height={44} priority />
          <span className="text-xl font-semibold tracking-tight">Sank</span>
        </div>
        <a
          href="http://127.0.0.1:8000/docs"
          className="rounded-full border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition hover:border-violet-400 hover:text-violet-700"
        >
          API docs
        </a>
      </header>

      <main className="mx-auto flex min-h-[calc(100vh-96px)] w-full max-w-6xl items-center px-6 py-16 lg:px-8">
        <div className="grid w-full gap-12 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <section>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full bg-violet-50 px-4 py-2 text-sm font-medium text-violet-700">
              <span className="h-2 w-2 rounded-full bg-violet-600" />
              Enterprise AI knowledge and automation
            </div>
            <h1 className="max-w-3xl text-5xl font-semibold leading-tight tracking-tight sm:text-6xl">
              Make organizational knowledge work for everyone.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-600">
              Sank connects your company&apos;s knowledge, communication platforms, and approved tools in one secure AI workspace.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a
                href="http://127.0.0.1:8000/api/v1/health"
                className="rounded-full bg-violet-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-800"
              >
                Check backend health
              </a>
              <a
                href="https://github.com/OMCHOKSI108/sank"
                className="rounded-full border border-slate-300 px-5 py-3 text-sm font-semibold text-slate-700 transition hover:border-slate-500"
              >
                View project
              </a>
            </div>
          </section>

          <aside className="rounded-3xl bg-slate-950 p-8 text-white shadow-2xl shadow-violet-200">
            <Image src="/logo.png" alt="Sank" width={96} height={96} className="mb-8" />
            <p className="text-sm font-medium uppercase tracking-[0.2em] text-violet-300">One intelligent layer</p>
            <h2 className="mt-4 text-3xl font-semibold leading-tight">Secure answers. Authorized actions.</h2>
            <ul className="mt-8 space-y-4 text-sm text-slate-300">
              <li>Permission-aware knowledge retrieval</li>
              <li>Multi-channel AI conversations</li>
              <li>Governed MCP tool execution</li>
            </ul>
          </aside>
        </div>
      </main>
    </div>
  );
}
