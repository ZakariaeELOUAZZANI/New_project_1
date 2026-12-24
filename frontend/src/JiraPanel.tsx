import {useState,type FormEvent} from 'react'
import {ApiError} from './tickets'
import {normalizeKey,previewIssue,importIssue,jiraError,type JiraIssue} from './jira'

export function JiraPanel({token,logout,onImported}:{token:string;logout:()=>void;onImported:(id:string)=>Promise<void>}){
 const [key,setKey]=useState('')
 const [issue,setIssue]=useState<JiraIssue|null>(null)
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 const [message,setMessage]=useState('')
 function fail(e:unknown){if(e instanceof ApiError&&e.status===401)logout();else setError(jiraError(e))}
 async function preview(e:FormEvent){
  e.preventDefault();setError('');setMessage('');setIssue(null)
  let normalized:string
  try{normalized=normalizeKey(key)}catch{setError('Enter a valid Jira issue key.');return}
  setBusy(true)
  try{setIssue(await previewIssue(normalized,token))}catch(e){fail(e)}finally{setBusy(false)}
 }
 async function importPreview(){
  if(!issue)return
  setBusy(true);setError('');setMessage('')
  try{
   const result=await importIssue(issue.key,token)
   setMessage(result.created?'Ticket imported.':'Ticket already imported.')
   await onImported(result.ticket_id)
  }catch(e){fail(e)}finally{setBusy(false)}
 }
 return <section className="space-y-3 rounded-xl bg-white p-5" aria-label="Jira import">
  <h2 className="font-bold">Import from Jira</h2>
  <p>Preview an authorized issue before creating a local ticket. Jira is read-only.</p>
  <form onSubmit={preview} className="flex flex-wrap gap-2">
   <label>Issue key <input required disabled={busy} maxLength={31} placeholder="SUP-123" value={key} onChange={e=>{setKey(e.target.value);setIssue(null);setMessage('');setError('')}}/></label>
   <button disabled={busy}>Preview issue</button>
  </form>
  {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
  {busy&&<p role="status">Working…</p>}
  {issue&&<article className="space-y-2 rounded border p-3"><strong>{issue.key}: {issue.summary}</strong><p>Status: {issue.status} · Priority: {issue.priority}</p><button disabled={busy} onClick={importPreview}>Import ticket</button></article>}
 </section>
}
