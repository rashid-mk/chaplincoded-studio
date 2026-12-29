import { useEffect, useMemo, useRef, useState } from 'react';

type Post = {
  id: string;
  day: number | null;
  slot: number;
  date: string;
  weekday: string;
  time: string;
  iso: string;
  utc: string;
  label: string;
  slotName: string;
  quote: string;
  highlight?: string;
  caption: string;
  alt: string;
  image: string;
  style: string;
  scene: string;
  status: string;
};

type FeedDay = {
  day: number;
  date: string;
  weekday: string;
  posts: Post[];
};

type Feed = {
  brand: { name: string; handle: string; tagline: string; bio: string };
  timezone: string;
  campaignStart: string;
  generatedAt: string;
  slots: { index: number; time: string; label: string; name: string }[];
  days: FeedDay[];
  posts: Post[];
};

type Live = { days: Record<string, Post[]> };
type DayView = FeedDay & { index: number };

const BASE = import.meta.env.BASE_URL || './';

function asset(path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  return BASE + path.replace(/^\/+/, '');
}

function parseDay(iso: string): Date {
  return new Date(`${iso}T12:00:00Z`);
}

function shortDate(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }).format(parseDay(iso));
}

function shortWeekday(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', { weekday: 'short', timeZone: 'UTC' }).format(parseDay(iso));
}

function longWeekday(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', { weekday: 'long', timeZone: 'UTC' }).format(parseDay(iso));
}

function dayNumber(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', { day: 'numeric', timeZone: 'UTC' }).format(parseDay(iso));
}

function monthShort(iso: string): string {
  return new Intl.DateTimeFormat('en-GB', { month: 'short', timeZone: 'UTC' }).format(parseDay(iso));
}

function dateKeyInTimezone(timeZone: string): string {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date());
  const pick = (type: string) => parts.find((p) => p.type === type)?.value ?? '';
  return `${pick('year')}-${pick('month')}-${pick('day')}`;
}

async function writeClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      ta.remove();
      return ok;
    } catch {
      return false;
    }
  }
}

function downloadText(filename: string, text: string): void {
  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function captionPreview(caption: string): string {
  const paragraphs = caption.split('\n\n').map((p) => p.trim()).filter(Boolean);
  const body = paragraphs.find((p) => !p.startsWith('#')) ?? paragraphs[0] ?? '';
  return body;
}

type IconName = 'copy' | 'check' | 'download' | 'arrow' | 'close' | 'expand' | 'clock' | 'play' | 'heart';

function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  const common = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.8,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true,
  };
  switch (name) {
    case 'copy':
      return (
        <svg {...common}>
          <rect x="9" y="9" width="11" height="11" rx="2" />
          <path d="M5 15V6a2 2 0 0 1 2-2h9" />
        </svg>
      );
    case 'check':
      return (
        <svg {...common}>
          <path d="m20 6-11 11-5-5" />
        </svg>
      );
    case 'download':
      return (
        <svg {...common}>
          <path d="M12 3v12" />
          <path d="m7 10 5 5 5-5" />
          <path d="M5 21h14" />
        </svg>
      );
    case 'arrow':
      return (
        <svg {...common}>
          <path d="M7 17 17 7" />
          <path d="M8 7h9v9" />
        </svg>
      );
    case 'close':
      return (
        <svg {...common}>
          <path d="m6 6 12 12M18 6 6 18" />
        </svg>
      );
    case 'expand':
      return (
        <svg {...common}>
          <path d="M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5" />
        </svg>
      );
    case 'clock':
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
      );
    case 'play':
      return (
        <svg {...common}>
          <path d="m8 5 11 7-11 7V5Z" />
        </svg>
      );
    case 'heart':
      return (
        <svg {...common}>
          <path d="M20.8 5.6a5 5 0 0 0-7.1 0L12 7.3l-1.7-1.7a5 5 0 1 0-7.1 7.1L12 21l8.8-8.3a5 5 0 0 0 0-7.1Z" />
        </svg>
      );
  }
}

