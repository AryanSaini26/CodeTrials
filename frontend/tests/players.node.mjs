import test from 'node:test';
import assert from 'node:assert/strict';
import {channel,once,tested} from '../public/break/players.mjs';
function fixture(){
  const sent=[],state=new Map();
  return {sent,location:{hostname:'aryansaini.dev'},navigator:{},document:{referrer:'https://www.reddit.com/r/learnSQL/?private=1'},
    localStorage:{getItem:k=>state.get(k),setItem:(k,v)=>state.set(k,v),removeItem:k=>state.delete(k)},
    fetch:async(path,options)=>{sent.push([path,options]);return {ok:true}}};
}
test('starter, reload, repeated runs, solve, completion',async()=>{
 const env=fixture();
 tested(env,[1],[1],false,false);
 assert.equal(env.sent.length,0);
 tested(env,[2],[1],false,false);
 tested({...env},[3],[1],true,false);
 tested(env,[3],[1],true,true);
 tested(env,[3],[1],true,true);
 assert.deepEqual(env.sent.map(x=>x[0]),['/count/break_player_reddit','/count/break_solver','/count/break_finisher']);
 for(const [,o] of env.sent){assert.equal(o.body,undefined);assert.equal(o.credentials,'omit');assert.equal(o.referrerPolicy,'origin')}
});
test('no tracking outside the live site or without usable storage, respect opt outs',async()=>{
 for(const config of [{webdriver:true},{globalPrivacyControl:true},{doNotTrack:'1'}]){
   const env=fixture();env.navigator=config;await once(env,'player');assert.equal(env.sent.length,0);
 }
 for(const change of [x=>x.localStorage.setItem('skip-counts','yes'),x=>x.location.hostname='localhost',x=>x.localStorage.setItem=()=>{throw Error()}]){
   const env=fixture();change(env);await once(env,'player');assert.equal(env.sent.length,0);
 }
});
test('queued browser tabs re-check the local marker',async()=>{
 const env=fixture();let q=Promise.resolve();
 env.navigator.locks={request:(_,fn)=>q=q.then(fn)};
 await Promise.all([once(env,'player'),once({...env},'player')]);assert.equal(env.sent.length,1);
});
test('only a coarse source is sent',()=>{
 assert.equal(channel('https://news.ycombinator.com/item?id=999'),'hn');
 assert.equal(channel('https://notreddit.com/'),'other');
 assert.equal(channel(''),'other');
});
test('confirmed server rejection permits a retry',async()=>{
 const env=fixture(),send=env.fetch;env.fetch=async()=>({ok:false});await once(env,'solver');env.fetch=send;await once(env,'solver');assert.equal(env.sent.length,1)
});
