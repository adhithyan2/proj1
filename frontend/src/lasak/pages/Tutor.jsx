import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, Select, TextArea,
} from '../components/primitives';
import {
  TUTOR_MODES, TUTOR_SOURCE_LABELS, createTutorConversation, demoTutorReply,
  fetchAuthenticatedImage, getMap, getTutorConversation, getTutorStatus,
  isProtectedImageUrl, listTutorConversations, sendTutorMessage,
} from '../services/lasakApi';

// LASAK AI tutor. Source is always labelled (AI / Demo lesson — not AI /
// Unavailable / Guardrail); demo fallback replies are fixed demo-lesson
// content and are never presented as AI.
const SOURCE_TONES = {
  ai: 'tw-text-success tw-border-outlineVariant',
  demo_lesson: 'tw-text-tertiary tw-border-tertiaryContainer',
  unavailable: 'tw-text-error tw-border-error',
  guardrail: 'tw-text-gold tw-border-gold',
};
const SOURCE_ICONS = {
  ai: 'bi-robot', demo_lesson: 'bi-flask', unavailable: 'bi-cloud-slash', guardrail: 'bi-shield-check',
};

function SourceChip({ source }) {
  if (!source || !TUTOR_SOURCE_LABELS[source]) return null;
  return (
    <Chip icon={SOURCE_ICONS[source]} tone={SOURCE_TONES[source]}>
      {TUTOR_SOURCE_LABELS[source]}
    </Chip>
  );
}

