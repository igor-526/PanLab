import { createContext, type Dispatch, type SetStateAction } from 'react'

type Selections = Record<string, string[] | undefined>
export const ColumnSelections = createContext<[Selections, Dispatch<SetStateAction<Selections>>]>([
  {},
  () => {},
])
