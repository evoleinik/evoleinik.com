// Vercel CLI 68 defaults middleware to the node runtime and then refuses to build it beside
// the Hugo app ("proxy_runtime_mismatch"). Pin the edge runtime it built with until 2026-12-01.
export const config = {
  matcher: ['/', '/posts/:path*'],
  runtime: 'edge',
}

export default async function middleware(request) {
  const accept = request.headers.get('accept') || ''

  if (accept.includes('text/markdown')) {
    const url = new URL(request.url)
    // Rewrite to markdown file (no redirect)
    if (url.pathname === '/') {
      url.pathname = '/index.md'
    } else {
      url.pathname = url.pathname.replace(/\/?$/, '/index.md')
    }
    // Fetch and return the markdown file directly
    return fetch(url)
  }
}
