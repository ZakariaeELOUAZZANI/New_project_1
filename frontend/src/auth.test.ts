import {afterEach,describe,it,expect,vi} from 'vitest'
import {request,ApiError} from './tickets'

afterEach(()=>vi.unstubAllGlobals())

describe('authenticated requests',()=>{
 it('attaches bearer credentials',async()=>{
  const fetcher=vi.fn().mockResolvedValue(new Response('[]'))
  vi.stubGlobal('fetch',fetcher)
  await request('/tickets',undefined,'demo-token')
  expect(fetcher.mock.calls[0][1].headers.get('Authorization')).toBe('Bearer demo-token')
 })
 it('does not attach credentials to login',async()=>{
  const fetcher=vi.fn().mockResolvedValue(new Response('{}'))
  vi.stubGlobal('fetch',fetcher)
  await request('/auth/login',{method:'POST'})
  expect(fetcher.mock.calls[0][1].headers.has('Authorization')).toBe(false)
 })
 it('preserves unauthorized status',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(null,{status:401})))
  await expect(request('/tickets')).rejects.toMatchObject({status:401})
  await expect(request('/tickets')).rejects.toBeInstanceOf(ApiError)
 })
})
