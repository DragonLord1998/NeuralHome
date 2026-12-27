// Opens the demo page in a Chromium with WebGPU, without a window. Needs Playwright (npm install playwright) and Python for serve.py.
//   CHROMIUM  a browser of your own instead of the one Playwright brings
//   PYTHON    how Python is called (default: python3)
const { spawn } = require('node:child_process'),
  path = require('node:path'),
  { chromium } = require(process.env.PLAYWRIGHT || 'playwright');

exports.open = async (width = 960, height = 600, query = '') => {
  const server = spawn(process.env.PYTHON || 'python3', [path.join(__dirname, '..', 'serve.py'), '0'], { stdio: ['ignore', 'pipe', 'inherit'] });
  const address = await new Promise((done, fail) => {
    server.stdout.on('data', (d) => done(String(d).match(/http:\S+/)[0]));
    server.on('exit', () => fail(Error('serve.py ended')));
  });
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || undefined,
    headless: true,
    args: ['--headless=new', '--no-sandbox', '--enable-unsafe-webgpu', '--enable-features=Vulkan', '--use-angle=vulkan'],
  });
  const page = await browser.newPage({ viewport: { width, height }, hasTouch: true }),
    wrong = [];
  page.on('pageerror', (e) => wrong.push(e.message));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && wrong.push(m.text()));
  await page.goto(address + query);
  await page.waitForFunction(() => window.demo || document.querySelector('.wrong'), null, { timeout: 90000 });
  const close = async () => {
    await browser.close();
    server.kill();
  };
  return { page, wrong, close };
};
