import {afterEach,describe,expect,it,vi} from 'vitest'
import {normalizeKey,previewIssue,importIssue,jiraError} from './jira'
import {ApiError} from './tickets'

afterEach(()=>vi.unstubAllGlobals())
describe('Jira client',()=>{
 it('normalizes valid keys and rejects unsafe keys',()=>{
  expect(normalizeKey(' sup-123 ')).toBe('SUP-123')
  for(const key of ['SUP-0','../SUP-1','SUP-1/extra',''])expect(()=>normalizeKey(key)).toThrow()
 })
 it('previews with the session token',async()=>{
  const issue={key:'SUP-1',summary:'Demo',status:'Open',priority:'High'}
  const fetcher=vi.fn().mockResolvedValue(new Response(JSON.stringify(issue)))
  vi.stubGlobal('fetch',fetcher)
  expect(await previewIssue('sup-1','demo')).toEqual(issue)
  expect(fetcher.mock.calls[0][0]).toBe('/api/jira/issues/SUP-1')
  expect(fetcher.mock.calls[0][1].headers.get('Authorization')).toBe('Bearer demo')
 })
 it('imports using POST and preserves duplicate response',async()=>{
  const result={ticket_id:'demo-id',created:false}
  const fetcher=vi.fn().mockResolvedValue(new Response(JSON.stringify(result)))
  vi.stubGlobal('fetch',fetcher)
  expect(await importIssue('SUP-1','demo')).toEqual(result)
  expect(fetcher.mock.calls[0][0]).toBe('/api/jira/issues/SUP-1/import')
  expect(fetcher.mock.calls[0][1].method).toBe('POST')
 })
 it('explains unavailable configuration and unauthorized issues',()=>{
  expect(jiraError(new ApiError(503))).toContain('not configured')
  expect(jiraError(new ApiError(404))).toContain('not authorized')
 })
})
