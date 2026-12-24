import { Tabs } from 'radix-ui'
import { buildGuides, requestExamples } from '../services/guides'
import { CopyBlock } from './CopyField'

export function Guides({ root, token }: { root: string; token: string | null }) {
  const guides = buildGuides(root, token)
  return (
    <Tabs.Root defaultValue={guides[0]!.id} className="grid gap-4">
      <Tabs.List aria-label="Клиент" className="flex flex-wrap gap-1.5">
        {guides.map((guide) => (
          <Tabs.Trigger
            key={guide.id}
            value={guide.id}
            className="min-h-11 rounded-[10px] px-4 font-semibold hover:bg-muted aria-selected:bg-accent sm:min-h-10"
          >
            {guide.title}
          </Tabs.Trigger>
        ))}
      </Tabs.List>
      {guides.map((guide) => (
        <Tabs.Content key={guide.id} value={guide.id} className="grid gap-4">
          {guide.limitation && (
            <p className="rounded-[10px] border border-input bg-muted p-3">
              <strong>Ограничение. </strong>
              {guide.limitation}
            </p>
          )}
          <ol className="grid list-decimal gap-2 pl-5">
            {guide.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          {guide.snippets.map((snippet) => (
            <CopyBlock key={snippet.label} label={snippet.label} code={snippet.code} />
          ))}
        </Tabs.Content>
      ))}
    </Tabs.Root>
  )
}

export function Examples() {
  return (
    <ul className="grid list-disc gap-1.5 pl-5">
      {requestExamples.map((example) => (
        <li key={example}>{example}</li>
      ))}
    </ul>
  )
}
