export const capabilities = [
  {
    id: 'world',
    icon: 'globe',
    number: '01',
    title: 'Страны и география',
    description: 'Столицы, языки, население, города и интересные места.',
    source: 'countries.dev',
    prompt: 'Расскажи о Японии: столица, население, языки и интересные места.',
  },
  {
    id: 'space',
    icon: 'orbit',
    number: '02',
    title: 'Космос и NASA',
    description: 'Фото дня, околоземные астероиды и природные события.',
    source: 'NASA Open Data',
    prompt: 'Покажи последнюю фотографию дня NASA и расскажи о ней.',
  },
  {
    id: 'data',
    icon: 'chart',
    number: '03',
    title: 'Данные и валюты',
    description: 'Справочные курсы, история изменений и наглядные графики.',
    source: 'Frankfurter · CBR',
    prompt: 'Построй график динамики EUR к RUB за последние 30 дней.',
  },
  {
    id: 'ideas',
    icon: 'sparkles',
    number: '04',
    title: 'Идеи и объяснения',
    description: 'Разбирайтесь в сложных темах, учитесь и находите решения.',
    source: 'GigaChat',
    prompt: 'Объясни простыми словами, что такое машинное обучение.',
  },
];

export const quickPrompts = [
  'Какие страны входят в Скандинавию?',
  'Что интересного происходит в космосе?',
  'Объясни, как работает искусственный интеллект.',
];
