// Clearstreak App Store screenshots (6.9", 1320x2868, opaque RGB).
// Usage: node scripts/store-screenshots.js [baseUrl]
//   (default http://localhost:8092; start `npx expo start --web --port 8092` first; needs playwright + python3 Pillow)
// Idempotent: overwrites store/screenshots/*.png. Also writes a preview strip to the scratchpad.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const BASE = process.argv[2] || 'http://localhost:8092';
const APP = path.join(__dirname, '..');
const OUT = path.join(APP, 'store/screenshots');
const PREVIEW = path.join(require('os').tmpdir(), 'clearstreak-store-preview.png');
const SERIF = fs.readFileSync(path.join(APP, 'node_modules/@expo-google-fonts/instrument-serif/400Regular/InstrumentSerif_400Regular.ttf')).toString('base64');

const DAY = 86400000;
const SCREEN = { width: 402, height: 874 }; // iPhone Pro Max-class logical size
const STATUS_BAR = 54; // pt; drawn in the frame since the web preview has no safe area
const VIEW = { width: SCREEN.width, height: SCREEN.height - STATUS_BAR };

function seededState() {
  const now = Date.now();
  const triggers = ['Stress', 'After meals', 'Social', 'Coffee', 'Stress', 'Stress', 'Coffee', 'After meals', 'Driving', 'Stress'];
  const hours = [8, 13, 19, 20, 21, 9, 22, 18, 20, 7];
  const urges = triggers.map((t, i) => {
    const d = new Date(now - (i + 1) * DAY * 1.2);
    d.setHours(hours[i]);
    return { id: 'u' + i, at: d.getTime(), intensity: 3, trigger: t, resisted: i !== 6 };
  });
  return {
    state: {
      onboarded: true,
      profile: { habit: 'vaping', customName: '', frequency: 'many-daily', costPerWeek: 50, minutesPerDay: 60, reasons: ['My health', 'More money', 'Better sleep'], goalDays: 30 },
      startAt: now - (12 * DAY + 7 * 3600e3 + 23 * 60e3),
      bestStreakMs: 12 * DAY,
      urges,
      relapses: [{ id: 'r1', at: now - 13 * DAY, trigger: 'Social', note: 'Leave the party earlier next time.', streakMs: 4 * DAY }],
      settings: { remindersOn: true, reminderHour: 21, lockEnabled: false },
      reviewPromptedAt: now,
    },
    version: 1,
  };
}

function wallState() {
  const now = Date.now();
  const PH = JSON.parse(fs.readFileSync(path.join(__dirname, 'wall-photos.json'), 'utf8'));
  const photo = (key) => PH[key]; // small generated landscape JPEGs (data URIs work for wall photos on web)
  return {
    state: {
      entries: [
        { id: 'w1', kind: 'photo', file: photo('a'), aspect: 480 / 600, caption: 'Mornings like this', createdAt: now - 1 * DAY },
        { id: 'w2', kind: 'note', text: 'I want to run with Maya without stopping to catch my breath.', createdAt: now - 2 * DAY },
        { id: 'w3', kind: 'note', text: '$2,600 a year. That is the trip to Lisbon.', createdAt: now - 3 * DAY },
        { id: 'w4', kind: 'photo', file: photo('b'), aspect: 480 / 600, caption: 'Breathing easy', createdAt: now - 4 * DAY },
        { id: 'w5', kind: 'note', text: 'Proving to myself I can.', createdAt: now - 5 * DAY },
      ],
    },
    version: 1,
  };
}

