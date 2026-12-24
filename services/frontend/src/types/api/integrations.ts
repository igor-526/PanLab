import { z } from 'zod'

const date = z.iso.datetime({ offset: true })

export const tokenStatusSchema = z.object({
  exists: z.boolean(),
  created_at: date.nullable(),
  rotated_at: date.nullable(),
})
export type TokenStatus = z.infer<typeof tokenStatusSchema>

export const tokenIssuedSchema = z.object({
  token: z.string().min(1),
  created_at: date,
  rotated_at: date.nullable(),
})
export type TokenIssued = z.infer<typeof tokenIssuedSchema>
