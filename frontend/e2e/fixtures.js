import { test as base, expect } from '@playwright/test';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, extname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

// Sandbox mode: the Muse runtime's sandboxed Chromium runs in an isolated
// network namespace and cannot reach 127.0.0.1 servers (ERR_CONNECTION_REFUSED
// even though curl works). When that Chromium is in use, intercept requests
// in Node instead: serve the production build from disk (SPA fallback) and
// proxy API calls to the real backend. On a normal dev machine (Playwright's
// own Chromium) nothing is intercepted and vite preview serves the app.
const here = dirname(fileURLToPath(import.meta.url));
const BUILD_DIR = resolve(here, '../build');
const SANDBOX_CHROMIUM = '/opt/hatch/bin/hatch-chromium-sandbox';
export const INTERCEPT = process.env.E2E_INTERCEPT === '1'
  || (process.env.E2E_INTERCEPT !== '0' && existsSync(SANDBOX_CHROMIUM)
    && !process.env.PLAYWRIGHT_CHROMIUM_PATH);

const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.woff': 'font/woff',
  '.woff2': 'font/woff2', '.map': 'application/json', '.txt': 'text/plain',
};

async function installRoutes(page) {
  await page.route('**/*', async (route) => {
    const request = route.request();
    let url;
    try { url = new URL(request.url()); } catch { return route.abort(); }

    // API: proxy to the real local backend from Node.
    if (url.port === '5000' || url.pathname.startsWith('/api/')) {
      try {
        const headers = { ...request.headers() };
        delete headers.host;
        delete headers['content-length'];
        const response = await fetch(`http://127.0.0.1:5000${url.pathname}${url.search}`, {
          method: request.method(),
          headers,
          body: ['GET', 'HEAD'].includes(request.method())
            ? undefined : request.postDataBuffer() || undefined,
        });
        const body = Buffer.from(await response.arrayBuffer());
        const responseHeaders = {};
        response.headers.forEach((value, key) => {
          if (!['content-length', 'content-encoding', 'transfer-encoding'].includes(key)) {
            responseHeaders[key] = value;
          }
        });
        return route.fulfill({ status: response.status, headers: responseHeaders, body });
      } catch (error) {
        return route.fulfill({
          status: 502, contentType: 'application/json',
          body: JSON.stringify({ error: `E2E proxy could not reach backend: ${error.message}` }),
        });
      }
    }

    // Frontend: serve the production build with SPA fallback.
    if (url.hostname === '127.0.0.1' || url.hostname === 'localhost') {
      const filePath = resolve(BUILD_DIR, `.${decodeURIComponent(url.pathname)}`);
      if (filePath.startsWith(BUILD_DIR) && existsSync(filePath)
        && extname(filePath) && !filePath.endsWith('/')) {
        try {
          return route.fulfill({
            status: 200,
            contentType: MIME[extname(filePath)] || 'application/octet-stream',
            body: readFileSync(filePath),
          });
        } catch { /* fall through to SPA fallback */ }
      }
      return route.fulfill({
        status: 200, contentType: 'text/html',
        body: readFileSync(resolve(BUILD_DIR, 'index.html')),
      });
    }

    // External (Google Fonts etc.): not needed for E2E, abort quietly.
    return route.abort();
  });
}

export const test = base.extend({
  page: async ({ page }, use) => {
    if (INTERCEPT) await installRoutes(page);
    await use(page);
  },
});

export { expect };
