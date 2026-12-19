const { chromium } = require('playwright-core');
const http = require('node:http'),
  fs = require('node:fs/promises'),
  path = require('node:path');
const root = path.resolve(__dirname, '../app/src/main/assets/menu');
async function phone(width = 960, height = 540) {
  const mime = {
    '.html': 'text/html',
    '.js': 'application/javascript',
    '.css': 'text/css',
    '.ttf': 'font/ttf',
    '.webp': 'image/webp',
    '.mp4': 'video/mp4',
    '.jpg': 'image/jpeg',
    '.mp3': 'audio/mpeg',
    '.json': 'application/json',
    '.txt': 'text/plain',
  };
  const server = http.createServer(async (req, res) => {
    try {
      const p = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
      const file = path.resolve(root, '.' + (p === '/' ? '/index.html' : p));
      if (!file.startsWith(root + path.sep)) throw Error();
      const bytes = await fs.readFile(file);
      res.writeHead(200, { 'Content-Type': mime[path.extname(file)] });
      res.end(bytes);
    } catch (_) {
      res.writeHead(404);
      res.end();
    }
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  let browser;
  try {
    browser = await chromium.launch({
      executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome',
      args: ['--no-sandbox', '--disable-gpu'],
    });
  } catch (e) {
    server.close();
    throw e;
  }
  const page = await browser.newPage({ viewport: { width, height }, hasTouch: true, deviceScaleFactor: 1 });
  const url = 'http://127.0.0.1:' + server.address().port + '/';
  async function launch() {
    await page.goto(url);
    await page.locator('#boot').waitFor({ state: 'hidden', timeout: 7000 });
    await page.evaluate(() => document.fonts.ready);
  }
  return {
    page,
    launch,
    url,
    close: async () => {
      await browser.close();
      await new Promise((r) => server.close(r));
    },
  };
}
module.exports = { phone };
