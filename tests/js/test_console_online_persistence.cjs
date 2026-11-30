const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {plainScript} = require('./_module_source.cjs');

function consoleContext() {
  const block = plainScript('offline-sync.js');
  const updates = plainScript('act-actions.js');
  const nodes = {'network-dot':{}, 'network-status-text':{}, 'network-status-indicator':{}};
  const calls = [], messages = [];
  let failStorage = true, failFetch = false, failAppend = false;
  const context = {
    document:{getElementById:id=>nodes[id]}, navigator:{onLine:true},
    getOfflineActions:()=>[], coordinatedOfflineQueueAvailable:()=>true,
    appendOfflineAction:async()=>{if (failAppend) throw Error('storage full')},
    fetch:async(url,opts)=>{calls.push({url,opts}); if (failFetch) throw Error('network'); return {ok:true,json:async()=>({stage_notes:'Hello'})}},
    localStorage:{setItem(){if (failStorage) throw Error('storage full')}},
    showToast:(message,type)=>messages.push({message,type}), getAuthHeaders:()=>({}),
    // The real authedFetch is covered in test_console_signed_out.cjs; here it is plain fetch (no 401 in these cases).
    authedFetch:(url,opts)=>context.fetch(url,opts),
    S:{queue:[{entry_id:'PK-001',performance_status:'Upcoming',stage_notes:''}], currentCuedItem:null},
    hooks:{updateQueueStatsSummary(){}, applyFilter(){}, renderQueueList(){}, loadQueue:async()=>{}},
    updatePlayerBarState(){}, updatePlayerBarNotes(){},
  };
  vm.createContext(context);vm.runInContext(block+'\n'+updates,context);
  return {context, nodes, calls, messages, setStorage:value=>{failStorage=value}, setFetch:value=>{failFetch=value}, setAppend:value=>{failAppend=value}};
}

test('online changes reach the server even when the local snapshot cannot be written', async()=>{
  const {context,nodes,calls,setStorage} = consoleContext();
  await context.updateStatus('PK-001','Done');
  await context.updateStageNotes('PK-001','Hello');
  assert.deepEqual(calls.map(x=>x.url), ['/api/status/PK-001','/api/performance-notes/PK-001']);
  assert.equal(nodes['network-status-text'].textContent,'Offline copy unavailable');
  setStorage(false);
  assert.equal(context.persistQueueSnapshot(),true);
  assert.equal(nodes['network-status-text'].textContent,'Online');
});

test('unsaved action warning remains through unrelated success and clears after matching server update', async()=>{
  const {context,nodes,setStorage,setFetch,setAppend} = consoleContext();
  setStorage(false);setFetch(true);setAppend(true);
  await context.updateStatus('PK-001','Done');
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  setFetch(false);
  await context.updateStageNotes('PK-001','Hello');
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  await context.updateStatus('PK-001','Done');
  assert.equal(nodes['network-status-text'].textContent,'Online');
});

test('older status success cannot clear a newer failure, but a newer status supersedes it', async()=>{
  const {context,nodes,setStorage,setFetch,setAppend} = consoleContext();
  setStorage(false);setFetch(true);setAppend(true);
  const old = context.beginAction({status:'Performed'});
  await context.updateStatus('PK-001','Done');
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  context.actionReachedServer('update_status','PK-001',old);
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  setFetch(false);
  await context.updateStatus('PK-001','Upcoming');
  assert.equal(nodes['network-status-text'].textContent,'Online');
});

test('cue and uncue share an active-act intent and only newer success clears failures', async()=>{
  const {context,nodes,setStorage,setAppend} = consoleContext();
  setStorage(false);setAppend(true);
  const cueOld = context.beginAction();
  const cueFailed = context.beginAction();
  await context.enqueueOfflineAction('set_active','PK-001',{},cueFailed);
  const uncueFailed = context.beginAction();
  await context.enqueueOfflineAction('uncue',null,{},uncueFailed);
  context.actionReachedServer('set_active','PK-001',cueOld);
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  context.actionReachedServer('uncue',null,context.beginAction());
  assert.equal(nodes['network-status-text'].textContent,'Online');
  setAppend(true);
  await context.enqueueOfflineAction('set_active','PK-001',{},context.beginAction());
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  context.actionReachedServer('set_active','PK-002',context.beginAction());
  assert.equal(nodes['network-status-text'].textContent,'Online');
});

test('a successfully replayed matching queued intent clears its own unsaved warning', async()=>{
  const {context,nodes,setStorage,setAppend} = consoleContext();
  setStorage(false);setAppend(true);
  const failure = context.beginAction({});
  await context.enqueueOfflineAction('uncue',null,{},failure);
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  const queued = [];
  context.appendOfflineAction = async action=>queued.push(action);
  context.getOfflineActions = ()=>queued;
  context.drainOfflineQueue = async (headers, fetch, timeout, acknowledged)=>{
    acknowledged(queued.shift());
    return 1;
  };
  await context.enqueueOfflineAction('uncue',null,{},context.beginAction({}));
  await context.syncOfflineActions();
  assert.equal(nodes['network-status-text'].textContent,'Online');
});

test('status and note warnings are scoped independently per act', async()=>{
  const {context,nodes,setStorage,setAppend} = consoleContext();
  setStorage(false);setAppend(true);
  await context.enqueueOfflineAction('update_status','PK-001',{status:'Performed'},context.beginAction({status:'Performed'}));
  context.actionReachedServer('update_status','PK-002',context.beginAction({status:'Upcoming'}));
  context.actionReachedServer('stage_notes','PK-001',context.beginAction({notes:'different'}));
  assert.match(nodes['network-status-text'].textContent,/not queued/);
  context.actionReachedServer('update_status','PK-001',context.beginAction({status:'Upcoming'}));
  assert.equal(nodes['network-status-text'].textContent,'Online');
});