// Tutor images from protected endpoints are fetched as authenticated blobs
// and shown via an object URL (revoked on unmount / URL change). A plain
// <img src> to those endpoints would 401, so it is never used for them;
// only data:/blob:/external URLs render directly.
function AuthenticatedImage({ url, alt }) {
  const protectedUrl = isProtectedImageUrl(url);
  const [objectUrl, setObjectUrl] = useState(null);
  const [error, setError] = useState(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (!protectedUrl) return undefined;
    let cancelled = false;
    let createdUrl = null;
    setObjectUrl(null);
    setError(null);
    fetchAuthenticatedImage(url)
      .then((blob) => {
        if (cancelled) return;
        createdUrl = URL.createObjectURL(blob);
        setObjectUrl(createdUrl);
      })
      .catch((fetchError) => {
        if (!cancelled) setError(fetchError?.message || 'Image could not be loaded.');
      });
    return () => {
      cancelled = true;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [url, protectedUrl, retryKey]);

  if (!protectedUrl) {
    return <img src={url} alt={alt} loading="lazy"
      className="tw-mt-3 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-max-w-full tw-h-auto" />;
  }
  if (error) {
    return (
      <div className="tw-mt-3 tw-grid tw-gap-2 tw-justify-items-start" role="alert">
        <p className="tw-text-sm tw-text-error">
          <i className="bi bi-image tw-mr-1.5" aria-hidden="true" />{error}
        </p>
        <Button variant="ghost" onClick={() => setRetryKey((k) => k + 1)}>
          <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Retry image
        </Button>
      </div>
    );
  }
  if (!objectUrl) {
    return (
      <p role="status" className="tw-mt-3 tw-text-sm tw-text-muted">
        <i className="bi bi-arrow-repeat tw-animate-spin tw-mr-1.5" aria-hidden="true" />
        Loading image…
      </p>
    );
  }
  return <img src={objectUrl} alt={alt} loading="lazy"
    className="tw-mt-3 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-max-w-full tw-h-auto" />;
}

export default function Tutor() {
  const [searchParams] = useSearchParams();
  const queryModule = searchParams.get('moduleId') || searchParams.get('module_id') || '';
  const queryTopic = searchParams.get('topicId') || searchParams.get('topic_id') || '';
  const attemptId = searchParams.get('attemptId') || searchParams.get('attempt_id') || '';

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [status, setStatus] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [simulated, setSimulated] = useState(false);
  const [fallbackReason, setFallbackReason] = useState(null);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [modules, setModules] = useState([]);
  const [moduleId, setModuleId] = useState(queryModule);
  const [topicId, setTopicId] = useState(queryTopic);
  const [mode, setMode] = useState('standard');
  const [draft, setDraft] = useState('');
  const [quota, setQuota] = useState(null);
  const [sending, setSending] = useState(false);
  const [creating, setCreating] = useState(false);
  const [notice, setNotice] = useState(null);
  const messagesEndRef = useRef(null);

  const load = async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [statusResult, listResult, mapResult] = await Promise.all([
        getTutorStatus(), listTutorConversations(), getMap().catch(() => null),
      ]);
      setStatus(statusResult);
      setQuota(statusResult.quota);
      setConversations(listResult.conversations);
      const demo = Boolean(listResult.simulated);
      setSimulated(demo);
      setFallbackReason(listResult.fallbackReason || statusResult.fallbackReason);
      if (mapResult) {
        setModules(mapResult.phases.flatMap((phase) => phase.modules));
      }
      const first = listResult.conversations[0];
      if (first) {
        setActiveId(first.id);
        if (!queryModule && first.moduleId) setModuleId(String(first.moduleId));
        if (!queryTopic && first.topicId) setTopicId(String(first.topicId));
        try {
          const detail = await getTutorConversation(first.id);
          setMessages(detail.conversation.messages);
        } catch {
          setMessages([]);
        }
      } else {
        setActiveId(null);
        setMessages([]);
      }
    } catch (error) {
      setLoadError(error?.message || 'Could not load the tutor.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: 'nearest' });
  }, [messages]);

  const selectedModule = useMemo(
    () => modules.find((m) => String(m.id) === String(moduleId)) || null,
    [modules, moduleId],
  );
  const topics = selectedModule?.topics || [];
  const selectedTopic = topics.find((t) => String(t.id) === String(topicId)) || null;
  const suggested = status?.suggestedPrompts?.length
    ? status.suggestedPrompts
    : ['Explain this topic in simple words', 'Give me a practice example', 'What mistakes should I avoid?'];

  const openConversation = async (conversation) => {
    setActiveId(conversation.id);
    setNotice(null);
    if (conversation.moduleId) setModuleId(String(conversation.moduleId));
    if (conversation.topicId) setTopicId(String(conversation.topicId));
    try {
      const detail = await getTutorConversation(conversation.id);
      setMessages(detail.conversation.messages);
    } catch (error) {
      setMessages([]);
      setNotice({ tone: 'error', message: `Could not load that conversation: ${error?.message || 'something went wrong.'}` });
    }
  };

  const newConversation = async () => {
    if (creating) return;
    setNotice(null);
    if (simulated) {
      const demoConv = {
        id: `demo-conversation-${Date.now()}`,
        title: selectedTopic ? `Demo — ${selectedTopic.title}` : 'Demo conversation (not saved)',
        moduleId: moduleId || null, topicId: topicId || null, messages: [],
      };
      setConversations((list) => [demoConv, ...list]);
      setActiveId(demoConv.id);
      setMessages([]);
      setNotice({ tone: 'info', message: 'Demo preview: this conversation is not saved. Sign in with live data to keep tutor conversations.' });
      return;
    }
    setCreating(true);
    try {
      const { conversation } = await createTutorConversation({
        title: selectedTopic ? `Help with ${selectedTopic.title}` : undefined,
        moduleId: moduleId || undefined,
        topicId: topicId || undefined,
      });
      setConversations((list) => [conversation, ...list]);
      setActiveId(conversation.id);
      setMessages(conversation.messages || []);
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not start a conversation: ${error?.message || 'something went wrong.'}` });
    } finally {
      setCreating(false);
    }
  };

  const send = async (text) => {
    const message = (text ?? draft).trim();
    if (!message || sending) return;
    setNotice(null);
    const userMessage = { id: `local-${Date.now()}`, role: 'user', content: message, source: null };
    setMessages((list) => [...list, userMessage]);
    setDraft('');
    setSending(true);
    try {
      let conversationId = activeId;
      if (!conversationId && !simulated) {
        const { conversation } = await createTutorConversation({
          moduleId: moduleId || undefined, topicId: topicId || undefined,
        });
        conversationId = conversation.id;
        setConversations((list) => [conversation, ...list]);
        setActiveId(conversation.id);
      }
      if (simulated || !conversationId) {
        const reply = demoTutorReply({
          message, mode,
          moduleTitle: selectedModule?.title || '',
          topicTitle: selectedTopic?.title || '',
        });
        setMessages((list) => [...list, reply.message]);
        if (!conversationId) {
          const demoConv = { id: `demo-conversation-${Date.now()}`, title: 'Demo conversation (not saved)', moduleId, topicId };
          setConversations((list) => [demoConv, ...list]);
          setActiveId(demoConv.id);
        }
      } else {
        const result = await sendTutorMessage(conversationId, {
          message,
          moduleId: moduleId || undefined,
          topicId: topicId || undefined,
          mode,
          attemptId: attemptId || undefined,
        });
        setMessages((list) => [...list, result.message]);
        if (result.quota) setQuota(result.quota);
        if (result.source === 'unavailable') {
          setNotice({ tone: 'error', message: 'The AI tutor is unavailable right now. Your message was recorded; try again shortly.' });
        } else if (result.source === 'guardrail') {
          setNotice({ tone: 'info', message: 'That request was stopped by the tutor guardrails. Try asking about the lesson topic instead.' });
        }
      }
    } catch (error) {
      setNotice({
        tone: 'error',
        message: `Your message could not be sent: ${error?.message || 'something went wrong.'} Nothing was faked — try again.`,
      });
    } finally {
      setSending(false);
    }
  };

  if (loading) return <AppShell><LoadingSkeleton rows={4} label="Loading tutor" /></AppShell>;
  if (loadError) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-exclamation-triangle tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Tutor could not load</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">{loadError}</p>
          <Button onClick={load}><i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again</Button>
        </GlassCard>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">AI Tutor</h1>
          <p className="tw-text-muted tw-mt-1">
            Ask about your current module or topic. Every reply is labelled with its source.
          </p>
        </div>
        <DataSourceBadge simulated={simulated} fallbackReason={fallbackReason} />
      </div>

      {simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">
            Simulated demo preview — replies below are fixed demo-lesson content, not AI, and conversations are not saved.
          </Notice>
        </div>
      )}
      {!simulated && status && !status.available && (
        <div className="tw-mb-4">
          <Notice tone="info">
            {status.message || 'Live AI is not configured right now; the tutor may reply with demo-lesson content or an unavailable notice, always labelled.'}
          </Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[300px_1fr] tw-items-start">
        <GlassCard aria-label="Tutor conversations">
          <div className="tw-flex tw-items-center tw-gap-2 tw-mb-3">
            <h2 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1">Conversations</h2>
            <Button variant="ghost" onClick={newConversation} disabled={creating}>
              <i className="bi bi-plus-lg" aria-hidden="true" /> {creating ? 'Starting…' : 'New'}
            </Button>
          </div>
          {conversations.length === 0 ? (
            <EmptyState icon="bi-chat-dots" title="No conversations yet"
              message="Start a new conversation, or just ask a question and one will be created." />
          ) : (
            <ul className="tw-grid tw-gap-2">
              {conversations.map((conversation) => (
                <li key={conversation.id}>
                  <button type="button" onClick={() => openConversation(conversation)}
                    aria-pressed={String(activeId) === String(conversation.id)}
                    className={`tw-w-full tw-text-left tw-min-h-[52px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid ${String(activeId) === String(conversation.id) ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                    <span className="tw-font-semibold tw-text-sm tw-block">{conversation.title}</span>
                    {conversation.updatedAt && <span className="tw-text-xs tw-text-muted">{String(conversation.updatedAt)}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {quota && (quota.limit != null || quota.remaining != null) && (
            <p className="tw-text-sm tw-text-muted tw-mt-4">
              <i className="bi bi-speedometer tw-mr-1.5" aria-hidden="true" />
              Tutor quota: <span className="tw-font-mono tw-tabular-nums">{quota.remaining ?? '—'}</span> of{' '}
              <span className="tw-font-mono tw-tabular-nums">{quota.limit ?? '—'}</span> messages remaining
              {quota.used != null && <> (<span className="tw-font-mono tw-tabular-nums">{quota.used}</span> used)</>}.
            </p>
          )}
        </GlassCard>

        <GlassCard aria-label="Tutor chat">
          <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 tw-mb-3">
            <Field label="Module context" htmlFor="tutor-module">
              <Select id="tutor-module" value={moduleId}
                onChange={(e) => { setModuleId(e.target.value); setTopicId(''); }}>
                <option value="">No module context</option>
                {modules.map((m) => (
                  <option key={m.id} value={m.id}>{m.code ? `${m.code} · ` : ''}{m.title}</option>
                ))}
              </Select>
            </Field>
            <Field label="Topic context" htmlFor="tutor-topic">
              <Select id="tutor-topic" value={topicId} disabled={!selectedModule}
                onChange={(e) => setTopicId(e.target.value)}>
                <option value="">{selectedModule ? 'Whole module' : 'Choose a module first'}</option>
                {topics.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
              </Select>
            </Field>
          </div>

          <p className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mb-3" aria-label="Current tutor context">
            <Chip icon="bi-bullseye">
              Context: {selectedTopic ? selectedTopic.title : selectedModule ? selectedModule.title : 'General course help'}
            </Chip>
            {attemptId && <Chip icon="bi-clipboard-check">Linked attempt {attemptId}</Chip>}
            {simulated && <Chip icon="bi-flask" tone="tw-text-tertiary tw-border-tertiaryContainer">Simulated — not AI</Chip>}
          </p>

          <div role="group" aria-label="Reply mode" className="tw-flex tw-flex-wrap tw-gap-2 tw-mb-4">
            {TUTOR_MODES.map((m) => (
              <button key={m.key} type="button" onClick={() => setMode(m.key)} aria-pressed={mode === m.key}
                className={`tw-min-h-[44px] tw-px-4 tw-rounded-full tw-border tw-border-solid tw-text-sm tw-font-semibold ${mode === m.key ? 'tw-bg-primaryContainer tw-text-white tw-border-primary' : 'tw-border-outlineVariant tw-text-muted hover:tw-text-ink hover:tw-border-primary'}`}>
                {m.label}
              </button>
            ))}
          </div>

          <div className="tw-grid tw-gap-3 tw-max-h-[480px] tw-overflow-auto tw-pr-1" aria-live="polite" aria-label="Messages">
            {messages.length === 0 ? (
              <EmptyState icon="bi-chat-heart" title="Ask your first question"
                message="Pick a module and topic for focused help, or try a suggested prompt below." />
            ) : messages.map((message) => (
              <div key={message.id}
                className={`tw-rounded-lasak tw-border tw-border-solid tw-p-4 ${message.role === 'user' ? 'tw-border-primary tw-bg-primaryContainer/20 tw-ml-6 sm:tw-ml-16' : 'tw-border-outlineVariant tw-bg-containerLow tw-mr-6 sm:tw-mr-16'}`}>
                <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-1.5">
                  <span className="tw-font-semibold tw-text-sm">{message.role === 'user' ? 'You' : 'Tutor'}</span>
                  {message.role !== 'user' && <SourceChip source={message.source} />}
                </p>
                {message.content && (
                  <p className="tw-text-sm tw-whitespace-pre-wrap tw-break-words">{message.content}</p>
                )}
                {(message.imageUrls?.length ? message.imageUrls : message.imageUrl ? [message.imageUrl] : [])
                  .map((imageUrl) => (
                    <AuthenticatedImage key={imageUrl} url={imageUrl}
                      alt={message.imageAlt || 'Image shared in this tutor message'} />
                  ))}
              </div>
            ))}
            {sending && (
              <p role="status" className="tw-text-sm tw-text-muted">
                <i className="bi bi-arrow-repeat tw-animate-spin tw-mr-1.5" aria-hidden="true" />
                {simulated ? 'Preparing demo-lesson reply…' : 'Tutor is thinking…'}
              </p>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-4" aria-label="Suggested prompts">
            {suggested.map((prompt) => (
              <button key={prompt} type="button" disabled={sending} onClick={() => send(prompt)}
                className="tw-min-h-[44px] tw-px-3 tw-rounded-full tw-border tw-border-solid tw-border-outlineVariant tw-text-sm tw-text-muted hover:tw-text-ink hover:tw-border-primary disabled:tw-opacity-50">
                {prompt}
              </button>
            ))}
          </div>

          <form className="tw-grid tw-gap-3 tw-mt-4"
            onSubmit={(e) => { e.preventDefault(); send(); }}>
            <Field label="Your question" htmlFor="tutor-message">
              <TextArea id="tutor-message" rows={3} value={draft} disabled={sending}
                onChange={(e) => setDraft(e.target.value)}
                placeholder={mode === 'tamil' ? 'உங்கள் கேள்வியை எழுதுங்கள்…' : 'Ask about this topic…'} />
            </Field>
            <div>
              <Button type="submit" disabled={sending || !draft.trim()}>
                <i className="bi bi-send" aria-hidden="true" /> {sending ? 'Sending…' : 'Ask tutor'}
              </Button>
            </div>
          </form>
        </GlassCard>
      </div>
    </AppShell>
  );
}
