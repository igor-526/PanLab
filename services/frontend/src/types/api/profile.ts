import { z } from 'zod'

export const profileSchema = z.object({
  uuid: z.uuid(),
  workspace_uuid: z.uuid(),
  email: z.string().min(1),
  first_name: z.string().min(1),
  last_name: z.string().min(1),
  middle_name: z.string().nullable(),
  created_at: z.iso.datetime({ offset: true }),
})
export type Profile = z.infer<typeof profileSchema>
