import { useEffect, useState } from 'react'
import { Check, Copy } from 'lucide-react'
import { Button } from '@/ui/primitives/Button'
import { Input } from '@/ui/primitives/Input'

export function useCopy(value: string) {
  const [state, setState] = useState<'idle' | 'done' | 'failed'>('idle')
  useEffect(() => {
    if (state === 'idle') return
    const timer = setTimeout(() => setState('idle'), 2000)
    return () => clearTimeout(timer)
  }, [state])
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      setState('done')
    } catch {
      setState('failed')
    }
  }
  return { state, copy }
}

function CopyButton({ value, name }: { value: string; name: string }) {
  const { state, copy } = useCopy(value)
  return (
    <>
      <Button
        type="button"
        variant="outline"
        aria-label={'Копировать: ' + name}
        onClick={() => void copy()}
      >
        {state === 'done' ? <Check /> : <Copy />}
        {state === 'done' ? 'Скопировано' : 'Копировать'}
      </Button>
      <span role="status" className="sr-only">
        {state === 'done' ? 'Скопировано' : state === 'failed' ? 'Не удалось скопировать' : ''}
      </span>
      {state === 'failed' && (
        <span className="basis-full text-sm text-destructive">
          Не удалось скопировать. Выделите значение и скопируйте вручную.
        </span>
      )}
    </>
  )
}

export function CopyField({ label, value }: { label: string; value: string }) {
  return (
    <div className="grid gap-1.5">
      <span className="font-medium">{label}</span>
      <div className="flex flex-wrap gap-2">
        <Input
          readOnly
          aria-label={label}
          value={value}
          autoComplete="off"
          onFocus={(event) => event.currentTarget.select()}
          className="min-w-0 flex-1 basis-60 font-mono"
        />
        <CopyButton value={value} name={label} />
      </div>
    </div>
  )
}

export function CopyBlock({ label, code }: { label: string; code: string }) {
  return (
    <div className="grid gap-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium">{label}</span>
        <CopyButton value={code} name={label} />
      </div>
      <pre
        tabIndex={0}
        className="overflow-x-auto rounded-[10px] border border-input bg-muted p-3 font-mono text-sm"
      >
        {code}
      </pre>
    </div>
  )
}
