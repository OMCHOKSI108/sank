'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen, PanelLeftOpen } from 'lucide-react';
import {
  deleteChatThread,
  getChatMetrics,
  getChatThread,
  listChatThreads,
  listPendingDrafts,
  type ActionDraftDTO,
  type ChatMetrics,
  type ChatThreadSummary,
  type FeedbackData,
} from '@/lib/chatApi';
import { listMemorySources, syncMemorySource, type ActiveMemorySource } from '@/lib/memoryApi';
import { dtoToMessage } from './chat/chatMappers';
import ChatMessageItem from './chat/ChatMessageItem';
import ChatSidebar from './chat/ChatSidebar';
import CitationDrawer from './chat/CitationDrawer';
import EmptyChatHero from './chat/EmptyChatHero';
import MessageComposer from './chat/MessageComposer';
import type { ChatMessage, DrawerState, HistoryFilter } from './chat/types';
import { useChatEvents } from './chat/useChatEvents';
import { useChatStream } from './chat/useChatStream';
import styles from './chat.module.css';

export default function UnifiedChat() {
  const [threads, setThreads] = useState<ChatThreadSummary[]>([]);
  const [loadingThreads, setLoadingThreads] = useState(true);
  const [pendingDrafts, setPendingDrafts] = useState<ActionDraftDTO[]>([]);
  const [metrics, setMetrics] = useState<ChatMetrics | null>(null);
  const [activeThreadId, setActiveThreadId] = useState<string>('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loadingThread, setLoadingThread] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [filter, setFilter] = useState<HistoryFilter>('all');
  const [search, setSearch] = useState('');
  const [sources, setSources] = useState<ActiveMemorySource[]>([]);
  const [loadingSources, setLoadingSources] = useState(true);
  const [disabledProviders, setDisabledProviders] = useState<Set<string>>(new Set());
  const [syncingProvider, setSyncingProvider] = useState<string | null>(null);
  const [question, setQuestion] = useState('');
  const [drawer, setDrawer] = useState<DrawerState>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [toastError, setToastError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const { streaming, connectionState, send, stop, reconnect } = useChatStream();

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 960px)');
    const apply = (ev: MediaQueryListEvent | MediaQueryList) => { if (ev.matches) setSidebarOpen(false); };
    const id = window.setTimeout(() => apply(mq), 0);
    mq.addEventListener('change', apply);
    return () => { window.clearTimeout(id); mq.removeEventListener('change', apply); };
  }, []);

  const refreshSidebar = useCallback(async () => {
    try {
      const [rows, drafts, stat] = await Promise.all([
        listChatThreads(filter, search),
        listPendingDrafts(),
        getChatMetrics(),
      ]);
      setThreads(rows);
      setPendingDrafts(drafts);
      setMetrics(stat);
    } catch (err) {
      setToastError(err instanceof Error ? err.message : 'Could not load chat history.');
    } finally {
      setLoadingThreads(false);
    }
  }, [filter, search]);

  const loadSources = useCallback(async () => {
    try {
      setSources(await listMemorySources());
    } catch (err) {
      setToastError(err instanceof Error ? err.message : 'Could not load connected platforms.');
    } finally {
      setLoadingSources(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => { void refreshSidebar(); }, 0);
    return () => window.clearTimeout(id);
  }, [refreshSidebar]);

  useEffect(() => {
    const id = window.setTimeout(() => { void loadSources(); }, 0);
    const onFocus = () => { void loadSources(); void refreshSidebar(); };
    window.addEventListener('focus', onFocus);
    return () => { window.clearTimeout(id); window.removeEventListener('focus', onFocus); };
  }, [loadSources, refreshSidebar]);

  const handleLiveEvent = useCallback(() => {
    void refreshSidebar();
  }, [refreshSidebar]);
  useChatEvents(handleLiveEvent);

  const lastMessageText = messages[messages.length - 1]?.text ?? '';
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages.length, lastMessageText]);

  const selectThread = async (id: string) => {
    stop();
    setActiveThreadId(id);
    setDrawer(null);
    setLoadingThread(true);
    setToastError(null);
    if (typeof window !== 'undefined' && window.innerWidth <= 960) setSidebarOpen(false);
    try {
      const detail = await getChatThread(id);
      setMessages(detail.messages.map(dtoToMessage));
    } catch (err) {
      setToastError(err instanceof Error ? err.message : 'Could not open thread.');
    } finally {
      setLoadingThread(false);
    }
  };

  const runPrompt = useCallback(
    (promptText: string, isRetry = false) => {
      const q = promptText.trim();
      if (!q || streaming) return;
      setToastError(null);
      setQuestion('');
      const enabled = sources.length > 0 ? sources.map((s) => s.provider).filter((p) => !disabledProviders.has(p)) : undefined;
      void send({
        question: q,
        threadId: activeThreadId || undefined,
        providers: enabled,
        isRetry,
        onThreadBound: (tid) => setActiveThreadId(tid),
        onUserMessage: (msg) => setMessages((prev) => [...prev, msg]),
        onAssistantStart: (msg) => setMessages((prev) => [...prev, msg]),
        onAssistantPatch: (id, updater) =>
          setMessages((prev) => prev.map((m) => (m.id === id ? updater(m) : m))),
        onDraft: () => void refreshSidebar(),
        onComplete: () => void refreshSidebar(),
      });
    },
    [activeThreadId, disabledProviders, refreshSidebar, send, sources, streaming]
  );

  const handleNewChat = () => {
    stop();
    setActiveThreadId('');
    setMessages([]);
    setDrawer(null);
    setQuestion('');
    setToastError(null);
  };

  const handleDeleteThread = async (id: string) => {
    try {
      await deleteChatThread(id);
      if (id === activeThreadId) handleNewChat();
      await refreshSidebar();
    } catch (err) {
      setToastError(err instanceof Error ? err.message : 'Could not delete thread.');
    }
  };

  const handleSync = async (provider: string) => {
    setSyncingProvider(provider);
    setToastError(null);
    try {
      await syncMemorySource(provider);
      await loadSources();
    } catch (err) {
      setToastError(err instanceof Error ? err.message : `Could not sync ${provider}.`);
    } finally {
      setSyncingProvider(null);
    }
  };

  const handleUpdateDraft = (msgId: string, updated: ActionDraftDTO) => {
    setMessages((prev) =>
      prev.map((m) =>
        m.id !== msgId ? m : { ...m, drafts: (m.drafts ?? []).map((d) => (d.id === updated.id ? updated : d)) }
      )
    );
    void refreshSidebar();
  };

  const handleFeedbackSaved = (msgId: string, fb: FeedbackData) => {
    setMessages((prev) => prev.map((m) => (m.id === msgId ? { ...m, feedback: fb } : m)));
    void refreshSidebar();
  };

  const lastCitations = [...messages].reverse().find((m) => m.citations?.length)?.citations ?? [];

  return (
    <div className={styles.shell}>
      {(sidebarOpen || drawer) && (
        <div
          className={styles.mobileBackdrop}
          onClick={() => { setSidebarOpen(false); setDrawer(null); }}
          aria-hidden="true"
        />
      )}

      <ChatSidebar
        open={sidebarOpen}
        loading={loadingThreads}
        threads={threads}
        pendingDrafts={pendingDrafts}
        metrics={metrics}
        activeThreadId={activeThreadId}
        filter={filter}
        search={search}
        onFilterChange={setFilter}
        onSearchChange={setSearch}
        onSelectThread={(id) => void selectThread(id)}
        onNewChat={handleNewChat}
        onDeleteThread={(id) => void handleDeleteThread(id)}
        onClose={() => setSidebarOpen(false)}
      />

      <div className={styles.canvas}>
        <div className={styles.canvasToolbar}>
          {!sidebarOpen && (
            <button type="button" className={styles.toolbarBtn} onClick={() => setSidebarOpen(true)} aria-label="Open history">
              <PanelLeftOpen size={15} /><span>History</span>
            </button>
          )}
          {connectionState === 'reconnecting' && <span className={styles.connPill}>Reconnecting…</span>}
          {!drawer && lastCitations.length > 0 && (
            <button type="button" className={`${styles.toolbarBtn} ${styles.toolbarBtnRight}`} onClick={() => setDrawer({ kind: 'sources', citations: lastCitations })} aria-label="Open sources">
              <BookOpen size={14} /><span>Sources ({lastCitations.length})</span>
            </button>
          )}
        </div>

        <div className={styles.scrollArea} ref={scrollRef} role="log" aria-live="polite">
          {toastError && <div className={styles.inlineToast} role="alert">{toastError}</div>}
          {loadingThread ? (
            <div className={styles.emptyHero}><p className={styles.emptySub}>Loading conversation…</p></div>
          ) : messages.length === 0 ? (
            <EmptyChatHero onPick={(prompt) => runPrompt(prompt)} />
          ) : (
            <div className={styles.threadInner}>
              {messages.map((msg, idx) => (
                <ChatMessageItem
                  key={msg.id}
                  msg={msg}
                  copied={copiedId === msg.id}
                  onCopy={() => {
                    void navigator.clipboard.writeText(msg.text).catch(() => null);
                    setCopiedId(msg.id);
                    window.setTimeout(() => setCopiedId((cur) => (cur === msg.id ? null : cur)), 1500);
                  }}
                  onRetry={() => {
                    const prevUser = [...messages.slice(0, idx)].reverse().find((m) => m.role === 'user');
                    if (prevUser) runPrompt(prevUser.text, true);
                  }}
                  onReconnect={reconnect}
                  onOpenCitation={(citation, index) => setDrawer({ kind: 'citation', citation, index })}
                  onInspectSources={(citations) => setDrawer({ kind: 'sources', citations })}
                  onUpdateDraft={(d) => handleUpdateDraft(msg.id, d)}
                  onFeedbackSaved={(fb) => handleFeedbackSaved(msg.id, fb)}
                />
              ))}
            </div>
          )}
        </div>

        <MessageComposer
          sources={sources}
          loadingSources={loadingSources}
          disabledProviders={disabledProviders}
          syncingProvider={syncingProvider}
          question={question}
          streaming={streaming}
          onQuestionChange={setQuestion}
          onToggleProvider={(p) => setDisabledProviders((prev) => { const n = new Set(prev); if (n.has(p)) n.delete(p); else n.add(p); return n; })}
          onSyncProvider={(p) => void handleSync(p)}
          onInspectSync={(provider) => setDrawer({ kind: 'sync', provider })}
          onSend={() => runPrompt(question)}
          onStop={stop}
        />
      </div>

      <CitationDrawer
        drawer={drawer}
        sources={sources}
        syncingProvider={syncingProvider}
        onSelectCitation={(citation, index) => setDrawer({ kind: 'citation', citation, index })}
        onSyncProvider={(p) => void handleSync(p)}
        onClose={() => setDrawer(null)}
      />
    </div>
  );
}
