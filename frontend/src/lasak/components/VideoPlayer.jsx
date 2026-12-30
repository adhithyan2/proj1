import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Button, Chip, EmptyState, Field, Notice, ProgressBar, TextArea, TextInput,
} from './primitives';
import {
  getLessonVideo, normalizeLessonVideo, saveLessonVideoProgress, updateLessonVideo,
} from '../services/lasakApi';

// Lesson video player (Increment 8).
//
// Sources: YouTube (privacy-enhanced youtube-nocookie embed), Vimeo embed,
// or a direct https .mp4/.webm file. Anything else is rejected client-side
// by validateVideoUrl, mirroring the expected server allowlist, and never
// rendered as an embed.
//
// Progress honesty: direct files report real position via <video> events,
// so progress auto-saves (throttled) and chapter clicks seek exactly.
// YouTube/Vimeo embeds are cross-origin: without loading each provider's
// JS SDK we cannot read the true playhead, so for embeds the position is
// the learner's own estimate (chapter clicks + a watched-seconds slider),
// saved only when they press "Save progress", and resume works via the
// embed start parameter. The UI says so rather than pretending to track.

const YOUTUBE_HOSTS = ['youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be', 'www.youtube-nocookie.com', 'youtube-nocookie.com'];
const VIMEO_HOSTS = ['vimeo.com', 'www.vimeo.com', 'player.vimeo.com'];

export function parseVideoSource(url) {
  const value = String(url || '').trim();
  if (!value) return null;
  let parsed;
  try { parsed = new URL(value); } catch { return null; }
  if (parsed.protocol !== 'https:') return null;
  const host = parsed.hostname.toLowerCase();
  if (YOUTUBE_HOSTS.includes(host)) {
    const id = host === 'youtu.be'
      ? parsed.pathname.split('/').filter(Boolean)[0]
      : parsed.searchParams.get('v')
        || parsed.pathname.match(/\/(?:embed|shorts|live)\/([\w-]+)/)?.[1];
    return id && /^[\w-]{6,}$/.test(id) ? { provider: 'youtube', id } : null;
  }
  if (VIMEO_HOSTS.includes(host)) {
    const id = parsed.pathname.match(/(\d{5,})/)?.[1];
    return id ? { provider: 'vimeo', id } : null;
  }
  if (/\.(mp4|webm)(?:\?.*)?$/i.test(value)) {
    return { provider: 'direct', id: null, url: value };
  }
  return null;
}

// Empty is valid (clears the video). Returns an error string or ''.
export function validateVideoUrl(url) {
  const value = String(url || '').trim();
  if (!value) return '';
  let parsed;
  try { parsed = new URL(value); } catch { return 'Enter a valid URL, e.g. https://www.youtube.com/watch?v=…'; }
  if (parsed.protocol !== 'https:') return 'Video URL must use https:// (http:// and other schemes are not accepted).';
  if (!parseVideoSource(value)) {
    return 'Only YouTube, Vimeo, or direct https .mp4/.webm video URLs are accepted.';
  }
  return '';
}

export const formatSeconds = (seconds) => {
  const total = Math.max(0, Math.floor(Number(seconds) || 0));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
};

const SAVE_THROTTLE_MS = 15000;

