import { useEffect, useRef, useState } from 'react';

const API_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');
const MAX_HISTORY_MESSAGES = 20;
const CHAT_SESSION_KEY = 'kincha.chat-session.v1';
const MAX_STORED_MESSAGES = 60;

function loadSessionMessages() {
  try {
    const saved = window.sessionStorage.getItem(CHAT_SESSION_KEY);
    if (!saved) return [];

    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) return [];

    return parsed
      .filter((message) => (message?.role === 'user' || message?.role === 'assistant'))
      .slice(-MAX_STORED_MESSAGES);
  } catch {
    return [];
  }
}

export default function useAssistant() {
  const [messages, setMessages] = useState(loadSessionMessages);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking');
  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    const controller = new AbortController();

    async function checkBackend() {
      try {
        const response = await fetch(`${API_URL}/api/health`, { signal: controller.signal });
        if (!response.ok) throw new Error('Backend недоступен');
        const data = await response.json();
        setApiStatus(data.model_configured === false ? 'config' : 'online');
      } catch (error) {
        if (error.name !== 'AbortError') setApiStatus('offline');
      }
    }

    checkBackend();
    return () => controller.abort();
  }, []);

  useEffect(() => {
    try {
      if (messages.length) {
        window.sessionStorage.setItem(
          CHAT_SESSION_KEY,
          JSON.stringify(messages.slice(-MAX_STORED_MESSAGES)),
        );
      } else {
        window.sessionStorage.removeItem(CHAT_SESSION_KEY);
      }
    } catch {
      // Chat remains available even when browser storage is disabled or full.
    }
  }, [messages]);

  useEffect(() => {
    const container = scrollRef.current;
    if (container) {
      container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
    }
  }, [messages, busy]);

  async function sendMessage(text = input) {
    const messageText = text.trim();
    if (!messageText || busy) return;

    const previousMessages = messages;
    setMessages((current) => [...current, { role: 'user', content: messageText }]);
    setInput('');
    if (inputRef.current) inputRef.current.style.height = 'auto';
    setBusy(true);

    const history = previousMessages
      .slice(-MAX_HISTORY_MESSAGES)
      .map((item) => ({
        role: item.role,
        content: item.role === 'user'
          ? item.content
          : (item.historyText || item.content || 'Показан результат работы ассистента.'),
      }))
      .filter((item) => item.content);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: messageText, history }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || `Ошибка сервера: ${response.status}`);

      setApiStatus('online');
      setMessages((current) => [...current, { role: 'assistant', ...payload }]);
    } catch (error) {
      const errorText = String(error.message || error);
      const needsKey = /OPENAI_API_KEY|CLOUD_RU_API_KEY|API-ключ|your-api-key-here/i.test(errorText);
      setApiStatus(needsKey ? 'config' : 'offline');
      setMessages((current) => [...current, {
        role: 'assistant',
        format: 'markdown',
        content: needsKey
          ? '**Не настроен API-ключ модели.** Добавьте ключ Cloud.ru в `.env` в корне проекта и перезапустите FastAPI.'
          : '**Не удалось получить ответ.** Проверьте, запущен ли Backend и доступен ли он по адресу, указанному в `VITE_API_URL`. Затем попробуйте ещё раз.',
        historyText: 'Не удалось получить ответ от сервера.',
      }]);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  function resetChat() {
    if (busy) return;
    setMessages([]);
    setInput('');
    if (inputRef.current) inputRef.current.style.height = 'auto';
    inputRef.current?.focus();
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  function handleInputChange(event) {
    setInput(event.target.value);
    event.target.style.height = 'auto';
    event.target.style.height = `${Math.min(event.target.scrollHeight, 144)}px`;
  }

  return {
    messages,
    input,
    busy,
    apiStatus,
    scrollRef,
    inputRef,
    sendMessage,
    resetChat,
    handleKeyDown,
    handleInputChange,
  };
}
