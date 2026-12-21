import {request,ApiError} from './tickets'

export type DraftStatus = 'pending_review' | 'approved' | 'rejected'
export type Decision = Exclude<DraftStatus,'pending_review'>
export type Draft = {id:string;ticket_id:string;reply:string;sources:{reference:number;kind:string;source:{title?:string;path?:string;position?:number}}[];status:DraftStatus;created_at:string;created_by:string;reviewed_by:string|null;reviewed_at:string|null}
export type Identity = {role:'admin'|'agent'}
const path = (ticket:string) => '/tickets/'+encodeURIComponent(ticket)+'/drafts'
export const listDrafts = (ticket:string,token:string) => request<Draft[]>(path(ticket),undefined,token)
export const generateDraft = (ticket:string,token:string) => request<Draft>(path(ticket),{method:'POST'},token)
export const decideDraft = (ticket:string,id:string,status:Decision,token:string) => request<Draft>(path(ticket)+'/'+encodeURIComponent(id)+'/decision',{method:'PATCH',body:JSON.stringify({status})},token)
export const canReview = (role:Identity['role']|undefined,status:DraftStatus) => role==='admin'&&status==='pending_review'
export function draftError(error:unknown){
 if(error instanceof ApiError){
  if(error.status===503)return 'AI provider is not configured.'
  if(error.status===409)return 'This draft has already been reviewed. Refresh to see the decision.'
  if(error.status===403)return 'Administrator permission required.'
  if(error.status===422)return 'Check the ticket description (1–2000 characters).'
 }
 return 'Unable to complete draft request.'
}
