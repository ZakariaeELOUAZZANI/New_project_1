export type Status = 'open' | 'in_progress' | 'resolved'
export type Priority = 'low' | 'medium' | 'high'
export type Ticket = {id:string;title:string;description:string;priority:Priority;status:Status}
export function filterTickets(tickets:Ticket[], status:string, priority:string, query:string) {
  const term=query.trim().toLowerCase()
  return tickets.filter(t=>(!status||t.status===status)&&(!priority||t.priority===priority)&&(!term||[t.title,t.description].some(v=>v.toLowerCase().includes(term))))
}
export async function request<T>(path:string, options?:RequestInit):Promise<T> {
  const response=await fetch('/api'+path,{...options,headers:{'Content-Type':'application/json',...options?.headers}})
  if(!response.ok) throw new Error('Request failed ('+response.status+')')
  return response.json() as Promise<T>
}
