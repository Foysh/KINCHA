import Icon from './Icon.jsx';

export default function MessageComposer({ value, onChange, onKeyDown, onSubmit, inputRef, disabled }) {
  return (
    <form
      className="composer"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <textarea
        ref={inputRef}
        value={value}
        onChange={onChange}
        onKeyDown={onKeyDown}
        placeholder="Спросите о чём угодно…"
        rows={1}
        maxLength={4000}
        disabled={disabled}
        aria-label="Сообщение для KINCHA"
      />
      <button
        className="composer__send"
        type="submit"
        disabled={disabled || !value.trim()}
        aria-label="Отправить сообщение"
        title="Отправить сообщение"
      >
        <Icon name="send" size={18} />
      </button>
    </form>
  );
}
