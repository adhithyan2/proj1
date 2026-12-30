import React, { useEffect, useMemo, useState } from 'react';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, Select, TextArea, TextInput,
} from '../components/primitives';
import {
  createPrompt, deletePrompt, extractPromptVariables, listPrompts, updatePrompt,
} from '../services/lasakApi';

// Prompt library: search/filter, copy, variable-fill preview, CRUD for own
// prompts. Mutations are real-API only — demo mode explains instead of faking.
const blankForm = { id: null, title: '', body: '', category: 'General', tags: '', shared: false };

export default function Prompts() {
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [prompts, setPrompts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [simulated, setSimulated] = useState(false);
  const [fallbackReason, setFallbackReason] = useState(null);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [shared, setShared] = useState('');
  const [form, setForm] = useState(null);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [fillValues, setFillValues] = useState({});
  const [copiedId, setCopiedId] = useState(null);

  const load = async (filters = { q: query, category, shared }) => {
    setLoading(true);
    setLoadError(null);
    try {
      const result = await listPrompts(filters);
      setPrompts(result.prompts);
      setCategories(result.categories);
      setSimulated(Boolean(result.simulated));
      setFallbackReason(result.fallbackReason);
    } catch (error) {
      setLoadError(error?.message || 'Could not load prompts.');
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { load({ q: '', category: '', shared: '' }); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const applyFilters = (next) => {
    const filters = { q: query, category, shared, ...next };
    if ('q' in next) setQuery(next.q);
    if ('category' in next) setCategory(next.category);
    if ('shared' in next) setShared(next.shared);
    load(filters);
  };

  const formVariables = useMemo(
    () => (form ? extractPromptVariables(form.body) : []),
    [form],
  );

  const copyText = async (text, id) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setNotice({ tone: 'success', message: 'Prompt copied to your clipboard.' });
    } catch {
      setNotice({ tone: 'error', message: 'Copy failed — select the prompt text and copy it manually.' });
    }
  };

  const filledBody = (prompt) => prompt.variables.reduce(
    (text, variable) => text.replaceAll(`{{${variable}}}`, fillValues[`${prompt.id}:${variable}`] || `{{${variable}}}`),
    prompt.body,
  );

  const save = async (e) => {
    e.preventDefault();
    if (!form || busy) return;
    if (!form.title.trim() || !form.body.trim()) {
      setNotice({ tone: 'error', message: 'A prompt needs both a title and a body.' });
      return;
    }
    if (simulated) {
      setNotice({ tone: 'error', message: 'Demo preview: this prompt was NOT saved. Sign in with live data to manage your prompt library.' });
      return;
    }
    setBusy('save');
    setNotice(null);
    const payload = {
      title: form.title.trim(),
      body: form.body,
      category: form.category.trim() || 'General',
      tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
      variables: formVariables,
      shared: form.shared,
    };
    try {
      const result = form.id
        ? await updatePrompt(form.id, payload)
        : await createPrompt(payload);
      setPrompts((list) => {
        const rest = list.filter((p) => String(p.id) !== String(result.prompt.id));
        return [result.prompt, ...rest];
      });
      setCategories((list) => [...new Set([...list, result.prompt.category])]);
      setForm(null);
      setNotice({ tone: 'success', message: `Prompt "${result.prompt.title}" saved.` });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  const remove = async (prompt) => {
    if (busy) return;
    if (simulated) {
      setNotice({ tone: 'error', message: 'Demo preview: nothing was deleted. Sign in with live data to manage prompts.' });
      setConfirmDeleteId(null);
      return;
    }
    setBusy(`delete-${prompt.id}`);
    try {
      await deletePrompt(prompt.id);
      setPrompts((list) => list.filter((p) => String(p.id) !== String(prompt.id)));
      setNotice({ tone: 'success', message: `Prompt "${prompt.title}" deleted.` });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not delete: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
      setConfirmDeleteId(null);
    }
  };

  const startEdit = (prompt) => {
    setForm({
      id: prompt.id, title: prompt.title, body: prompt.body,
      category: prompt.category, tags: prompt.tags.join(', '), shared: prompt.shared,
    });
    setNotice(null);
  };

  if (loading && prompts.length === 0) return <AppShell><LoadingSkeleton rows={4} label="Loading prompt library" /></AppShell>;
  if (loadError) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-exclamation-triangle tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Prompt library could not load</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">{loadError}</p>
          <Button onClick={() => load()}><i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again</Button>
        </GlassCard>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Prompt Library</h1>
          <p className="tw-text-muted tw-mt-1">Reusable marketing prompts with fill-in variables like {'{{business}}'}.</p>
        </div>
        <DataSourceBadge simulated={simulated} fallbackReason={fallbackReason} />
      </div>
      {simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — browsing, copying, and variable preview work, but prompts are not saved or deleted.</Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <GlassCard aria-label="Search and filter prompts" className="tw-mb-4">
        <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-4 tw-items-end">
          <Field label="Search" htmlFor="prompt-search">
            <TextInput id="prompt-search" type="search" value={query} placeholder="Search title, body, tags…"
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') applyFilters({ q: query }); }} />
          </Field>
          <Field label="Category" htmlFor="prompt-category-filter">
            <Select id="prompt-category-filter" value={category}
              onChange={(e) => applyFilters({ category: e.target.value })}>
              <option value="">All categories</option>
              {categories.map((c) => <option key={c} value={c}>{c}</option>)}
            </Select>
          </Field>
          <Field label="Sharing" htmlFor="prompt-shared-filter">
            <Select id="prompt-shared-filter" value={shared}
              onChange={(e) => applyFilters({ shared: e.target.value })}>
              <option value="">All prompts</option>
              <option value="true">Shared only</option>
              <option value="false">Private only</option>
            </Select>
          </Field>
          <div className="tw-flex tw-gap-2">
            <Button variant="ghost" onClick={() => applyFilters({ q: query })} disabled={loading}>
              <i className="bi bi-search" aria-hidden="true" /> {loading ? 'Searching…' : 'Search'}
            </Button>
            <Button onClick={() => { setForm(blankForm); setNotice(null); }}>
              <i className="bi bi-plus-lg" aria-hidden="true" /> New prompt
            </Button>
          </div>
        </div>
      </GlassCard>

      {form && (
        <GlassCard aria-label={form.id ? 'Edit prompt' : 'Create prompt'} className="tw-mb-4">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">{form.id ? 'Edit prompt' : 'New prompt'}</h2>
          <form onSubmit={save} className="tw-grid tw-gap-4">
            <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
              <Field label="Title" htmlFor="prompt-title">
                <TextInput id="prompt-title" value={form.title} required
                  onChange={(e) => setForm({ ...form, title: e.target.value })} />
              </Field>
              <Field label="Category" htmlFor="prompt-category">
                <TextInput id="prompt-category" value={form.category} list="prompt-categories"
                  onChange={(e) => setForm({ ...form, category: e.target.value })} />
                <datalist id="prompt-categories">
                  {categories.map((c) => <option key={c} value={c} />)}
                </datalist>
              </Field>
            </div>
            <Field label="Prompt body" htmlFor="prompt-body"
              hint="Use {{variable}} placeholders — they become fill-in fields on the card.">
              <TextArea id="prompt-body" rows={5} value={form.body} required
                onChange={(e) => setForm({ ...form, body: e.target.value })}
                placeholder="Write 5 ad headlines for {{business}} in {{city}}…" />
            </Field>
            {formVariables.length > 0 && (
              <p className="tw-flex tw-flex-wrap tw-gap-1.5" aria-label="Detected variables">
                {formVariables.map((v) => <Chip key={v} icon="bi-braces">{`{{${v}}}`}</Chip>)}
              </p>
            )}
            <Field label="Tags (comma separated)" htmlFor="prompt-tags">
              <TextInput id="prompt-tags" value={form.tags}
                onChange={(e) => setForm({ ...form, tags: e.target.value })}
                placeholder="google-ads, copywriting" />
            </Field>
            <label className="tw-flex tw-items-center tw-gap-2 tw-text-sm tw-font-semibold tw-min-h-[44px]">
              <input type="checkbox" className="tw-w-5 tw-h-5" checked={form.shared}
                onChange={(e) => setForm({ ...form, shared: e.target.checked })} />
              Share with other students
            </label>
            <div className="tw-flex tw-flex-wrap tw-gap-2">
              <Button type="submit" disabled={Boolean(busy)}>
                <i className="bi bi-save" aria-hidden="true" /> {busy === 'save' ? 'Saving…' : 'Save prompt'}
              </Button>
              <Button variant="ghost" onClick={() => setForm(null)}>Cancel</Button>
            </div>
          </form>
        </GlassCard>
      )}

      {prompts.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-journal-text" title="No prompts match"
            message="Try a different search or category, or create a new prompt." />
        </GlassCard>
      ) : (
        <div className="tw-grid tw-gap-4 md:tw-grid-cols-2 tw-items-start">
          {prompts.map((prompt) => (
            <GlassCard key={prompt.id} aria-label={`Prompt: ${prompt.title}`}>
              <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-2">
                <h2 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1 tw-min-w-[160px]">{prompt.title}</h2>
                {prompt.is_seed && <Chip icon="bi-stars" tone="tw-text-gold tw-border-gold">Seed</Chip>}
                {prompt.shared
                  ? <Chip icon="bi-people">Shared</Chip>
                  : <Chip icon="bi-lock">Private</Chip>}
                {prompt.isOwn && <Chip icon="bi-person-check" tone="tw-text-success tw-border-outlineVariant">Yours</Chip>}
              </div>
              <p className="tw-text-xs tw-text-muted tw-mt-1">{prompt.category}</p>
              {prompt.tags.length > 0 && (
                <p className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mt-2">
                  {prompt.tags.map((tag) => <Chip key={tag} icon="bi-tag">{tag}</Chip>)}
                </p>
              )}
              <p className="tw-text-sm tw-whitespace-pre-wrap tw-rounded-lasak tw-bg-containerLow tw-border tw-border-solid tw-border-outlineVariant tw-p-3 tw-mt-3">
                {prompt.body}
              </p>

              {prompt.variables.length > 0 && (
                <div className="tw-grid tw-gap-3 tw-mt-4">
                  <h3 className="tw-font-display tw-font-bold tw-text-sm">Fill in variables</h3>
                  {prompt.variables.map((variable) => (
                    <Field key={variable} label={variable} htmlFor={`fill-${prompt.id}-${variable}`}>
                      <TextInput id={`fill-${prompt.id}-${variable}`}
                        value={fillValues[`${prompt.id}:${variable}`] || ''}
                        placeholder={`Value for {{${variable}}}`}
                        onChange={(e) => setFillValues((values) => ({ ...values, [`${prompt.id}:${variable}`]: e.target.value }))} />
                    </Field>
                  ))}
                  <div>
                    <p className="tw-text-xs tw-font-semibold tw-text-muted tw-mb-1">Preview</p>
                    <p className="tw-text-sm tw-whitespace-pre-wrap tw-rounded-lasak tw-bg-container tw-p-3">{filledBody(prompt)}</p>
                  </div>
                </div>
              )}

              <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-4">
                <Button variant="ghost" onClick={() => copyText(filledBody(prompt), prompt.id)}>
                  <i className={`bi ${copiedId === prompt.id ? 'bi-clipboard-check' : 'bi-clipboard'}`} aria-hidden="true" />
                  {copiedId === prompt.id ? 'Copied' : prompt.variables.length ? 'Copy filled prompt' : 'Copy prompt'}
                </Button>
                {prompt.isOwn && !prompt.is_seed && (
                  <>
                    <Button variant="ghost" onClick={() => startEdit(prompt)}>
                      <i className="bi bi-pencil" aria-hidden="true" /> Edit
                    </Button>
                    {confirmDeleteId === prompt.id ? (
                      <>
                        <Button variant="gold" onClick={() => remove(prompt)} disabled={Boolean(busy)}>
                          {busy === `delete-${prompt.id}` ? 'Deleting…' : 'Confirm delete'}
                        </Button>
                        <Button variant="ghost" onClick={() => setConfirmDeleteId(null)}>Keep</Button>
                      </>
                    ) : (
                      <Button variant="ghost" onClick={() => setConfirmDeleteId(prompt.id)}>
                        <i className="bi bi-trash" aria-hidden="true" /> Delete
                      </Button>
                    )}
                  </>
                )}
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </AppShell>
  );
}
