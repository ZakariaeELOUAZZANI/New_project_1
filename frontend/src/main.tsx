import React, {useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {filterTickets,request,ApiError,type Ticket,type Priority,type Status} from './tickets'
import {DraftPanel} from './DraftPanel'
import {JiraPanel} from './JiraPanel'
import './style.css'

function App(){
 const [token,setToken]=useState<string|null>(null)
 const [email,setEmail]=useState('')
 const [password,setPassword]=useState('')
 const [error,setError]=useState('')
 const [busy,setBusy]=useState(false)
 const logout=()=>{setToken(null);setPassword('');setError('')}
 async function login(e:React.FormEvent){
  e.preventDefault();setBusy(true);setError('')
  try{
   const result=await request<{access_token:string}>('/auth/login',{method:'POST',body:JSON.stringify({email,password})})
   setToken(result.access_token)
  }catch(e){setError(e instanceof ApiError&&e.status===401?'Invalid credentials':'Unable to sign in')}
  finally{setPassword('');setBusy(false)}
 }
 if(token)return <Dashboard token={token} logout={logout}/>
 return <main className="mx-auto max-w-md space-y-4 p-6"><h1 className="text-3xl font-bold">AI Support Hub</h1><form onSubmit={login} className="grid gap-4 rounded-xl bg-white p-5"><h2 className="font-bold">Sign in</h2>{error&&<p role="alert">{error}</p>}<label>Email<input className="block w-full" type="email" autoComplete="username" required value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input className="block w-full" type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>{busy?'Signing in…':'Sign in'}</button></form></main>
}

function Dashboard({token,logout}:{token:string;logout:()=>void}){
 function handleError(e:unknown){if(e instanceof ApiError&&e.status===401)logout();else setError(String(e))}

 const [selected,setSelected]=useState<string|null>(null)
 const [tickets,setTickets]=useState<Ticket[]>([])
 const [title,setTitle]=useState('')
 const [description,setDescription]=useState('')
 const [priority,setPriority]=useState<Priority>('medium')
 const [statusFilter,setStatusFilter]=useState('')
 const [priorityFilter,setPriorityFilter]=useState('')
 const [query,setQuery]=useState('')
 const [error,setError]=useState('')
 const [busy,setBusy]=useState(true)
 useEffect(()=>{request<Ticket[]>('/tickets',undefined,token).then(setTickets).catch(handleError).finally(()=>setBusy(false))},[token])
 async function create(e:React.FormEvent){
  e.preventDefault();setBusy(true);setError('')
  try{const t=await request<Ticket>('/tickets',{method:'POST',body:JSON.stringify({title,description,priority})},token);setTickets(old=>[...old,t]);setTitle('');setDescription('')}
  catch(e){handleError(e)}finally{setBusy(false)}
 }
 async function change(id:string,status:Status){
  setBusy(true);setError('')
  try{const t=await request<Ticket>('/tickets/'+id,{method:'PATCH',body:JSON.stringify({status})},token);setTickets(old=>old.map(x=>x.id===id?t:x))}
  catch(e){handleError(e)}finally{setBusy(false)}
 }
 return <main className="mx-auto max-w-6xl space-y-6 p-6">
 <header><p className="text-sm text-slate-500">Support workspace · Local demo</p><h1 className="text-3xl font-bold">AI Support Hub</h1><button onClick={logout}>Sign out</button></header>
 <section className="grid grid-cols-3 gap-3">{(['open','in_progress','resolved'] as Status[]).map(s=><div key={s} className="rounded-xl bg-white p-4"><p>{s.replace('_',' ')}</p><strong className="text-2xl">{tickets.filter(t=>t.status===s).length}</strong></div>)}</section>
 {error&&<p role="alert" className="text-red-700">{error}</p>}
 {busy&&<p role="status">Working…</p>}
 <form onSubmit={create} className="grid gap-3 rounded-xl bg-white p-5"><h2 className="font-bold">Create ticket</h2><label>Title<input className="block w-full" required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>Description<textarea className="block w-full" required maxLength={5000} value={description} onChange={e=>setDescription(e.target.value)}/></label><label>Priority <select value={priority} onChange={e=>setPriority(e.target.value as Priority)}>{['low','medium','high'].map(p=><option key={p}>{p}</option>)}</select></label><button disabled={busy}>Create ticket</button></form>
 <JiraPanel token={token} logout={logout} onImported={async id=>{setTickets(await request<Ticket[]>('/tickets',undefined,token));setStatusFilter('');setPriorityFilter('');setQuery('');setSelected(id)}}/>
 <section className="space-y-3 rounded-xl bg-white p-5"><h2 className="font-bold">Tickets</h2><div className="flex flex-wrap gap-2"><input aria-label="Search tickets" placeholder="Search tickets" value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="Filter status" value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}><option value="">All statuses</option>{['open','in_progress','resolved'].map(s=><option key={s}>{s}</option>)}</select><select aria-label="Filter priority" value={priorityFilter} onChange={e=>setPriorityFilter(e.target.value)}><option value="">All priorities</option>{['low','medium','high'].map(p=><option key={p}>{p}</option>)}</select></div>
 <div className="overflow-x-auto"><table className="w-full text-left"><thead><tr><th>Ticket</th><th>Priority</th><th>Status</th></tr></thead><tbody>{filterTickets(tickets,statusFilter,priorityFilter,query).map(t=><tr key={t.id} className="border-t"><td className="p-3"><strong>{t.title}</strong> <button type="button" onClick={()=>setSelected(t.id)}>Review drafts</button><p className="whitespace-pre-wrap break-words text-sm">{t.description}</p></td><td>{t.priority}</td><td><select aria-label={'Status for '+t.title} disabled={busy} value={t.status} onChange={e=>change(t.id,e.target.value as Status)}>{['open','in_progress','resolved'].map(s=><option key={s}>{s}</option>)}</select></td></tr>)}</tbody></table></div>{!filterTickets(tickets,statusFilter,priorityFilter,query).length&&!busy&&<p>No matching tickets.</p>}</section>{selected&&<DraftPanel key={selected} ticketId={selected} token={token} logout={logout} close={()=>setSelected(null)}/>}</main>
}
createRoot(document.getElementById('root')!).render(<App/>)
