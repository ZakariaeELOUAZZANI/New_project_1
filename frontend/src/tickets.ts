export type Status = 'open' | 'in_progress' | 'resolved'
export type Priority = 'low' | 'medium' | 'high'
export type Ticket = {id:string;title:string;description:string;priority:Priority;status:Status}
export function filterTickets(tickets:Ticket[], status:string, priority:string, query:string) {
  const term=query.trim().toLowerCase()
  return tickets.filter(t=>(!status||t.status===status)&&(!priority||t.priority===priority)&&(!term||[t.title,t.description].some(v=>v.toLowerCase().includes(term))))
}
export class ApiError extends Error {
  constructor(public status:number){super('Request failed ('+status+')')}
}
export async function request<T>(path:string, options?:RequestInit, token?:string):Promise<T> {
  const headers=new Headers(options?.headers)
  headers.set('Content-Type','application/json')
  if(token) headers.set('Authorization','Bearer '+token)
  const response=await fetch('/api'+path,{...options,headers})
  if(!response.ok) throw new ApiError(response.status)
  return response.json() as Promise<T>
}
