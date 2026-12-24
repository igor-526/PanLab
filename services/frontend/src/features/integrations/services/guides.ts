export const TOKEN_PLACEHOLDER = '<ваш токен>'
export const MASKED_TOKEN = 'pl_••••••••'

export type Guide = {
  id: string
  title: string
  limitation?: string
  steps: string[]
  snippets: { label: string; code: string }[]
}

export const linkUrl = (root: string, token: string) => `${root}/t/${token}/mcp`
export const headerUrl = (root: string) => `${root}/mcp`

export const requestExamples = [
  'Покажи, какие средства есть в моей таблице косметики.',
  'Найди средства, у которых срок годности истекает в этом году.',
  'Добавь средство «Сыворотка с ниацинамидом» и заполни его колонки.',
  'Создай колонку с формулой, которая считает стоимость за 100 мл.',
  'Удали пустые вспомогательные колонки.',
]

/** Инструкции подключения. Токен подставляется только если он только что выпущен. */
export function buildGuides(root: string, token: string | null): Guide[] {
  const value = token ?? TOKEN_PLACEHOLDER
  const link = linkUrl(root, value)
  const url = headerUrl(root)
  const bearer = `Bearer ${value}`
  return [
    {
      id: 'chatgpt',
      title: 'ChatGPT',
      limitation:
        'Подключение удалённых MCP-серверов в ChatGPT доступно не на всех тарифах и в части регионов. Коннектор принимает только URL, поэтому используйте ссылку с токеном. Заголовок Authorization в интерфейсе не задаётся.',
      steps: [
        'Откройте «Настройки» → «Приложения и коннекторы» → «Расширенные настройки» и включите режим разработчика.',
        'Нажмите «Создать» (добавить коннектор) и введите название, например PanLab.',
        'В поле «URL сервера MCP» вставьте ссылку подключения.',
        'Выберите аутентификацию «Без аутентификации», токен уже находится в ссылке, и сохраните коннектор.',
        'В новом чате включите коннектор через «+» → «Ещё» → «Режим разработчика» и попросите вызвать whoami.',
      ],
      snippets: [{ label: 'Ссылка подключения', code: link }],
    },
    {
      id: 'gemini',
      title: 'Gemini',
      steps: [
        'Установите Gemini CLI и откройте файл ~/.gemini/settings.json.',
        'Добавьте сервер в раздел mcpServers с полем httpUrl.',
        'Перезапустите Gemini CLI и выполните команду /mcp. В списке должен появиться panlab с инструментами.',
      ],
      snippets: [
        {
          label: 'Токен в ссылке',
          code: JSON.stringify({ mcpServers: { panlab: { httpUrl: link } } }, null, 2),
        },
        {
          label: 'Токен в заголовке',
          code: JSON.stringify(
            { mcpServers: { panlab: { httpUrl: url, headers: { Authorization: bearer } } } },
            null,
            2,
          ),
        },
      ],
    },
    {
      id: 'claude',
      title: 'Claude',
      limitation:
        'Claude Desktop добавляет удалённые серверы только через «Коннекторы» и принимает URL без заголовков, поэтому нужна ссылка с токеном. Коннекторы доступны на платных тарифах.',
      steps: [
        'Claude Code. Выполните команду из первого блока. Для заголовка Authorization используйте второй блок.',
        'Проверьте подключение командой claude mcp list или /mcp внутри Claude Code.',
        'Claude Desktop. Откройте «Настройки» → «Коннекторы» → «Добавить пользовательский коннектор».',
        'Введите название PanLab, вставьте ссылку подключения и сохраните.',
      ],
      snippets: [
        {
          label: 'Claude Code, токен в ссылке',
          code: `claude mcp add --transport http panlab ${link}`,
        },
        {
          label: 'Claude Code, токен в заголовке',
          code: `claude mcp add --transport http panlab ${url} --header "Authorization: ${bearer}"`,
        },
        { label: 'Claude Desktop, ссылка', code: link },
      ],
    },
    {
      id: 'other',
      title: 'Cursor и другие',
      steps: [
        'Cursor. Откройте «Settings» → «MCP» → «Add new MCP server» или файл ~/.cursor/mcp.json и вставьте один из конфигов.',
        'Другой клиент. Если он поддерживает Streamable HTTP, укажите ссылку подключения, а при поддержке заголовков можно использовать адрес /mcp и заголовок Authorization.',
        'Если клиент поддерживает только stdio, подключите сервер через мост mcp-remote или аналог.',
      ],
      snippets: [
        {
          label: 'JSON, токен в ссылке',
          code: JSON.stringify({ mcpServers: { panlab: { url: link } } }, null, 2),
        },
        {
          label: 'JSON, токен в заголовке',
          code: JSON.stringify(
            { mcpServers: { panlab: { url, headers: { Authorization: bearer } } } },
            null,
            2,
          ),
        },
      ],
    },
  ]
}
