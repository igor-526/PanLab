import type { ReactNode } from 'react'
import { Dialog } from 'radix-ui'
import { X } from 'lucide-react'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description: string
  children: ReactNode
  footer: ReactNode
}
/** Панель справа с заголовком, прокручиваемым содержимым и закреплённым низом. */
export function Drawer({ open, onOpenChange, title, description, children, footer }: Props) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
        <Dialog.Content className="fixed inset-y-0 right-0 z-30 flex w-full max-w-xl flex-col border-l bg-background shadow-xl outline-none">
          <header className="flex items-start gap-3 border-b p-4 sm:px-6">
            <div className="mr-auto">
              <Dialog.Title>{title}</Dialog.Title>
              <Dialog.Description className="mt-1 text-sm text-muted-foreground">
                {description}
              </Dialog.Description>
            </div>
            <Dialog.Close
              aria-label="Закрыть"
              className="grid size-11 shrink-0 place-items-center rounded-lg hover:bg-muted"
            >
              <X size={18} />
            </Dialog.Close>
          </header>
          <div className="min-h-0 flex-1 overflow-y-auto p-4 sm:px-6">{children}</div>
          <footer className="flex flex-wrap justify-end gap-2 border-t p-4 sm:px-6">
            {footer}
          </footer>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
