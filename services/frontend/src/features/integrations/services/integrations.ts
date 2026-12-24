import { z } from 'zod'
import { request } from '@/api/client'
import { tokenIssuedSchema, tokenStatusSchema } from '@/types/api/integrations'

const path = '/auth/integration-token'

export const getTokenStatus = () => request(path, tokenStatusSchema)
export const issueToken = () => request(path, tokenIssuedSchema, undefined, 'POST')
export const revokeToken = () => request(path, z.undefined(), undefined, 'DELETE')
