import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

function getPath(source, pointer) {
  if (!pointer || pointer === '/') return source;
  return pointer
    .split('/')
    .filter(Boolean)
    .reduce((current, part) => {
      const key = part.replace(/~1/g, '/').replace(/~0/g, '~');
      return current == null ? undefined : current[key];
    }, source);
}

function resolve(value, dataModel) {
  if (value && typeof value === 'object' && !Array.isArray(value) && value['@path']) {
    return getPath(dataModel, value['@path']);
  }
  return value;
}

function formatRate(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return '—';
  return new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 4 }).format(numeric);
}

function formatAxisDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return value;
  return new Intl.DateTimeFormat('ru-RU', { day: '2-digit', month: '2-digit' }).format(new Date(`${value}T00:00:00`));
}

function CurrencyRatesTable({ rows = [] }) {
  const safeRows = Array.isArray(rows) ? rows : [];
  return (
    <div className="a2ui-table-wrap">
      <table className="rates-table">
        <caption className="sr-only">Справочные курсы валют к российскому рублю</caption>
        <thead><tr><th>Валюта</th><th>Название</th><th>Курс к RUB</th></tr></thead>
        <tbody>
          {safeRows.map((row) => (
            <tr key={row.code}>
              <td><strong>{row.code}</strong></td>
              <td>{row.name}</td>
              <td className="numeric">{formatRate(row.rate_rub)} ₽</td>
            </tr>
          ))}
        </tbody>
      </table>
      {safeRows.length === 0 && <p className="muted">Нет строк для отображения.</p>}
    </div>
  );
}

function RateHistoryChart({ points = [], currency = '' }) {
  const data = Array.isArray(points) ? points : [];
  return (
    <div className="chart-wrap">
      {data.length === 0 ? (
        <div className="chart-empty">Недостаточно точек для построения графика.</div>
      ) : (
        <ResponsiveContainer width="100%" height={290}>
          <LineChart data={data} margin={{ top: 10, right: 12, left: 2, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 4" stroke="#dce5de" />
            <XAxis dataKey="date" tickFormatter={formatAxisDate} tick={{ fontSize: 10, fill: '#647366' }} minTickGap={24} />
            <YAxis tick={{ fontSize: 10, fill: '#647366' }} width={74} />
            <Tooltip labelFormatter={formatAxisDate} formatter={(value) => [`${formatRate(value)} ₽`, `${currency}/RUB`]} contentStyle={{ borderRadius: 0, borderColor: '#cbd9cf', fontSize: 11 }} />
            <Line type="monotone" dataKey="rate" name={`${currency}/RUB`} stroke="#F3A250" strokeWidth={2.5} dot={false} activeDot={{ r: 5, fill: '#172713', stroke: '#F3A250', strokeWidth: 2 }} />
          </LineChart>
        </ResponsiveContainer>
      )}
      <div className="chart-foot">Значение — рублей за 1 {currency}. Показаны доступные наблюдения API.</div>
    </div>
  );
}

function A2UIComponent({ id, components, dataModel, ancestors = [] }) {
  if (!id || ancestors.includes(id)) return null;
  const item = components.get(id);
  if (!item) return null;
  const nextAncestors = [...ancestors, id];
  const children = (ids) => (Array.isArray(ids) ? ids.map((childId) => (
    <A2UIComponent key={childId} id={childId} components={components} dataModel={dataModel} ancestors={nextAncestors} />
  )) : null);
  const component = item.component;

  switch (component) {
    case 'Column':
      return <div className="a2ui-column">{children(item.children)}</div>;
    case 'Row':
      return <div className="a2ui-row">{children(item.children)}</div>;
    case 'Card':
      return <section className="a2ui-card"><A2UIComponent id={item.child} components={components} dataModel={dataModel} ancestors={nextAncestors} /></section>;
    case 'Text': {
      const text = resolve(item.text, dataModel) ?? '';
      return <div className={item.variant === 'caption' ? 'a2ui-text caption' : 'a2ui-text'}><ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: ({ node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" /> }}>{String(text)}</ReactMarkdown></div>;
    }
    case 'Divider':
      return <hr className="a2ui-divider" />;
    case 'List':
      return <ul className="a2ui-list">{children(item.children)}</ul>;
    case 'CurrencyRatesTable':
      return <CurrencyRatesTable rows={resolve(item.rows, dataModel)} />;
    case 'RateHistoryChart':
      return <RateHistoryChart points={resolve(item.points, dataModel)} currency={resolve(item.currency, dataModel)} />;
    default:
      return <div className="a2ui-unsupported">Компонент каталога «{String(component)}» не поддержан этим интерфейсом.</div>;
  }
}

export default function A2UIRenderer({ messages = [] }) {
  const createMessage = messages.find((message) => message?.createSurface);
  if (!createMessage) return <div className="a2ui-unsupported">Не удалось распознать A2UI surface.</div>;
  const surface = createMessage.createSurface;
  const components = new Map((surface.components || []).map((component) => [component.id, component]));
  const dataModel = surface.dataModel || {};
  return (
    <div className="a2ui-surface" data-protocol-version={createMessage.version || '1.0'}>
      <A2UIComponent id="root" components={components} dataModel={dataModel} />
    </div>
  );
}