export default function VideoPlayer({
  lessonId = null,
  lesson = null,
  simulated = false,
  canEdit = false,
  fallbackText = '',
  onVideoSaved = null,
}) {
  // Seed from any video fields already on the lesson so the player renders
  // immediately; the dedicated endpoint then refreshes chapters/transcript/
  // progress when reachable.
  const [video, setVideo] = useState(() => normalizeLessonVideo(lesson || {}, lessonId));
  const [loadState, setLoadState] = useState('idle'); // idle | loading | error
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState(null);
  const [startAt, setStartAt] = useState(0);
  const [resumeDismissed, setResumeDismissed] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [showCaptions, setShowCaptions] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);
  const [editing, setEditing] = useState(false);
  const videoRef = useRef(null);
  const iframeRef = useRef(null);
  const lastSavedRef = useRef(0);
  const positionRef = useRef(0);

  const effectiveLessonId = lessonId ?? lesson?.id ?? null;

  useEffect(() => {
    const seeded = normalizeLessonVideo(lesson || {}, effectiveLessonId);
    setVideo(seeded);
    setPosition(seeded.progress?.positionSeconds || 0);
    positionRef.current = seeded.progress?.positionSeconds || 0;
    setDuration(seeded.durationSeconds);
    setStartAt(0);
    setResumeDismissed(false);
    setNotice(null);
    setEditing(false);
    if (simulated || effectiveLessonId == null) { setLoadState('idle'); return undefined; }
    let cancelled = false;
    setLoadState('loading');
    getLessonVideo(effectiveLessonId)
      .then((data) => {
        if (cancelled) return;
        setLoadState(data.simulated ? 'error' : 'idle');
        // Only replace the seed when the endpoint actually knows a video or
        // progress; otherwise keep lesson fields (endpoint may not exist yet
        // for this lesson) instead of blanking a working player.
        if (data.video.url || data.video.progress || !seeded.url) {
          setVideo((current) => ({
            ...data.video,
            url: data.video.url || current.url,
            chapters: data.video.chapters.length ? data.video.chapters : current.chapters,
            transcript: data.video.transcript || current.transcript,
            durationSeconds: data.video.durationSeconds ?? current.durationSeconds,
          }));
          if (data.video.progress) {
            setPosition(data.video.progress.positionSeconds);
            positionRef.current = data.video.progress.positionSeconds;
          }
          if (data.video.durationSeconds) setDuration(data.video.durationSeconds);
        }
      })
      .catch(() => { if (!cancelled) setLoadState('error'); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [effectiveLessonId, simulated]);

  const source = useMemo(() => parseVideoSource(video.url), [video.url]);
  const effectiveDuration = duration ?? video.durationSeconds ?? null;
  const percent = effectiveDuration > 0
    ? Math.min(100, Math.round((position / effectiveDuration) * 100))
    : (video.progress?.percent ?? null);
  const completed = Boolean(video.progress?.completed) || (percent != null && percent >= 90);
  const savedPosition = video.progress?.positionSeconds || 0;
  const showResume = !resumeDismissed && savedPosition >= 5 && !completed && startAt === 0;

  const embedSrc = useMemo(() => {
    if (!source || source.provider === 'direct') return null;
    if (source.provider === 'youtube') {
      const params = new URLSearchParams({ enablejsapi: '1', rel: '0', modestbranding: '1' });
      if (startAt > 0) params.set('start', String(Math.floor(startAt)));
      return `https://www.youtube-nocookie.com/embed/${source.id}?${params.toString()}`;
    }
    const params = new URLSearchParams({ dnt: '1' });
    return `https://player.vimeo.com/video/${source.id}?${params.toString()}${startAt > 0 ? `#t=${Math.floor(startAt)}s` : ''}`;
  }, [source, startAt]);

  const seekTo = (seconds) => {
    const target = Math.max(0, Math.floor(seconds));
    setPosition(target);
    positionRef.current = target;
    if (!source) return;
    if (source.provider === 'direct' && videoRef.current) {
      videoRef.current.currentTime = target;
      videoRef.current.play?.().catch(() => { /* autoplay may be blocked; controls remain */ });
    } else if (source.provider === 'youtube' && iframeRef.current?.contentWindow) {
      // YouTube iframe API postMessage (needs enablejsapi=1, set above).
      iframeRef.current.contentWindow.postMessage(
        JSON.stringify({ event: 'command', func: 'seekTo', args: [target, true] }),
        'https://www.youtube-nocookie.com',
      );
      iframeRef.current.contentWindow.postMessage(
        JSON.stringify({ event: 'command', func: 'playVideo', args: [] }),
        'https://www.youtube-nocookie.com',
      );
    } else if (source.provider === 'vimeo' && iframeRef.current?.contentWindow) {
      iframeRef.current.contentWindow.postMessage(
        JSON.stringify({ method: 'setCurrentTime', value: target }),
        'https://player.vimeo.com',
      );
      iframeRef.current.contentWindow.postMessage(
        JSON.stringify({ method: 'play' }),
        'https://player.vimeo.com',
      );
    }
  };

  const resume = () => {
    setResumeDismissed(true);
    if (source?.provider === 'direct') {
      seekTo(savedPosition);
    } else {
      // Embeds: reload with the start parameter — the reliable resume path
      // when the player has not initialised its postMessage API yet.
      setStartAt(savedPosition);
      setPosition(savedPosition);
      positionRef.current = savedPosition;
    }
  };

  const saveProgress = async (positionSeconds, { quiet = false } = {}) => {
    if (simulated || effectiveLessonId == null) {
      if (!quiet) {
        setNotice({
          tone: 'error',
          message: 'Simulated demo preview — video progress is not saved. Sign in with live data to save progress.',
        });
      }
      return;
    }
    if (!quiet) setSaving(true);
    try {
      const result = await saveLessonVideoProgress(effectiveLessonId, {
        positionSeconds,
        durationSeconds: effectiveDuration,
        completed: effectiveDuration > 0 && positionSeconds / effectiveDuration >= 0.9,
      });
      lastSavedRef.current = Date.now();
      setVideo((current) => ({
        ...current,
        progress: result.video.progress || {
          positionSeconds: Math.floor(positionSeconds),
          percent: result.percent,
          completed: result.percent != null && result.percent >= 90,
        },
      }));
      if (!quiet) {
        setNotice({
          tone: 'success',
          message: `Video progress saved at ${formatSeconds(positionSeconds)}${result.percent != null ? ` (${result.percent}% watched)` : ''}.`,
        });
      }
    } catch (saveError) {
      if (!quiet) {
        setNotice({ tone: 'error', message: `Could not save video progress: ${saveError?.message || 'something went wrong.'}` });
      }
    } finally {
      if (!quiet) setSaving(false);
    }
  };

  // Direct files only: throttled auto-save from real playhead events.
  const handleTimeUpdate = (event) => {
    const current = event.currentTarget.currentTime;
    setPosition(Math.floor(current));
    positionRef.current = current;
    if (!simulated && Date.now() - lastSavedRef.current >= SAVE_THROTTLE_MS) {
      lastSavedRef.current = Date.now();
      saveProgress(current, { quiet: true });
    }
  };

  useEffect(() => {
    const track = videoRef.current?.textTracks?.[0];
    if (track) track.mode = showCaptions ? 'showing' : 'hidden';
  }, [showCaptions, source]);

  const editForm = canEdit && effectiveLessonId != null && (
    <div className="tw-mt-2">
      <Button variant="ghost" onClick={() => setEditing((v) => !v)} aria-expanded={editing}>
        <i className="bi bi-pencil-square" aria-hidden="true" />
        {editing ? 'Close video editor' : video.url ? 'Edit video (trainer)' : 'Add video (trainer)'}
      </Button>
      {editing && (
        <div className="tw-mt-3">
          <VideoEditForm
            lessonId={effectiveLessonId}
            initial={video}
            disabled={simulated}
            disabledReason={simulated
              ? 'Simulated demo preview — video changes are not saved. Sign in as a trainer with live data to edit.'
              : ''}
            onSaved={(saved) => {
              setVideo(saved);
              setDuration(saved.durationSeconds);
              setEditing(false);
              setNotice({ tone: 'success', message: 'Lesson video saved.' });
              onVideoSaved?.(saved);
            }}
          />
        </div>
      )}
    </div>
  );

  if (!video.url || !source) {
    const text = fallbackText || lesson?.concept || lesson?.bodyMd || lesson?.body || '';
    return (
      <div className="tw-grid tw-gap-3">
        <EmptyState icon="bi-camera-video-off" title="No video yet"
          message={video.url && !source
            ? 'A video URL is set for this lesson but it is not a supported YouTube, Vimeo or direct mp4/webm link, so it cannot be played here. The lesson text below covers the same material.'
            : 'No video yet for this lesson — a trainer has not published one. The lesson text covers the same material in the meantime.'} />
        {text && (
          <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
            <p className="tw-text-sm tw-font-semibold tw-mb-1.5">Lesson text</p>
            {String(text).split(/\n{2,}/).map((paragraph, i) => (
              <p key={i} className="tw-text-sm tw-text-muted tw-mb-2 tw-whitespace-pre-wrap">
                {paragraph.replace(/^#{1,6}\s+/, '').replace(/\*\*([^*]+)\*\*/g, '$1')}
              </p>
            ))}
          </div>
        )}
        {editForm}
      </div>
    );
  }

  const activeChapterIndex = video.chapters.reduce(
    (active, chapter, i) => (position >= chapter.startSeconds ? i : active), -1,
  );

  return (
    <div className="tw-grid tw-gap-4">
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
        {lesson?.title && <h4 className="tw-font-display tw-font-bold tw-flex-1 tw-min-w-[180px]">{lesson.title}</h4>}
        <Chip icon="bi-camera-video">
          {source.provider === 'youtube' ? 'YouTube' : source.provider === 'vimeo' ? 'Vimeo' : 'Video file'}
        </Chip>
        {completed && (
          <Chip icon="bi-check-circle-fill" tone="tw-text-success tw-border-outlineVariant">
            Completed{percent != null ? ` · ${percent}%` : ''}
          </Chip>
        )}
        {loadState === 'loading' && <Chip icon="bi-arrow-repeat">Loading saved progress…</Chip>}
      </div>

      {showResume && (
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-rounded-lasak tw-border tw-border-solid tw-border-primary tw-bg-container tw-px-4 tw-py-3"
          role="status" aria-label={`Resume video at ${formatSeconds(savedPosition)}`}>
          <p className="tw-text-sm tw-font-semibold tw-flex-1 tw-min-w-[180px]">
            <i className="bi bi-clock-history tw-mr-1.5" aria-hidden="true" />
            You left off at {formatSeconds(savedPosition)}
            {effectiveDuration ? ` of ${formatSeconds(effectiveDuration)}` : ''}.
          </p>
          <Button onClick={resume}>
            <i className="bi bi-play-fill" aria-hidden="true" /> Resume at {formatSeconds(savedPosition)}
          </Button>
          <Button variant="ghost" onClick={() => setResumeDismissed(true)}>Start over</Button>
        </div>
      )}

      <div className="tw-rounded-lasak tw-overflow-hidden tw-border tw-border-solid tw-border-outlineVariant tw-bg-surface tw-aspect-video">
        {source.provider === 'direct' ? (
          // eslint-disable-next-line jsx-a11y/media-has-caption
          <video ref={videoRef} src={source.url} controls className="tw-w-full tw-h-full"
            aria-label={lesson?.title || 'Lesson video'}
            onTimeUpdate={handleTimeUpdate}
            onLoadedMetadata={(e) => {
              if (Number.isFinite(e.currentTarget.duration)) {
                setDuration(Math.floor(e.currentTarget.duration));
              }
            }}
            onPause={() => saveProgress(positionRef.current, { quiet: true })}
            onEnded={() => saveProgress(effectiveDuration || positionRef.current, { quiet: true })}>
            {video.captionsUrl && (
              <track kind="captions" src={video.captionsUrl} srcLang="en" label="English captions" default />
            )}
          </video>
        ) : (
          <iframe key={embedSrc} ref={iframeRef} src={embedSrc}
            title={lesson?.title || 'Lesson video'} className="tw-w-full tw-h-full"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen />
        )}
      </div>

      {percent != null && (
        <ProgressBar percent={percent}
          label={`Watched ${formatSeconds(position)}${effectiveDuration ? ` of ${formatSeconds(effectiveDuration)}` : ''}`}
          ariaLabel="Video watched progress"
          tone={completed ? 'tw-bg-success' : 'tw-bg-primary'} />
      )}

      {video.chapters.length > 0 && (
        <div>
          <p className="tw-text-sm tw-font-semibold tw-mb-2">Chapters</p>
          <ol className="tw-grid tw-gap-1.5" aria-label="Video chapters">
            {video.chapters.map((chapter, i) => (
              <li key={`${chapter.startSeconds}-${i}`}>
                <button type="button" onClick={() => seekTo(chapter.startSeconds)}
                  aria-current={i === activeChapterIndex ? 'true' : undefined}
                  aria-label={`Go to chapter ${chapter.title} at ${formatSeconds(chapter.startSeconds)}`}
                  className={`tw-w-full tw-flex tw-items-center tw-gap-3 tw-min-h-[44px] tw-px-3 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-text-left tw-text-sm ${i === activeChapterIndex ? 'tw-border-primary tw-bg-container tw-font-semibold' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                  <span className="tw-font-mono tw-tabular-nums tw-text-muted">{formatSeconds(chapter.startSeconds)}</span>
                  <span className="tw-flex-1">{chapter.title}</span>
                  <i className="bi bi-play-circle tw-text-primary" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ol>
        </div>
      )}

      <div className="tw-flex tw-flex-wrap tw-gap-2">
        {(video.transcript || video.captionsUrl) && (
          <Button variant="ghost" onClick={() => setShowTranscript((v) => !v)}
            aria-expanded={showTranscript} aria-controls={`transcript-${effectiveLessonId ?? 'lesson'}`}>
            <i className="bi bi-card-text" aria-hidden="true" />
            {showTranscript ? 'Hide transcript' : 'Show transcript'}
          </Button>
        )}
        {source.provider === 'direct' && video.captionsUrl && (
          <Button variant="ghost" onClick={() => setShowCaptions((v) => !v)} aria-pressed={showCaptions}>
            <i className="bi bi-badge-cc" aria-hidden="true" />
            Captions {showCaptions ? 'on' : 'off'}
          </Button>
        )}
      </div>
      {showTranscript && (
        <div id={`transcript-${effectiveLessonId ?? 'lesson'}`}
          className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4"
          aria-label="Video transcript">
          <p className="tw-text-sm tw-font-semibold tw-mb-1.5">Transcript</p>
          {video.transcript ? (
            String(video.transcript).split(/\n{2,}/).map((paragraph, i) => (
              <p key={i} className="tw-text-sm tw-text-muted tw-mb-2 tw-whitespace-pre-wrap">{paragraph}</p>
            ))
          ) : (
            <p className="tw-text-sm tw-text-muted">
              Captions are available in the player; no separate transcript text has been published yet.
            </p>
          )}
        </div>
      )}

      {source.provider !== 'direct' && (
        <div className="tw-grid tw-gap-3 sm:tw-grid-cols-[1fr_auto] sm:tw-items-end">
          <Field
            label={`Watched ${formatSeconds(position)}${effectiveDuration ? ` of ${formatSeconds(effectiveDuration)}` : ''}${percent != null ? ` (${percent}%)` : ''}`}
            htmlFor={`video-progress-${effectiveLessonId ?? 'lesson'}`}
            hint="Embedded players do not report your exact position, so set how far you watched and save it — chapter clicks update this too.">
            <input id={`video-progress-${effectiveLessonId ?? 'lesson'}`} type="range"
              min="0" max={Math.max(effectiveDuration || 600, 1)}
              value={Math.min(position, effectiveDuration || 600)}
              onChange={(e) => { setPosition(Number(e.target.value)); positionRef.current = Number(e.target.value); }}
              aria-label="Seconds of video watched" className="tw-w-full tw-min-h-[44px]" />
          </Field>
          <Button variant="ghost" onClick={() => saveProgress(position)} disabled={saving || simulated}
            aria-describedby={simulated ? `video-demo-note-${effectiveLessonId ?? 'lesson'}` : undefined}>
            <i className={`bi ${saving ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
            {saving ? 'Saving…' : 'Save progress'}
          </Button>
        </div>
      )}
      {simulated && (
        <p id={`video-demo-note-${effectiveLessonId ?? 'lesson'}`} className="tw-text-sm tw-text-muted">
          <i className="bi bi-flask tw-mr-1.5" aria-hidden="true" />
          Simulated demo preview — video progress is not saved.
        </p>
      )}
      {loadState === 'error' && !simulated && (
        <p className="tw-text-sm tw-text-muted" role="status">
          <i className="bi bi-info-circle tw-mr-1.5" aria-hidden="true" />
          Saved video progress could not be loaded; the video itself still plays.
        </p>
      )}
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
      {editForm}
    </div>
  );
}

// Trainer/admin video edit form. Client validation mirrors the URL allowlist
// (YouTube / Vimeo / direct https mp4|webm); the server remains the authority
// and its errors are shown, never swallowed.
export function VideoEditForm({
  lessonId, initial = {}, disabled = false, disabledReason = '', onSaved = null,
}) {
  const [url, setUrl] = useState(initial.url || '');
  const [durationSeconds, setDurationSeconds] = useState(
    initial.durationSeconds == null ? '' : String(initial.durationSeconds),
  );
  const [chaptersText, setChaptersText] = useState(
    initial.chapters?.length ? JSON.stringify(initial.chapters, null, 2) : '',
  );
  const [transcript, setTranscript] = useState(initial.transcript || '');
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);
  const prefix = `video-edit-${lessonId ?? 'lesson'}`;

  useEffect(() => {
    setUrl(initial.url || '');
    setDurationSeconds(initial.durationSeconds == null ? '' : String(initial.durationSeconds));
    setChaptersText(initial.chapters?.length ? JSON.stringify(initial.chapters, null, 2) : '');
    setTranscript(initial.transcript || '');
    setErrors({});
    setNotice(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lessonId]);

  const validate = () => {
    const next = {};
    const urlError = validateVideoUrl(url);
    if (urlError) next.url = urlError;
    let chapters = [];
    if (chaptersText.trim()) {
      try {
        const parsed = JSON.parse(chaptersText);
        if (!Array.isArray(parsed)) throw new Error('not an array');
        chapters = parsed.map((chapter, i) => {
          const title = String(chapter?.title || '').trim();
          const start = Number(chapter?.startSeconds ?? chapter?.start_seconds ?? chapter?.start);
          if (!title) throw new Error(`chapter ${i + 1} needs a title`);
          if (!Number.isFinite(start) || start < 0) {
            throw new Error(`chapter ${i + 1} needs startSeconds of 0 or more`);
          }
          return { title, startSeconds: Math.floor(start) };
        });
        for (let i = 1; i < chapters.length; i += 1) {
          if (chapters[i].startSeconds <= chapters[i - 1].startSeconds) {
            throw new Error('chapters must be in increasing startSeconds order');
          }
        }
      } catch (error) {
        next.chapters = `Chapters must be a JSON array like [{"title":"Intro","startSeconds":0}] (${error.message}).`;
      }
    }
    if (durationSeconds !== '' && (!Number.isFinite(Number(durationSeconds)) || Number(durationSeconds) < 0)) {
      next.duration = 'Duration must be 0 or more seconds, or left blank.';
    }
    setErrors(next);
    return { chapters, valid: Object.keys(next).length === 0 };
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (disabled || saving) return;
    const { chapters, valid } = validate();
    if (!valid) return;
    setSaving(true);
    setNotice(null);
    try {
      const result = await updateLessonVideo(lessonId, {
        url: url.trim(),
        durationSeconds: durationSeconds === '' ? null : Number(durationSeconds),
        chapters,
        transcript,
      });
      setNotice({ tone: 'success', message: 'Lesson video saved.' });
      onSaved?.(result.video);
    } catch (saveError) {
      setNotice({ tone: 'error', message: `Could not save the video: ${saveError?.message || 'something went wrong.'}` });
    } finally {
      setSaving(false);
    }
  };

  const fieldError = (key) => errors[key] && (
    <p id={`${prefix}-${key}-error`} role="alert" className="tw-text-xs tw-font-semibold tw-text-error">
      {errors[key]}
    </p>
  );

  return (
    <form className="tw-grid tw-gap-3 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4"
      aria-label="Edit lesson video" noValidate onSubmit={handleSubmit}>
      <p className="tw-font-display tw-font-bold">Lesson video</p>
      {disabled && disabledReason && <Notice tone="info">{disabledReason}</Notice>}
      <Field label="Video URL" htmlFor={`${prefix}-url`}
        hint="YouTube, Vimeo, or a direct https .mp4/.webm link. Leave blank to remove the video.">
        <TextInput id={`${prefix}-url`} type="url" inputMode="url" value={url} disabled={disabled}
          aria-invalid={Boolean(errors.url) || undefined}
          aria-describedby={errors.url ? `${prefix}-url-error` : undefined}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://www.youtube.com/watch?v=…" />
        {fieldError('url')}
      </Field>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
        <Field label="Duration (seconds, optional)" htmlFor={`${prefix}-duration`}
          hint="Used for progress % and the completed badge (90%+).">
          <TextInput id={`${prefix}-duration`} type="number" min="0" value={durationSeconds}
            disabled={disabled}
            aria-invalid={Boolean(errors.duration) || undefined}
            aria-describedby={errors.duration ? `${prefix}-duration-error` : undefined}
            onChange={(e) => setDurationSeconds(e.target.value)} placeholder="e.g. 420" />
          {fieldError('duration')}
        </Field>
      </div>
      <Field label="Chapters (JSON, optional)" htmlFor={`${prefix}-chapters`}
        hint='Array of {"title": "Intro", "startSeconds": 0} objects. Learners click a chapter to seek.'>
        <TextArea id={`${prefix}-chapters`} rows={4} value={chaptersText} disabled={disabled}
          aria-invalid={Boolean(errors.chapters) || undefined}
          aria-describedby={errors.chapters ? `${prefix}-chapters-error` : undefined}
          onChange={(e) => setChaptersText(e.target.value)}
          placeholder='[{"title":"Intro","startSeconds":0}]' />
        {fieldError('chapters')}
      </Field>
      <Field label="Transcript (optional)" htmlFor={`${prefix}-transcript`}
        hint="Shown behind a Show transcript toggle for accessibility.">
        <TextArea id={`${prefix}-transcript`} rows={5} value={transcript} disabled={disabled}
          onChange={(e) => setTranscript(e.target.value)}
          placeholder="Full spoken transcript…" />
      </Field>
      <div className="tw-flex tw-flex-wrap tw-gap-2">
        <Button type="submit" disabled={disabled || saving}>
          <i className={`bi ${saving ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
          {saving ? 'Saving…' : 'Save video'}
        </Button>
      </div>
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
    </form>
  );
}
