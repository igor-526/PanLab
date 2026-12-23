import { CrepeBuilder } from '@milkdown/crepe/builder'
import { linkTooltip } from '@milkdown/crepe/feature/link-tooltip'
import { listItem } from '@milkdown/crepe/feature/list-item'
import { placeholder } from '@milkdown/crepe/feature/placeholder'
import { table } from '@milkdown/crepe/feature/table'
import { topBar } from '@milkdown/crepe/feature/top-bar'
import { Plugin } from '@milkdown/kit/prose/state'
import { $prose } from '@milkdown/kit/utils'
import { useEffect, useRef, useState, type RefObject } from 'react'
import './markdown.css'

const locale = {
  'common.confirm': 'Подтвердить',
  'placeholder.text': 'Начните писать…',
  'format.bold': 'Полужирный',
  'format.italic': 'Курсив',
  'format.strikethrough': 'Зачёркнутый',
  'format.inlineCode': 'Код',
  'format.link': 'Ссылка',
  'block.paragraph': 'Абзац',
  'block.heading1': 'Заголовок 1',
  'block.heading2': 'Заголовок 2',
  'block.heading3': 'Заголовок 3',
  'block.heading4': 'Заголовок 4',
  'block.heading5': 'Заголовок 5',
  'block.heading6': 'Заголовок 6',
  'block.quote': 'Цитата',
  'block.divider': 'Разделитель',
  'block.bulletList': 'Маркированный список',
  'block.orderedList': 'Нумерованный список',
  'block.taskList': 'Список задач',
  'block.table': 'Таблица',
  'block.codeBlock': 'Блок кода',
  'link.placeholder': 'Вставьте ссылку…',
  'link.copy': 'Скопировать ссылку',
  'link.edit': 'Изменить ссылку',
  'link.remove': 'Удалить ссылку',
  'table.addRow': 'Добавить строку',
  'table.addColumn': 'Добавить столбец',
  'table.deleteRow': 'Удалить строку',
  'table.deleteColumn': 'Удалить столбец',
  'table.alignLeft': 'По левому краю',
  'table.alignCenter': 'По центру',
  'table.alignRight': 'По правому краю',
}

export function Markdown({
  value,
  editing,
  read,
  onDirty,
}: {
  value: string
  editing: boolean
  read: RefObject<(() => string) | null>
  onDirty: (dirty: boolean) => void
}) {
  const host = useRef<HTMLDivElement>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const root = document.createElement('div')
    host.current!.append(root)
    const editor = new CrepeBuilder({
      root,
      defaultValue: value,
      locale,
      ariaLabel: 'Текст статьи',
      preserveSource: true,
      exclude: ['Image', 'Html'],
      tabIndent: false,
    })
      .addFeature(listItem)
      .addFeature(table)
      .setReadonly(!editing)
    if (editing) {
      editor.addFeature(linkTooltip).addFeature(topBar).addFeature(placeholder)
      // Обычный listener отложен и может сработать уже после ухода со статьи.
      editor.editor.use(
        $prose(
          () =>
            new Plugin({
              view(view) {
                const initial = view.state.doc
                return {
                  update(current, previous) {
                    if (current.state.doc !== previous.doc) onDirty(!current.state.doc.eq(initial))
                  },
                }
              },
            }),
        ),
      )
    }
    let active = true
    void editor
      .create()
      .then(() => {
        if (active) read.current = () => editor.getMarkdown()
        else void editor.destroy()
      })
      .catch(() => {
        if (active) setFailed(true)
      })
    return () => {
      active = false
      if (read.current) void editor.destroy()
      read.current = null
      root.remove()
    }
  }, [value, editing, read, onDirty])
  return (
    <div className="article-content" ref={host}>
      {failed && (
        <p role="alert" className="p-6 text-destructive">
          Не удалось открыть текст. Обновите страницу.
        </p>
      )}
    </div>
  )
}
