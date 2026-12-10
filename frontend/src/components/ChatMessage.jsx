import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import A2UIRenderer from './A2UIRenderer.jsx';
import Icon from './Icon.jsx';

function MarkdownContent({ content }) {
  return (
    <div className="markdown-content">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
          img: ({ node, ...props }) => <img {...props} loading="lazy" />,
        }}
      >
        {content || ''}
      </ReactMarkdown>
    </div>
  );
}

function AssistantContent({ message }) {
  if (message.format === 'a2ui') {
    return <A2UIRenderer messages={message.messages || []} />;
  }
  return <MarkdownContent content={message.content} />;
}

export default function ChatMessage({ message }) {
  const isAssistant = message.role === 'assistant';

  return (
    <article className={`chat-message chat-message--${message.role}`}>
      {isAssistant ? (
        <div className="chat-message__avatar" aria-hidden="true"><Icon name="sparkles" size={17} /></div>
      ) : null}
      <div className="chat-message__content">
        <div className="chat-message__meta">{isAssistant ? 'KINCHA' : 'ВЫ'}</div>
        <div className={isAssistant ? 'chat-message__bubble chat-message__bubble--assistant' : 'chat-message__bubble chat-message__bubble--user'}>
          {isAssistant ? <AssistantContent message={message} /> : message.content}
        </div>
      </div>
    </article>
  );
}