function PostCard({
  post,
  dayIndex,
  copied,
  onCopy,
  onOpen,
}: {
  post: Post;
  dayIndex: string;
  copied: boolean;
  onCopy: () => void;
  onOpen: () => void;
}) {
  const [imgLoaded, setImgLoaded] = useState(false);
  return (
    <article className="post-card">
      <div className="post-top">
        <div className="post-when">
          <span className="time-pill">
            <Icon name="clock" size={13} />
            {post.time}
          </span>
          <span className="post-label">{post.label}</span>
        </div>
        <a
          className="icon-btn"
          href={asset(post.image)}
          download={`chaplincoded-${post.id}.jpg`}
          aria-label={`Download image for ${post.label} at ${post.time}`}
          title="Download JPG"
        >
          <Icon name="download" size={17} />
        </a>
      </div>

      <button className="post-media" onClick={onOpen} aria-label={`Open ${post.label} post from day ${dayIndex}`}>
        {!imgLoaded && <span className="img-skeleton" aria-hidden="true" />}
        <img
          src={asset(post.image)}
          alt={post.alt}
          loading="eager"
          decoding="async"
          onLoad={() => setImgLoaded(true)}
          className={imgLoaded ? 'is-loaded' : ''}
        />
        <span className="open-hint">
          <Icon name="expand" size={15} />
          View post
        </span>
      </button>

      <div className="post-body">
        <p className="post-quote">{post.quote}</p>
        <p className="post-caption">{captionPreview(post.caption)}</p>
        <div className="post-actions">
          <button className={`btn btn-copy ${copied ? 'is-copied' : ''}`} onClick={onCopy}>
            <Icon name={copied ? 'check' : 'copy'} size={15} />
            {copied ? 'Copied' : 'Copy caption'}
          </button>
          <button className="btn btn-ghost" onClick={onOpen}>
            Details
            <Icon name="arrow" size={15} />
          </button>
        </div>
      </div>
    </article>
  );
}

