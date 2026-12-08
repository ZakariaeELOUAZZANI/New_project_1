import {describe,it,expect} from 'vitest'
import {filterTickets,type Ticket} from './tickets'
const tickets:Ticket[]=[{id:'1',title:'Login error',description:'Demo',priority:'high',status:'open'},{id:'2',title:'Billing',description:'Invoice',priority:'low',status:'resolved'}]
describe('filterTickets',()=>{
 it('combines filters',()=>expect(filterTickets(tickets,'open','high','LOGIN')).toEqual([tickets[0]]))
 it('returns all without filters',()=>expect(filterTickets(tickets,'','','')).toEqual(tickets))
 it('returns no matches',()=>expect(filterTickets(tickets,'resolved','high','')).toEqual([]))
})
