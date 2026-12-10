
const STATUS_LABELS = {
  checking: 'Проверяем соединение',
  online: 'Ассистент на связи',
  config: 'Нужна настройка ключа',
  offline: 'Нет соединения с сервером',
};

export default function StatusBadge({ status = 'checking' }) {
  return (
    <div className={`status-badge status-${status}`} role="status" aria-live="polite">
      <span className="status-badge__dot" />
      <span>{STATUS_LABELS[status] || STATUS_LABELS.checking}</span>
    </div>
  );
}
