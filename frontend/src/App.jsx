import ChatMessage from './components/ChatMessage.jsx';
import Icon from './components/Icon.jsx';
import MessageComposer from './components/MessageComposer.jsx';
import StatusBadge from './components/StatusBadge.jsx';
import { capabilities, quickPrompts } from './data/capabilities.js';
import useAssistant from './hooks/useAssistant.js';

function WelcomeChat({ onPrompt }) {
  return (
    <div className="chat-empty-state">
      <div className="chat-empty-state__mark"><Icon name="message" size={22} /></div>
      <p className="section-eyebrow">ВАШ ДИАЛОГ С KINCHA</p>
      <h2>С чего начнём?</h2>
      <p className="chat-empty-state__description">
        Спросите о том, что интересно. Можно начать с одного из вариантов или написать свой вопрос.
      </p>
      <div className="quick-prompts">
        {quickPrompts.map((prompt, index) => (
          <button className="quick-prompt" type="button" key={prompt} onClick={() => onPrompt(prompt)}>
            <span className="quick-prompt__index">0{index + 1}</span>
            <span>{prompt}</span>
            <Icon name="arrow" size={15} />
          </button>
        ))}
      </div>
    </div>
  );
}

function CapabilityCard({ item, onClick }) {
  return (
    <button className="capability-card" type="button" onClick={() => onClick(item.prompt)}>
      <span className="capability-card__top">
        <span className="capability-card__icon"><Icon name={item.icon} size={20} /></span>
        <span className="capability-card__number">{item.number}</span>
      </span>
      <span className="capability-card__title">{item.title}</span>
      <span className="capability-card__description">{item.description}</span>
      <span className="capability-card__source">{item.source}</span>
      <span className="capability-card__arrow"><Icon name="arrow" size={15} /></span>
    </button>
  );
}

export default function App() {
  const {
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
  } = useAssistant();
  const hasConversation = messages.length > 0;

  return (
    <div className={`app-shell${hasConversation ? ' app-shell--chat-active' : ''}`}>
      <header className="topbar">
        <a className="brand-lockup" href="#top" aria-label="KINCHA — на главную">
          <span className="brand-mark">K</span>
          <span className="brand-name-wrap">
            <strong>KINCHA</strong>
            <span>UNIVERSAL AI ASSISTANT</span>
          </span>
        </a>
        <div className="topbar__right">
          <div className="topbar-note"><span className="topbar-note__line" /> ПРОСТРАНСТВО ЗНАНИЙ И ИДЕЙ</div>
          <button className="new-chat-button" type="button" onClick={resetChat} disabled={busy}>
            <Icon name="plus" size={16} />
            <span>Новый диалог</span>
          </button>
        </div>
      </header>

      <main className={`workspace${hasConversation ? ' workspace--chat-active' : ''}`} id="top">
        <section className="overview-column" aria-label="Возможности KINCHA">
          <section className="hero-panel">
            <div className="hero-panel__copy">
              <p className="hero-kicker"><span /> УНИВЕРСАЛЬНЫЙ AI-АССИСТЕНТ</p>
              <h1>Меньше поиска.<br /><em>Больше понимания.</em></h1>
              <p className="hero-description">
                Исследуйте мир, разбирайтесь в сложных темах и находите ответы — в одном диалоге.
              </p>
              <div className="hero-stats">
                <div><strong>10</strong><span>инструментов</span></div>
                <i />
                <div><strong>03</strong><span>источника данных</span></div>
              </div>
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="hero-art__orbit hero-art__orbit--one" />
              <div className="hero-art__orbit hero-art__orbit--two" />
              <div className="hero-art__core">K</div>
              <span className="hero-art__label hero-art__label--top">DISCOVER</span>
              <span className="hero-art__label hero-art__label--side">THINK</span>
              <span className="hero-art__label hero-art__label--bottom">UNDERSTAND</span>
              <span className="hero-art__spark hero-art__spark--one" />
              <span className="hero-art__spark hero-art__spark--two" />
            </div>
          </section>

          <section className="capabilities-section">
            <div className="section-heading">
              <div>
                <p className="section-eyebrow">ОДИН АССИСТЕНТ — МНОГО ВОЗМОЖНОСТЕЙ</p>
                <h2>Чем займёмся сегодня?</h2>
              </div>
              <span className="section-heading__aside">ВЫБЕРИТЕ НАПРАВЛЕНИЕ</span>
            </div>
            <div className="capability-grid">
              {capabilities.map((item) => (
                <CapabilityCard key={item.id} item={item} onClick={sendMessage} />
              ))}
            </div>
          </section>

          <section className="sources-strip" aria-label="Подключённые источники данных">
            <div className="sources-strip__label"><span className="sources-strip__pulse" /> ИСТОЧНИКИ ДАННЫХ</div>
            <div className="source-list">
              <span><Icon name="globe" size={15} /> countries.dev</span>
              <span><Icon name="orbit" size={15} /> NASA Open Data</span>
              <span><Icon name="chart" size={15} /> Frankfurter / CBR</span>
            </div>
          </section>
        </section>

        <section className={`chat-panel${hasConversation ? ' chat-panel--expanded' : ''}`} aria-label="Диалог с KINCHA">
          <header className="chat-panel__header">
            <div className="chat-panel__identity">
              <div className="chat-panel__avatar"><Icon name="sparkles" size={18} /></div>
              <div>
                <p className="section-eyebrow">ЛИЧНЫЙ ПОМОЩНИК</p>
                <h2>{messages.length ? 'Текущий диалог' : 'Новый диалог'}</h2>
              </div>
            </div>
            <StatusBadge status={apiStatus} />
          </header>

          <div className="chat-panel__scroll" ref={scrollRef}>
            {messages.length === 0 ? (
              <WelcomeChat onPrompt={sendMessage} />
            ) : (
              <div className="conversation-list" aria-live="polite">
                {messages.map((message, index) => (
                  <ChatMessage message={message} key={`${message.role}-${index}`} />
                ))}
                {busy && (
                  <div className="typing-indicator" role="status" aria-label="KINCHA формирует ответ">
                    <span className="typing-indicator__avatar"><Icon name="sparkles" size={16} /></span>
                    <span className="typing-indicator__dots"><i /><i /><i /></span>
                    <span className="typing-indicator__label">KINCHA думает</span>
                  </div>
                )}
              </div>
            )}
          </div>

          <footer className="chat-panel__footer">
            <MessageComposer
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              onSubmit={() => sendMessage()}
              inputRef={inputRef}
              disabled={busy}
            />
            <div className="composer-hint">
              <span>Enter — отправить</span>
              <span>Shift + Enter — новая строка</span>
            </div>
          </footer>
        </section>
      </main>

      {!hasConversation && (
        <footer className="page-footer">
          <span>© {new Date().getFullYear()} KINCHA</span>
          <span>Знания начинаются с вопроса.</span>
          <span>POWERED BY GIGACHAT</span>
        </footer>
      )}
    </div>
  );
}
