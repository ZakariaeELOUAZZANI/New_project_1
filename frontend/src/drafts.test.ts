import {afterEach,describe,it,expect,vi} from 'vitest'
import {codeContext,canReview,listDrafts,generateDraft,decideDraft,draftError} from './drafts'
import {ApiError} from './tickets'
afterEach(()=>vi.unstubAllGlobals())
describe('draft review',()=>{
 it('allows only administrators to review pending drafts',()=>{
  expect(canReview('admin','pending_review')).toBe(true)
  expect(canReview('agent','pending_review')).toBe(false)
  expect(canReview(undefined,'pending_review')).toBe(false)
  expect(canReview('admin','approved')).toBe(false)
  expect(canReview('admin','rejected')).toBe(false)
 })
 it('uses authenticated ticket-scoped endpoints',async()=>{
  const fetcher=vi.fn().mockImplementation(()=>Promise.resolve(new Response('{}')))
  vi.stubGlobal('fetch',fetcher)
  await listDrafts('ticket','token')
  await generateDraft('ticket','token')
  await decideDraft('ticket','draft','approved','token')
  expect(fetcher.mock.calls.map(c=>c[0])).toEqual(['/api/tickets/ticket/drafts','/api/tickets/ticket/drafts','/api/tickets/ticket/drafts/draft/decision'])
  expect(fetcher.mock.calls[1][1].method).toBe('POST')
  expect(fetcher.mock.calls[2][1].method).toBe('PATCH')
  expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual({status:'approved'})
  for(const call of fetcher.mock.calls)expect(call[1].headers.get('Authorization')).toBe('Bearer token')
 })
 it('explains provider and conflict errors',()=>{
  expect(draftError(new ApiError(503))).toContain('not configured')
  expect(draftError(new ApiError(409))).toContain('already been reviewed')
 })
})

describe('optional GitHub evidence',()=>{
 it('validates and deduplicates paths',()=>{
  expect(codeContext('','')).toBeUndefined()
  expect(codeContext(' demo/repo ','api.py\napi.py\nservice.py')).toEqual({repository:'demo/repo',paths:['api.py','service.py']})
  expect(()=>codeContext('demo/repo','')).toThrow()
  expect(()=>codeContext('https://github.com/demo/repo','api.py')).toThrow()
  expect(()=>codeContext('demo/repo','a\nb\nc\nd\ne\nf')).toThrow()
 })
 it('sends context only when supplied',async()=>{
  const fetcher=vi.fn().mockImplementation(()=>Promise.resolve(new Response('{}')))
  vi.stubGlobal('fetch',fetcher)
  await generateDraft('ticket','token')
  await generateDraft('ticket','token',{repository:'demo/repo',paths:['api.py']})
  expect(fetcher.mock.calls[0][1].body).toBeUndefined()
  expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({repository:'demo/repo',paths:['api.py']})
 })
})