const SHOTS = [
  { file: '1-today', title: 'Let go,<br/>one day at a time.', sub: 'Your streak, counted to the second.', seeded: true, go: async () => {} },
  {
    file: '2-sos',
    title: 'Breathe through<br/>any craving.',
    sub: 'A calm minute when the urge hits.',
    seeded: true,
    go: async (p) => {
      await p.getByText('I feel an urge', { exact: true }).click();
      await p.waitForTimeout(2600); // mid "Breathe in" / "Hold"
    },
  },
  {
    file: '3-progress',
    title: 'See what<br/>moves you.',
    sub: 'Milestones, patterns and triggers.',
    seeded: true,
    go: async (p) => {
      await p.getByText('Progress', { exact: true }).first().click();
    },
  },
  {
    file: '4-why',
    title: 'Remember<br/>why you started.',
    sub: 'Photos and notes that keep you going.',
    seeded: true,
    go: async (p) => {
      await p.getByText('Why', { exact: true }).first().click();
      await p.waitForTimeout(1500);
    },
  },
  {
    file: '5-plan',
    title: 'A plan<br/>that’s yours.',
    sub: 'Private. Nothing leaves your iPhone.',
    seeded: false,
    go: async (p) => {
      const c = async (t) => {
        await p.getByText(t, { exact: true }).first().click();
        await p.waitForTimeout(550); // single-choice questions auto-advance after ~260ms
      };
      await c('Begin');
      await c('Vaping');
      await c('Several times a day');
      await c('$50');
      await c('1 hour');
      await c('My health');
      await c('More money');
      await c('Better sleep');
      await c('Continue');
      await c('Starting today');
      await c('90 days');
      await c('Not now');
      await p.waitForTimeout(2800); // "Preparing your plan"
    },
  },
];

async function waitForServer() {
  for (let i = 0; i < 90; i++) {
    try {
      const r = await fetch(BASE);
      if (r.ok) return;
    } catch {}
    await new Promise((r) => setTimeout(r, 2000));
  }
  throw new Error(`Dev server not reachable at ${BASE}`);
}

async function capture(browser, shot) {
  const ctx = await browser.newContext({ viewport: VIEW, deviceScaleFactor: 3, colorScheme: 'light' });
  const p = await ctx.newPage();
  if (shot.seeded) await p.addInitScript(([v, w]) => { localStorage.setItem('clearstreak-v1', v); localStorage.setItem('clearstreak-wall-v1', w); }, [JSON.stringify(seededState()), JSON.stringify(wallState())]);
  await p.goto(BASE);
  await p.waitForFunction(() => document.body.innerText.trim().length > 0, null, { timeout: 60000 });
  await p.waitForTimeout(1500);
  if (shot.seeded) {
    await p.getByText(/^(Start my free week|Continue)$/).first().click(); // dev-only paywall unlock
    await p.waitForTimeout(1200);
  }
  await shot.go(p);
  // The web preview renders native tabs as a top tablist; iOS draws them natively at the bottom.
  await p.addStyleTag({ content: '[role="tablist"]{display:none!important}' });
  await p.waitForTimeout(700);
  const buf = await p.screenshot();
  await ctx.close();
  return buf.toString('base64');
}

