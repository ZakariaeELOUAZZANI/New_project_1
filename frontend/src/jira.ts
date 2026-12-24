import {request,ApiError} from './tickets'

export type JiraIssue = {key:string;summary:string;status:string;priority:string}
export type JiraImport = {ticket_id:string;created:boolean}
export function normalizeKey(value:string){
 const key=value.trim().toUpperCase()
 if(!/^[A-Z][A-Z0-9]{0,19}-[1-9][0-9]{0,9}$/.test(key)) throw new Error('Enter a valid Jira issue key.')
 return key
}
const path=(key:string)=>'/jira/issues/'+encodeURIComponent(normalizeKey(key))
export const previewIssue=(key:string,token:string)=>request<JiraIssue>(path(key),undefined,token)
export const importIssue=(key:string,token:string)=>request<JiraImport>(path(key)+'/import',{method:'POST'},token)
export function jiraError(error:unknown){
 if(error instanceof ApiError){
  if(error.status===503)return 'Jira is not configured for this workspace.'
  if(error.status===404)return 'Issue not found or not authorized.'
  if(error.status===502)return 'Unable to retrieve the Jira issue.'
 }
 return 'Unable to complete Jira request.'
}