function App() {
  const [feed, setFeed] = useState<Feed | null>(null);
  const [live, setLive] = useState<Live>({ days: {} });
  const [selectedDate, setSelectedDate] = useState('');
  const [activePostId, setActivePostId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [copiedAll, setCopiedAll] = useState(false);
  const [loadError, setLoadError] = useState('');
  const copyTimer = useRef<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const feedRes = await fetch(`${BASE}data/feed.json`, { cache: 'no-store' });
        if (!feedRes.ok) throw new Error(`feed.json returned ${feedRes.status}`);
        const feedData: Feed = await feedRes.json();
        let liveData: Live = { days: {} };
        try {
          const liveRes = await fetch(`${BASE}data/live.json`, { cache: 'no-store' });
          if (liveRes.ok) {
            const parsed = await liveRes.json();
            if (parsed && typeof parsed === 'object' && parsed.days) liveData = parsed;
          }
        } catch {
          // Live days are optional; the curated week still works.
        }
        if (cancelled) return;
        setFeed(feedData);
        setLive(liveData);
        const dates = new Set(feedData.days.map((d) => d.date));
        Object.keys(liveData.days ?? {}).forEach((d) => dates.add(d));
        const today = dateKeyInTimezone(feedData.timezone);
        setSelectedDate(dates.has(today) ? today : feedData.campaignStart);
      } catch (err) {
        if (!cancelled) setLoadError(err instanceof Error ? err.message : 'Could not load the feed.');
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const days: DayView[] = useMemo(() => {
    if (!feed) return [];
    const map = new Map<string, FeedDay>();
    feed.days.forEach((d) => map.set(d.date, d));
    Object.entries(live.days ?? {}).forEach(([date, posts]) => {
      if (!map.has(date) && Array.isArray(posts) && posts.length > 0) {
        map.set(date, { day: 0, date, weekday: posts[0].weekday || shortWeekday(date), posts });
      }
    });
    return Array.from(map.values())
      .sort((a, b) => a.date.localeCompare(b.date))
      .map((d, i) => ({ ...d, index: i + 1 }));
  }, [feed, live]);

  const todayKey = feed ? dateKeyInTimezone(feed.timezone) : '';
  const activeDay = days.find((d) => d.date === selectedDate) ?? days[0];
  const activePost = useMemo(() => {
    if (!activePostId) return null;
    for (const d of days) {
      const found = d.posts.find((p) => p.id === activePostId);
      if (found) return { post: found, day: d };
    }
    return null;
  }, [activePostId, days]);

  useEffect(() => {
    if (!activePost) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setActivePostId(null);
    };
    document.addEventListener('keydown', onKey);
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = previous;
    };
  }, [activePost]);

  useEffect(() => {
    return () => {
      if (copyTimer.current) window.clearTimeout(copyTimer.current);
    };
  }, []);

  const flashCopied = (key: string) => {
    if (copyTimer.current) window.clearTimeout(copyTimer.current);
    setCopiedId(key);
    copyTimer.current = window.setTimeout(() => setCopiedId((cur) => (cur === key ? null : cur)), 1800);
  };

  const copyOne = async (post: Post) => {
    const ok = await writeClipboard(post.caption);
    if (ok) flashCopied(post.id);
  };

  const copyAllForDay = async (day: DayView) => {
    const text = day.posts
      .map((p) => `POST ${p.slot + 1} · ${p.time} · ${p.label}\n${p.caption}\n\nALT TEXT\n${p.alt}`)
      .join('\n\n' + '—'.repeat(24) + '\n\n');
    const ok = await writeClipboard(text);
    if (ok) {
      setCopiedAll(true);
      window.setTimeout(() => setCopiedAll(false), 1800);
    }
  };

  const downloadAllForDay = (day: DayView) => {
    const text = day.posts
      .map((p) => `POST ${p.slot + 1} · ${p.time} · ${p.label}\n${p.caption}\n\nALT TEXT\n${p.alt}`)
      .join('\n\n' + '='.repeat(48) + '\n\n');
    downloadText(`chaplincoded-${day.date}-captions.txt`, text);
  };

  const selectDay = (date: string) => {
    setSelectedDate(date);
    setCopiedAll(false);
  };

  if (loadError) {
    return (
      <div className="state-screen">
        <div className="state-card">
          <span className="brand-dot" />
          <h1>Could not open the studio.</h1>
          <p>{loadError}</p>
          <p className="state-hint">Run <code>npm run render</code> to rebuild the feed, then reload.</p>
        </div>
      </div>
    );
  }

  if (!feed || !activeDay) {
    return (
      <div className="state-screen">
        <div className="loader">
          <span className="loader-dot" />
          <span>Warming up today&apos;s drop…</span>
        </div>
      </div>
    );
  }

  const tzLabel = feed.timezone === 'Asia/Kolkata' ? 'IST' : feed.timezone;
  const dayIdx = String(activeDay.index).padStart(2, '0');
  const isToday = activeDay.date === todayKey;
  const firstTime = activeDay.posts[0]?.time ?? '07:00';
  const lastTime = activeDay.posts[activeDay.posts.length - 1]?.time ?? '21:30';
  const totalQueued = feed.posts.length;
  const liveDaysCount = Object.keys(live.days ?? {}).length;

  return (
    <div className="app" id="top">
      <div className="ambient ambient-one" aria-hidden="true" />
      <div className="ambient ambient-two" aria-hidden="true" />

      <header className="topbar">
        <a className="brand" href="#top" aria-label="Chaplincoded Studio home">
          <span className="brand-dot" />
          <span className="brand-name">chaplincoded</span>
          <span className="brand-sub">studio</span>
        </a>
        <nav className="nav" aria-label="Sections">
          <a href="#today">Today</a>
          <a href="#automate">Automation</a>
        </nav>
        <div className="review-pill" title="This preview does not publish to Instagram. Posting is done by the automation or by hand.">
          <span className="review-dot" />
          Review mode
        </div>
      </header>

      <main>
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-copy">
            <p className="eyebrow">
              <span className="eyebrow-line" />
              A daily drop for {feed.brand.handle}
            </p>
            <h1 id="hero-title">
              The Tramp, your blunt
              <br />
              <span className="accent-serif">modern life coach.</span>
            </h1>
            <p className="lede">
              Six daily reminders about motivation, self-improvement, peace and better habits. Real Chaplin lines and
              new Tramp notes, with Charlie&apos;s real face on every post and a caption you would send to a friend at 2 a.m.
            </p>
            <div className="hero-points">
              <span>
                <i>01</i> Real quotes and new Tramp notes
              </span>
              <span>
                <i>02</i> The Tramp on every post
              </span>
              <span>
                <i>03</i> Built for the daily scroll
              </span>
            </div>
            <div className="hero-cta">
              <a className="btn btn-primary btn-lg" href="#today">
                See today&apos;s six
                <Icon name="arrow" size={17} />
              </a>
              <a className="btn btn-outline btn-lg" href="#automate">
                How automation works
              </a>
            </div>
          </div>

          <aside className="drop-ticket" aria-label={`Day ${dayIdx} summary`}>
            <div className="ticket-top">
              <span>DROP {dayIdx}</span>
              <span className="ticket-ready">
                <i />
                READY
              </span>
            </div>
            <div className="ticket-number">
              <strong>{String(activeDay.posts.length).padStart(2, '0')}</strong>
              <span>
                posts
                <br />
                queued
              </span>
            </div>
            <p className="ticket-line">Motivation. Self-help. Better days. Every day.</p>
            <div className="ticket-rule" />
            <dl className="ticket-meta">
              <div>
                <dt>Date</dt>
                <dd>
                  {activeDay.weekday}, {shortDate(activeDay.date)}
                </dd>
              </div>
              <div>
                <dt>First post</dt>
                <dd>
                  {firstTime} {tzLabel}
                </dd>
              </div>
              <div>
                <dt>Last post</dt>
                <dd>
                  {lastTime} {tzLabel}
                </dd>
              </div>
              <div>
                <dt>Format</dt>
                <dd>4:5 JPEG · 1080 × 1350</dd>
              </div>
            </dl>
            <div className="ticket-foot">
              <span>{totalQueued + liveDaysCount * 6} posts in the pipeline</span>
              <span className="ticket-star">✦</span>
              <span>{days.length}-day view</span>
            </div>
          </aside>
        </section>

        <section className="queue-section" id="today" aria-labelledby="queue-title">
          <div className="section-head">
            <div>
              <p className="eyebrow">
                <span className="eyebrow-line" />
                The queue · {activeDay.weekday}, {shortDate(activeDay.date)}
              </p>
              <h2 id="queue-title">{isToday ? 'Today’s six' : 'The next six'}</h2>
            </div>
            <div className="head-actions">
              <button className="btn btn-outline" onClick={() => copyAllForDay(activeDay)}>
                <Icon name={copiedAll ? 'check' : 'copy'} size={16} />
                {copiedAll ? 'All copied' : 'Copy all captions'}
              </button>
              <button className="btn btn-outline" onClick={() => downloadAllForDay(activeDay)}>
                <Icon name="download" size={16} />
                Download .txt
              </button>
            </div>
          </div>

          <div className="day-strip" role="tablist" aria-label="Choose a day">
            {days.map((d) => {
              const selected = d.date === activeDay.date;
              return (
                <button
                  key={d.date}
                  role="tab"
                  aria-selected={selected}
                  className={`day-chip ${selected ? 'is-active' : ''}`}
                  onClick={() => selectDay(d.date)}
                >
                  <span className="chip-top">
                    DAY {String(d.index).padStart(2, '0')}
                    {d.date === todayKey && <em>Today</em>}
                  </span>
                  <span className="chip-date">
                    <strong>{dayNumber(d.date)}</strong>
                    <span>
                      {monthShort(d.date)}
                      <small>{shortWeekday(d.date)}</small>
                    </span>
                  </span>
                  <span className="chip-dots" aria-hidden="true">
                    {d.posts.map((p) => (
                      <i key={p.id} />
                    ))}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="slot-rail" aria-label="Posting times">
            {feed.slots.map((slot) => (
              <div className="slot-step" key={slot.index}>
                <span className="slot-time">{slot.time}</span>
                <span className="slot-name">{slot.label}</span>
              </div>
            ))}
          </div>

          <div className="post-grid">
            {activeDay.posts.map((post) => (
              <PostCard
                key={post.id}
                post={post}
                dayIndex={dayIdx}
                copied={copiedId === post.id}
                onCopy={() => copyOne(post)}
                onOpen={() => setActivePostId(post.id)}
              />
            ))}
          </div>

          <div className="queue-note">
            <span className="queue-note-icon">
              <Icon name="heart" size={16} />
            </span>
            <p>
              <strong>Posting order:</strong> start at {firstTime} {tzLabel}. Keep each post at least two hours apart.
              Reply to the first comments for the first hour, then share the best one to your Story.
            </p>
          </div>
        </section>

        <section className="automation" id="automate" aria-labelledby="automation-title">
          <div className="automation-head">
            <div>
              <p className="eyebrow">
                <span className="eyebrow-line" />
                The automation
              </p>
              <h2 id="automation-title">
                Built to run
                <br />
                <span className="accent-serif">while you sleep.</span>
              </h2>
            </div>
            <p className="automation-lede">
              The same pipeline that made this drop runs every day. It takes six reminders from the Tramp bank, renders
              the posts, checks them against Instagram&apos;s limits, then publishes through the official Instagram API
              at the six scheduled times.
            </p>
          </div>

          <ol className="automation-steps">
            <li>
              <span className="step-no">01</span>
              <div className="step-icon">
                <Icon name="play" size={22} />
              </div>
              <h3>Make</h3>
              <p>
                A local renderer pairs each reminder with a real public-domain Charlie Chaplin film still, then lays crisp
                modern type on a 1080 × 1350 JPEG. Real quotes keep their source. New Tramp lines are marked as
                originals. Captions and alt text come attached.
              </p>
            </li>
            <li>
              <span className="step-no">02</span>
              <div className="step-icon">
                <Icon name="check" size={22} />
              </div>
              <h3>Check</h3>
              <p>
                Every file is tested for format, shape, size, caption length and the five-hashtag cap before it can
                join the queue.
              </p>
            </li>
            <li>
              <span className="step-no">03</span>
              <div className="step-icon">
                <Icon name="arrow" size={22} />
              </div>
              <h3>Post</h3>
              <p>
                At 07:00, 10:00, 12:30, 16:00, 19:00 and 21:30 IST, the publisher sends the next due post to
                @chaplincoded. It records each published post and never posts the same one twice.
              </p>
            </li>
          </ol>

          <div className="setup-card">
            <div className="setup-title">
              <p className="eyebrow">
                <span className="eyebrow-line" />
                To go live
              </p>
              <h3>Connect the account once. Then it runs.</h3>
              <span className="setup-status">
                <i />
                Not connected yet
              </span>
            </div>
            <ol className="setup-list">
              <li>
                <span>01</span>
                <p>
                  In Instagram, switch <b>@chaplincoded</b> to a free <b>Creator</b> account. Then make a Meta app with{' '}
                  <b>Instagram API with Instagram Login</b> and generate a token with{' '}
                  <code>instagram_business_basic</code> and <code>instagram_business_content_publish</code>.
                </p>
              </li>
              <li>
                <span>02</span>
                <p>
                  Put the site on a public HTTPS address. Add <code>IG_USER_ID</code>, <code>IG_ACCESS_TOKEN</code> and{' '}
                  <code>PUBLIC_BASE_URL</code> as repository secrets. Meta fetches each image from{' '}
                  <code>/posts/&lt;id&gt;.jpg</code>.
                </p>
              </li>
              <li>
                <span>03</span>
                <p>
                  Push the repo and enable GitHub Pages. The included workflow publishes due posts every 15 minutes.
                  After the first week, it rotates the curated Tramp reminders in weekly sets.
                </p>
              </li>
            </ol>
            <p className="setup-foot">
              Full setup, token refresh and testing steps are in <code>README.md</code>. Never paste tokens into chat or
              commit them to a file.
            </p>
          </div>
        </section>
      </main>

      <footer className="footer">
        <div className="footer-brand">
          <span className="brand-dot" />
          <span>chaplincoded</span>
          <small>The Tramp, remixed for modern life.</small>
        </div>
        <p>Real quotes by Charlie Chaplin. Original Tramp lines by Chaplincoded. Real public-domain Charlie Chaplin film stills. Not affiliated with the Chaplin family or any official page.</p>
        <a href="#top" className="footer-top">
          Back to top
          <Icon name="arrow" size={14} />
        </a>
      </footer>

      {activePost && (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) setActivePostId(null);
          }}
        >
          <div className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
            <button className="modal-close" onClick={() => setActivePostId(null)} aria-label="Close post preview">
              <Icon name="close" size={19} />
            </button>
            <div className="modal-media">
              <img src={asset(activePost.post.image)} alt={activePost.post.alt} />
            </div>
            <div className="modal-info">
              <p className="eyebrow">
                <span className="eyebrow-line" />
                Day {String(activePost.day.index).padStart(2, '0')} · {activePost.post.time} {tzLabel} ·{' '}
                {activePost.post.label}
              </p>
              <h2 id="modal-title">{activePost.post.quote}</h2>

              <div className="modal-block">
                <div className="modal-block-head">
                  <span>Caption</span>
                  <button
                    className={`mini-copy ${copiedId === activePost.post.id ? 'is-copied' : ''}`}
                    onClick={() => copyOne(activePost.post)}
                  >
                    <Icon name={copiedId === activePost.post.id ? 'check' : 'copy'} size={14} />
                    {copiedId === activePost.post.id ? 'Copied' : 'Copy caption'}
                  </button>
                </div>
                <p className="caption-full">{activePost.post.caption}</p>
              </div>

              <div className="modal-block">
                <div className="modal-block-head">
                  <span>Alt text</span>
                </div>
                <p className="alt-text">{activePost.post.alt}</p>
              </div>

              <div className="modal-actions">
                <button className="btn btn-primary" onClick={() => copyOne(activePost.post)}>
                  <Icon name={copiedId === activePost.post.id ? 'check' : 'copy'} size={16} />
                  {copiedId === activePost.post.id ? 'Caption copied' : 'Copy caption'}
                </button>
                <a
                  className="btn btn-outline"
                  href={asset(activePost.post.image)}
                  download={`chaplincoded-${activePost.post.id}.jpg`}
                >
                  <Icon name="download" size={16} />
                  Download JPG
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
