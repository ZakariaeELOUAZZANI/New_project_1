import {useEffect,useState} from 'react'
import {ApiError,request} from './tickets'
import {listDrafts,generateDraft,decideDraft,codeContext,canReview,draftError,type Draft,type Decision,type Identity} from './drafts'

export function DraftPanel({ticketId,token,logout,close}:{ticketId:string;token:string;logout:()=>void;close:()=>void}){
 const [drafts,setDrafts]=useState<Draft[]>([])
 const [role,setRole]=useState<Identity['role']>()
 const [busy,setBusy]=useState(true)
 const [error,setError]=useState('')
 const [repository,setRepository]=useState('')
 const [paths,setPaths]=useState('')
 function fail(e:unknown){if(e instanceof ApiError&&e.status===401)logout();else setError(draftError(e))}
 useEffect(()=>{
  let active=true
  Promise.all([listDrafts(ticketId,token),request<Identity>('/auth/me',undefined,token)])
   .then(([items,identity])=>{if(active){setDrafts(items);setRole(identity.role)}})
   .catch(e=>{if(active)fail(e)}).finally(()=>{if(active)setBusy(false)})
  return ()=>{active=false}
 },[ticketId,token])
 async function perform(action:()=>Promise<void>){
  setBusy(true);setError('')
  try{await action()}catch(e){fail(e)}finally{setBusy(false)}
 }
 const refresh=()=>perform(async()=>setDrafts(await listDrafts(ticketId,token)))
 const generate=()=>{
  let context
  try{context=codeContext(repository,paths)}catch(e){setError(e instanceof Error?e.message:'Invalid code context');return}
  return perform(async()=>{const draft=await generateDraft(ticketId,token,context);setDrafts(old=>[draft,...old])})
 }
 const decide=(id:string,status:Decision)=>perform(async()=>{const draft=await decideDraft(ticketId,id,status,token);setDrafts(old=>old.map(item=>item.id===id?draft:item))})
 return <section className="space-y-4 rounded-xl bg-white p-5" aria-label="AI draft review">
  <h2 className="text-xl font-bold">AI draft review</h2>
  <p>Internal review only. Approval does not send a customer message.</p>
  <fieldset disabled={busy} className="space-y-2 rounded border p-3">
   <legend>Optional GitHub evidence</legend>
   <p className="text-sm">Use only authorized synthetic source files. Selected code may be sent to the AI provider.</p>
   <label className="block">Repository<input className="block w-full rounded border p-2" value={repository} onChange={e=>setRepository(e.target.value)} placeholder="demo/repo" maxLength={200}/></label>
   <label className="block">File paths (one per line, up to five)<textarea className="block w-full rounded border p-2" rows={3} value={paths} onChange={e=>setPaths(e.target.value)} placeholder="api.py"/></label>
  </fieldset>
  <div className="flex flex-wrap gap-2"><button disabled={busy} onClick={generate}>Generate draft</button><button disabled={busy} onClick={refresh}>Refresh</button><button onClick={close}>Close</button></div>
  {busy&&<p role="status">Working…</p>}{error&&<p role="alert">{error}</p>}
  {!busy&&!drafts.length&&<p>No drafts yet.</p>}
  {drafts.map(draft=><article key={draft.id} className="space-y-2 rounded border p-4">
   <strong>{draft.status.replace('_',' ')}</strong>
   <p className="text-sm">{new Date(draft.created_at).toLocaleString()}</p>
   <p className="whitespace-pre-wrap break-words">{draft.reply}</p>
   <h3 className="font-semibold">Sources</h3>
   {draft.sources.length?<ul>{draft.sources.map(s=><li key={s.reference}>{s.kind}: {s.source.title??s.source.path??'Source'}{s.source.position!==undefined?' · chunk '+s.source.position:''}</li>)}</ul>:<p>No cited sources.</p>}
   {draft.reviewed_at&&<p className="text-sm">Reviewed {new Date(draft.reviewed_at).toLocaleString()} by {draft.reviewed_by}</p>}
   {canReview(role,draft.status)&&<div className="flex gap-2"><button disabled={busy} onClick={()=>decide(draft.id,'approved')}>Approve</button><button disabled={busy} onClick={()=>decide(draft.id,'rejected')}>Reject</button></div>}
  </article>)}
 </section>
}