function frame(shot, b64) {
  return `<!doctype html><html><head><style>
    @font-face { font-family: 'Instrument Serif'; src: url(data:font/ttf;base64,${SERIF}) format('truetype'); }
    html,body { margin:0; width:1320px; height:2868px; overflow:hidden; }
    body { background: linear-gradient(180deg,#F7F5F0 0%,#EFECE5 100%); -webkit-font-smoothing: antialiased; }
    .t { font-family:'Instrument Serif',serif; color:#1C1C1A; font-size:128px; line-height:1.02; letter-spacing:-1.5px; text-align:center; margin-top:190px; }
    .s { font-family:-apple-system,'Inter',sans-serif; color:#6F6B64; font-size:44px; line-height:1.3; text-align:center; margin-top:36px; }
    .dev { position:absolute; left:50%; top:730px; transform:translateX(-50%); width:920px; padding:16px; border-radius:128px; background:#1C1C1A;
           box-shadow: 0 2px 0 rgba(255,255,255,.08) inset, 0 50px 110px rgba(28,28,26,.20), 0 12px 30px rgba(28,28,26,.10); }
    .scr { border-radius:112px; overflow:hidden; display:block; }
    .scr img { width:100%; display:block; }
    .sb { position:relative; height:${(STATUS_BAR * 888) / SCREEN.width}px; background:#F5F3EE; display:flex; align-items:center; justify-content:space-between; padding:0 70px 0 96px; box-sizing:border-box; }
    .time { font-family:-apple-system,'Inter',sans-serif; font-weight:600; font-size:38px; color:#1C1C1A; letter-spacing:-0.3px; }
    .island { position:absolute; left:50%; top:24px; transform:translateX(-50%); width:278px; height:82px; border-radius:41px; background:#0B0B0A; }
    .icons { display:flex; align-items:center; gap:12px; }
  </style></head><body>
    <div class="t">${shot.title}</div>
    <div class="s">${shot.sub}</div>
    <div class="dev"><div class="scr">
      <div class="sb">
        <span class="time">9:41</span>
        <span class="island"></span>
        <span class="icons">
          <svg width="40" height="26" viewBox="0 0 18 12"><rect x="0" y="8" width="3" height="4" rx="1" fill="#1C1C1A"/><rect x="5" y="5.5" width="3" height="6.5" rx="1" fill="#1C1C1A"/><rect x="10" y="3" width="3" height="9" rx="1" fill="#1C1C1A"/><rect x="15" y="0" width="3" height="12" rx="1" fill="#1C1C1A"/></svg>
          <svg width="36" height="26" viewBox="0 0 16 12"><path d="M8 11.5 5.6 9a3.4 3.4 0 0 1 4.8 0z M3.4 6.8a6.5 6.5 0 0 1 9.2 0l-1.4 1.4a4.5 4.5 0 0 0-6.4 0z M1.2 4.6a9.6 9.6 0 0 1 13.6 0l-1.4 1.4a7.6 7.6 0 0 0-10.8 0z" fill="#1C1C1A"/></svg>
          <svg width="60" height="28" viewBox="0 0 27 13"><rect x="0.5" y="0.5" width="23" height="12" rx="3.5" fill="none" stroke="#1C1C1A" opacity=".4"/><rect x="2" y="2" width="20" height="9" rx="2" fill="#1C1C1A"/><path d="M25 4.5v4a2 2 0 0 0 0-4z" fill="#1C1C1A" opacity=".4"/></svg>
        </span>
      </div>
      <img src="data:image/png;base64,${b64}"/>
    </div></div>
  </body></html>`;
}

(async () => {
  await waitForServer();
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  // Warm the bundler so the first capture doesn't race a cold build.
  { const p = await browser.newPage(); await p.goto(BASE); await p.waitForTimeout(8000); await p.close(); }
  const files = [];
  for (const shot of SHOTS) {
    const b64 = await capture(browser, shot);
    const page = await browser.newPage({ viewport: { width: 1320, height: 2868 }, deviceScaleFactor: 1 });
    await page.setContent(frame(shot, b64), { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(200);
    const file = path.join(OUT, `${shot.file}.png`);
    await page.screenshot({ path: file, omitBackground: false });
    await page.close();
    files.push(file);
    console.log('wrote', file);
  }
  await browser.close();
  // Normalize to opaque RGB (App Store rejects alpha) and build a preview strip.
  execFileSync('python3', ['-I', '-c', `
import sys
from PIL import Image
fs=sys.argv[2:]
ims=[]
for f in fs:
    im=Image.open(f).convert('RGB'); im.save(f); ims.append(im.resize((330,717), Image.LANCZOS))
out=Image.new('RGB',(330*len(ims)+10*(len(ims)-1),717),'#999')
for i,im in enumerate(ims): out.paste(im,(i*340,0))
out.save(sys.argv[1])
`, PREVIEW, ...files]);
  console.log('preview', PREVIEW);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
