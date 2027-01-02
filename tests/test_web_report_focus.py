"""Synthetic full inline UI regression; no native browser or network."""
import shutil
import subprocess
import unittest
from pathlib import Path


class WebReportFocusTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node needed for isolated UI fixture")
    def test_replacing_report_restores_hidden_focus_without_stealing_visible_focus(self):
        page = Path(__file__).resolve().parents[1] / "netscope/static/index.html"
        script = r'''
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const path=process.argv[1];
const html=fs.readFileSync(path,'utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const bytes=Buffer.from(html);
const git=crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
console.log('HTML git:',git,'sha256:',crypto.createHash('sha256').update(bytes).digest('hex'));
const parentIds={
 technicalSummary:'details',downloadReport:'details',selectReportText:'details',raw:'details',
 statusOnlySummary:'statusOnly',statusOnlyFormat:'statusOnly',statusOnlyText:'statusOnly',
 copyStatusOnly:'statusOnly',downloadStatusOnly:'statusOnly',
 details:'result',statusOnly:'result',clearResult:'result',checks:'result',findings:'result'
};
const hiddenControls=Object.keys(parentIds).filter(id=>!['details','statusOnly','checks','findings'].includes(id));
const persistent=['target','diagnose','language','theme','outside','body'];
function environment(){
 const ids=new Map(),queries=new Map(),calls=[],focusLog=[],queue=[];
 let doc;
 class N{
  constructor(id=''){this.id=id;this.textContent='';this.value='';this.hidden=false;this.open=false;this.disabled=false;this.attrs=new Map();this.events=new Map();this.children=[];this.q=new Map();this.dataset={};this.style={removeProperty(){}};this.options=id==='theme'?['dark','light','system'].map(value=>({value})):[{value:'json'},{value:'text'}]}
  get parentNode(){return parentIds[this.id]?byId(parentIds[this.id]):null}
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=items}
  getAttribute(k){return this.attrs.has(k)?this.attrs.get(k):null}
  setAttribute(k,v){this.attrs.set(k,String(v))}
  hasAttribute(k){return this.attrs.has(k)}
  removeAttribute(k){this.attrs.delete(k)}
  addEventListener(k,f){const a=this.events.get(k)||[];a.push(f);this.events.set(k,a)}
  emit(k,opts={}){return Promise.all((this.events.get(k)||[]).map(f=>f({target:this,currentTarget:this,...opts})))}
  querySelector(k){if(k==='summary'&&this.id==='details')return byId('technicalSummary');if(k==='summary'&&this.id==='statusOnly')return byId('statusOnlySummary');if(!this.q.has(k))this.q.set(k,new N(k));return this.q.get(k)}
  querySelectorAll(k){if(k==='.check dd')return this.children.map(x=>x.children[1]);return []}
  contains(other){for(let n=other;n;n=n.parentNode)if(n===this)return true;return false}
  focus(){focusLog.push({id:this.id,visible:visible(this),disabled:this.disabled});if(visible(this)&&!this.disabled)doc.activeElement=this}
  getClientRects(){return visible(this)?[{}]:[]}
 }
 function visible(n){
  for(let p=n;p;p=p.parentNode){
   if(p.hidden)return false;
   if((p.id==='details'||p.id==='statusOnly')&&!p.open&&p!==n&&n!==p.querySelector('summary'))return false;
  }return true;
 }
 function byId(id){if(!ids.has(id)){const n=new N(id),raw=html.match(new RegExp('<[^>]*\\bid="'+id+'"[^>]*>'))?.[0]||'';n.hidden=/\bhidden\b/.test(raw);n.disabled=/\bdisabled\b/.test(raw);ids.set(id,n)}return ids.get(id)}
 const root=new N('root');
 doc={getElementById:byId,documentElement:root,body:byId('body'),createElement:tag=>new N(tag),querySelector:k=>{if(!queries.has(k))queries.set(k,new N(k));return queries.get(k)},querySelectorAll:k=>k==='.card'?Array.from({length:6},()=>new N('card')):[],addEventListener(){},activeElement:byId('body')};
 const fetch=(url,o)=>{assert.equal(url,'/api/run');assert.equal(o.method,'POST');const body=JSON.parse(o.body);calls.push(body);
  return new Promise((resolve,reject)=>{queue.push({body,resolve,reject})})};
 const sandbox={document:doc,window:{addEventListener(){},getSelection:()=>null},localStorage:{getItem:k=>k==='netscope-language'?'en':null,setItem(){}},fetch,CSS:{supports:()=>true}};
 vm.runInNewContext(script,sandbox,{filename:'exact-inline.js',timeout:1000});
 function settle(outcome){assert.ok(queue.length);const q=queue.shift();
  if(outcome==='transport')q.reject(Error('fixture transport rejected'));
  else q.resolve({ok:true,status:200,json:async()=>outcome==='malformed'?{ok:true,result:{status:'healthy',host:q.body.host,findings:[{title:'bad'}]}}:{ok:true,action:'diagnose',result:{status:'healthy',host:q.body.host,findings:[],checks:{}}}});
 }
 return {g:byId,doc,calls,focusLog,visible,settle,queue};
}
async function initial(e,outcome='success'){e.g('target').value='first.invalid';const p=e.g('diagnose').emit('click');assert.equal(e.calls.length,1);e.settle(outcome);await p;assert.equal(e.g('result').hidden,false);assert.equal(e.g('clearResult').hidden,false);}
function choose(e,id){e.g('details').open=true;e.g('statusOnly').open=true;const n=e.g(id);assert.ok(e.visible(n),'fixture control is visible: '+id);n.focus();assert.equal(e.doc.activeElement,n,'fixture focus set');e.focusLog.length=0;}
async function begin(e){e.g('target').value='second.invalid';const p=e.g('diagnose').emit('click');assert.equal(e.calls.length,2);assert.equal(e.g('result').getAttribute('aria-busy'),'true');assert.equal(e.g('diagnose').getAttribute('aria-disabled'),'true');return {p};}
async function closeToggles(e){await e.g('details').emit('toggle');await e.g('statusOnly').emit('toggle')}
function assertFocus(e,id,focusCalls){assert.equal(e.doc.activeElement.id,id);assert.ok(e.visible(e.doc.activeElement),'focus hidden: '+e.doc.activeElement.id);if(focusCalls!==undefined)assert.equal(e.focusLog.length,focusCalls)}
async function hiddenCase(id,outcome){
 const e=environment();await initial(e);choose(e,id);const {p}=await begin(e);assertFocus(e,'diagnose',1);await closeToggles(e);assertFocus(e,'diagnose',1);
 await e.g('diagnose').emit('click');assert.equal(e.calls.length,2);assertFocus(e,'diagnose',1);
 e.settle(outcome);await p;assertFocus(e,'diagnose',1);assert.equal(e.g('result').getAttribute('aria-busy'),'false');assert.equal(e.g('diagnose').getAttribute('aria-disabled'),null);assert.equal(e.g('clearResult').hidden,false);
 if(outcome==='success'){assert.equal(JSON.parse(e.g('raw').textContent).host,'second.invalid');assert.equal(e.g('details').hidden,false)}
 else{assert.equal(e.g('raw').textContent,'');assert.equal(e.g('details').hidden,true);assert.equal(e.g('statusOnly').hidden,true)}
}
async function persistentCase(id,outcome,fromHidden){
 const e=environment();await initial(e);choose(e,fromHidden?'raw':id);const {p}=await begin(e);
 // If the user moves to a persistent visible element after reset, the
 // malformed rollback or final response must not steal it.
 if(fromHidden){e.g(id).focus();assert.equal(e.doc.activeElement.id,id);e.focusLog.length=0;}
 assertFocus(e,id,0);await closeToggles(e);assertFocus(e,id,0);
 await e.g('diagnose').emit('click');assert.equal(e.calls.length,2);assertFocus(e,id,0);
 e.settle(outcome);await p;assertFocus(e,id,0);
}
async function clearAfterErrorCase(){
 const e=environment();await initial(e,'malformed');e.g('clearResult').focus();e.focusLog.length=0;
 const {p}=await begin(e);assertFocus(e,'diagnose',1);e.settle('success');await p;assertFocus(e,'diagnose',1);
}
async function repeatedNewReportCase(){
 const e=environment();await initial(e);choose(e,'raw');const {p}=await begin(e);assertFocus(e,'diagnose',1);e.settle('success');await p;assertFocus(e,'diagnose',1);
 choose(e,'statusOnlyText');e.g('target').value='third.invalid';const p3=e.g('diagnose').emit('click');assert.equal(e.calls.length,3);assertFocus(e,'diagnose',1);e.settle('malformed');await p3;assertFocus(e,'diagnose',1);
}
async function main(){
 let pass=0,fail=0;const failures=[];
 async function run(label,fn){try{await fn();pass++}catch(e){fail++;failures.push(label+': '+e.message)}}
 for(const id of hiddenControls)for(const outcome of ['success','malformed','transport'])await run('hidden '+id+' '+outcome,()=>hiddenCase(id,outcome));
 for(const id of persistent)for(const outcome of ['success','malformed','transport'])await run('persistent '+id+' '+outcome,()=>persistentCase(id,outcome,false));
 for(const id of persistent)for(const outcome of ['success','malformed','transport'])await run('user moves '+id+' '+outcome,()=>persistentCase(id,outcome,true));
 await run('clear focused after prior error',clearAfterErrorCase);await run('repeat replacement focus',repeatedNewReportCase);
 console.log(JSON.stringify({pass,fail,hiddenControls:hiddenControls.length,persistentControls:persistent.length,failures},null,2));if(fail)process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=2});
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(page)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
