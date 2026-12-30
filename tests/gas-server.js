// Runs Code.gs with a fake SpreadsheetApp and serves the site + API on :8765
const fs=require('fs'),http=require('http'),path=require('path'),vm=require('vm'),crypto=require('crypto');
const SITE=process.argv[2], DATA=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const sheets={};for(const [n,rows] of Object.entries(DATA)) sheets[n]=rows.map(r=>r.slice());
function Sheet(name){const g=sheets[name];return{
  getLastRow:()=>g.length,
  getLastColumn:()=>g.reduce((m,r)=>Math.max(m,r.length),0),
  getDataRange:()=>({getDisplayValues:()=>{const w=Math.max(...g.map(r=>r.length));return g.map(r=>{const x=r.slice();while(x.length<w)x.push('');return x;});}}),
  getRange:(r,c,nr=1,nc=1)=>({getDisplayValues:()=>{const o=[];for(let i=0;i<nr;i++){const row=g[r-1+i]||[];const x=[];for(let j=0;j<nc;j++)x.push(row[c-1+j]??'');o.push(x);}return o;},setValues2:0,setValue:v=>{while(g.length<r)g.push([]);g[r-1][c-1]=String(v);},setNumberFormat:()=>{},setValues:vals=>{while(g.length<r)g.push([]);vals[0].forEach((v,i)=>g[r-1][c-1+i]=String(v));}}),
  deleteRow:r=>g.splice(r-1,1), deleteRows:(r,n)=>g.splice(r-1,n), appendRow:vals=>{g.push(vals.map(String));}, setFrozenRows:()=>{}};}

// ---- 가짜 노션 (테스트용) ----
const NB={}; let nid=0;
const nmk=(type,obj,children)=>{const id='nb'+(++nid);NB[id]={id,type,[type]:obj,children:[],has_children:false};(children||[]).forEach(c=>nadd(id,c));return id;};
const nadd=(pid,c,after)=>{const {type}=c;const obj=Object.assign({},c[type]);const kids=obj.children||[];delete obj.children;const id=nmk(type,obj,[]);NB[id].parent=pid;const p=NB[pid];if(after){const i=p.children.indexOf(after);p.children.splice(i+1,0,id);}else p.children.push(id);p.has_children=true;kids.forEach(k=>nadd(id,k));return id;};
const T=(s,u)=>[{type:'text',text:{content:s,link:u?{url:u}:null},plain_text:s,href:u||null}];
function seedNotion(){ NB.page={id:'page',type:'page',children:[],has_children:true};
  const add=(c,after)=>nadd('page',c,after);
  add({type:'heading_1',heading_1:{rich_text:T('링크 목록')}});
  const row=(a,b,u)=>({type:'table_row',table_row:{cells:[T(a),T(b,u)]}});
  add({type:'heading_2',heading_2:{rich_text:T('261213 동선 복습'),is_toggleable:true,children:[{type:'table',table:{table_width:2,has_column_header:true,children:[row('제목','링크'),row('동선 1 (처음 ~ price & son)','261213 킹키 동선 1','https://youtu.be/mbUHdi4zp40?si=x'),row('노션에만 있는 새 영상','261213 새 영상','https://youtu.be/NEWNOTION01?si=a')]}}]}});
  add({type:'heading_2',heading_2:{rich_text:T('261206 안무 수업'),is_toggleable:true,children:[{type:'table',table:{table_width:2,has_column_header:true,children:[row('제목','링크'),row('Just Be 1','261206 Just Be 안무_1','https://youtu.be/0shhEN4P-J4?si=y')]}}]}});
  add({type:'heading_1',heading_1:{rich_text:T('바로 재생')}});
  add({type:'heading_2',heading_2:{rich_text:T('261213 동선 복습'),is_toggleable:true,children:[{type:'paragraph',paragraph:{rich_text:T('동선 1')}},{type:'video',video:{type:'external',external:{url:'https://youtu.be/mbUHdi4zp40'}}}]}});
}
seedNotion();
const ntoApi=id=>{const b=NB[id];const o={object:'block',id:b.id,type:b.type,has_children:b.children.length>0};o[b.type]=b[b.type];return o;};

// ---- 가짜 노션 일정 데이터베이스 ----
const ND={}; let ndn=0; global.__ND=ND;
const ntitle=t=>({title:[{type:'text',text:{content:t},plain_text:t}]});
function ndPage(t,start,end,place,kind,target){ const id='np'+(++ndn); ND[id]={object:'page',id,archived:false,in_trash:false,last_edited_time:new Date(Date.now()-86400e3).toISOString(),properties:{'일정':{type:'title',title:t==null?[]:ntitle(t).title},'날짜':{type:'date',date:start?{start,end:end||null,time_zone:null}:null},'장소':{type:'select',select:place?{name:place}:null},'종류':{type:'select',select:kind?{name:kind}:null},'대상':{type:'rich_text',rich_text:target?ntitle(target).title:[]}}}; return id; }
function seedND(){ for(const k in ND) delete ND[k]; ndn=0;
  ndPage(null,null,null,'공연장','정규 연습');
  ndPage('오디션&OT','2026-08-16',null,'이프 신풍','정규 연습');
  ndPage('테이블 작업& 연기수업','2026-09-06',null,'이프 신풍','정규 연습');
  ndPage('킹키 C팀 대본리딩 (14~16시)','2026-12-12',null,'세렝게티 보라매','팀 연습');
  ndPage('섹인힐 최종정리/ 드라마 대동선 (51~끝까지) / 전체 대동선 런(13시 ~ 19시)','2026-12-13',null,'이프 보라매','정규 연습');
  ndPage('드라마 안무복습 및 동선 보강(1-4시)/A팀 런 (4-7시)','2026-12-20',null,'이프 보라매','정규 연습');
  ndPage('킹키 C팀 연습 (8-10)','2026-12-20',null,'이프 보라매','팀 연습');
  ndPage('엔젤즈 연습','2026-12-20T02:00:00.000Z','2026-12-20T04:00:00.000Z','이프 신풍',null);
  ndPage('B팀 런 / A팀 런','2026-12-27',null,'이프 보라매','정규 연습');
  ndPage('리허설','2027-01-27',null,'공연장','정규 연습');
  ndPage('공연','2027-01-30',null,'공연장','공연');
}
function seedSD(){ for(const k in ND) delete ND[k]; ndn=0;
  const rt=t=>t?ntitle(t).title:[];
  const pg=(t,start,end,place,kind)=>{ const id='np'+(++ndn); ND[id]={object:'page',id,archived:false,in_trash:false,last_edited_time:new Date(Date.now()-86400e3).toISOString(),properties:{'일정':{type:'title',title:rt(t)},'날짜':{type:'date',date:start?{start,end:end||null,time_zone:null}:null},'장소':{type:'rich_text',rich_text:rt(place)},'종류':{type:'select',select:kind?{name:kind}:null},'대상':{type:'rich_text',rich_text:[]}}}; return id; };
  [['수업','2026-11-20',null,'이프연습실'],['수업','2026-11-27',null,'이프연습실'],['프로필촬영','2026-11-28',null,null],['수업','2026-12-04',null,'이프연습실'],['수업','2026-12-11',null,'이프연습실'],['수업','2026-12-18',null,'이프연습실'],['수업 or 휴강','2026-12-25',null,'이프연습실'],['수업 or 휴강','2027-01-01',null,'이프연습실'],['수업','2027-01-08',null,'이프연습실'],['리허설','2027-01-09',null,null],['공연','2027-01-16','2027-01-17','무하아트센터']].forEach(r=>pg(...r));
}
if(process.env.SEED==='someday') seedSD(); else seedND();
global.__seedND=seedND; global.__ndPage=ndPage;
const ND_SCHEMA=process.env.SEED==='someday'?{'일정':'title','날짜':'date','장소':'rich_text','종류':'select','대상':'rich_text'}:{'일정':'title','날짜':'date','장소':'select','종류':'select','대상':'rich_text'};
function ndApi(url,opt){ const method=(opt.method||'get').toLowerCase(); const body=opt.payload?JSON.parse(opt.payload):{};
  let m;
  if(process.env.NOTION_NODB) return [404,{message:'Could not find database with ID: 05b327c5. Make sure the relevant pages and databases are shared with your integration.'}];
  if((m=url.match(/\/v1\/databases\/([^/?]+)$/)) && method==='get'){ const pr={}; for(const k in ND_SCHEMA) pr[k]={type:ND_SCHEMA[k]}; return [200,{object:'database',properties:pr}]; }
  if((m=url.match(/\/v1\/databases\/([^/]+)\/query/))){ const all=Object.values(ND).filter(p=>!p.archived); const st=+(body.start_cursor||0); const sl=all.slice(st,st+3); return [200,{results:sl,has_more:st+3<all.length,next_cursor:st+3<all.length?String(st+3):null}]; }
  if(url.match(/\/v1\/pages$/) && method==='post'){ const id='np'+(++ndn); ND[id]={object:'page',id,archived:false,last_edited_time:new Date().toISOString(),properties:{}}; ndSet(ND[id],body.properties); return [200,ND[id]]; }
  if((m=url.match(/\/v1\/pages\/([^/?]+)/)) && method==='patch'){ const p=ND[m[1]]; if(!p) return [404,{message:'nf'}]; if(body.archived) p.archived=true; if(body.properties) ndSet(p,body.properties); p.last_edited_time=new Date().toISOString(); return [200,p]; }
  return null; }
function ndSet(p,pr){ for(const k in (pr||{})){ const v=pr[k]; if(ND_SCHEMA[k] && !(Object.keys(v)[0]===ND_SCHEMA[k])) throw new Error('fake notion: '+k+' expects '+ND_SCHEMA[k]+' got '+Object.keys(v)[0]); if(v.title) p.properties[k]={type:'title',title:v.title.map(x=>({type:'text',text:x.text,plain_text:x.text.content}))}; else if('date' in v) p.properties[k]={type:'date',date:v.date}; else if('select' in v) p.properties[k]={type:'select',select:v.select}; else if(v.rich_text) p.properties[k]={type:'rich_text',rich_text:v.rich_text.map(x=>({type:'text',text:x.text,plain_text:x.text.content}))}; } }
global.NCALL=0; global.NQUOTA=false; global.PAGE_ET=new Date(Date.now()-86400e3).toISOString();
const UrlFetchApp={fetch:(url,opt)=>{ global.NCALL++; if(global.NQUOTA) throw new Error('하루에 urlfetch 서비스를 너무 많이 호출했습니다.');
  if(/\/v1\/pages\/(c2b78c96a60243efaf451c9d2a1848b1|b227901d7355838aa89581f162604373)$/.test(url)) return {getResponseCode:()=>200,getContentText:()=>JSON.stringify({object:'page',last_edited_time:global.PAGE_ET})};
  const m=url.match(/api\.notion\.com\/v1\/blocks\/([^/]+)\/children/); let code=200,body={};
  { let r; try{ r=ndApi(url,opt||{}); }catch(e){ r=[400,{message:e.message}]; } if(r) return {getResponseCode:()=>r[0],getContentText:()=>JSON.stringify(r[1])}; }
  const id=m&&((m[1]==='c2b78c96a60243efaf451c9d2a1848b1'||m[1]==='b227901d7355838aa89581f162604373')?'page':m[1]);
  if(!m||!NB[id]){code=404;body={message:'not found'};}
  else if((opt.method||'get').toLowerCase()==='get'){ body={results:NB[id].children.map(ntoApi),has_more:false,next_cursor:null}; }
  else { const req=JSON.parse(opt.payload); let after=req.after; const made=[]; (req.children||[]).forEach(c=>{const nid2=nadd(id,c,after);after=nid2;made.push(nid2);}); body={results:made.map(ntoApi)}; }
  return {getResponseCode:()=>code,getContentText:()=>JSON.stringify(body)}; }};
global.__NB=NB;
const files={}, folders={}; let fid=0; const props={}; if(process.env.NOTION) props.NOTION_TOKEN='test';
const toBytes=b=>Array.from(b).map(x=>x>127?x-256:x);
function Folder(id,name){ const f={getId:()=>id,isTrashed:()=>false,getUrl:()=>'https://drive/'+id,getName:()=>name,
  getFiles:()=>{ const l=Object.entries(files).filter(([k,v])=>v.folder===id&&!v.trashed).map(([k])=>File(k)); let i=0; return {hasNext:()=>i<l.length,next:()=>l[i++]}; },
  getFolders:()=>{ const l=Object.entries(folders).filter(([k,v])=>v.parent===id).map(([k,v])=>v.f); let i=0; return {hasNext:()=>i<l.length,next:()=>l[i++]}; },
  createFile:(blob)=>{ const id2='f'+(++fid); files[id2]={bytes:blob.bytes,mime:blob.mime,name:blob.name,trashed:false,folder:id,created:Date.now()+fid}; return File(id2);} }; folders[id]={name,f}; return f; }
function File(id){ return {getName:()=>files[id].name,getMimeType:()=>files[id].mime||'audio/mpeg',getSize:()=>files[id].bytes.length,getId:()=>id,setDescription:()=>{},setTrashed:t=>{files[id].trashed=t},getDateCreated:()=>new Date(files[id].created||0),getBlob:()=>({getBytes:()=>files[id].bytes,getContentType:()=>files[id].mime||'audio/mpeg',getDataAsString:()=>typeof files[id].bytes==='string'?files[id].bytes:Buffer.from(files[id].bytes.map(x=>x<0?x+256:x)).toString('utf8')})}; }
const DriveApp={getFolderById:id=>{ if(!folders[id]) throw new Error('no folder'); return folders[id].f; },
  getFoldersByName:n=>{ const l=Object.values(folders).filter(x=>x.name===n); let i=0; return {hasNext:()=>i<l.length,next:()=>l[i++].f}; },
  createFolder:n=>Folder('d'+(++fid),n), getFileById:id=>{ if(!files[id]) throw new Error('no file'); return File(id);} };
const TR=process.env.TRACKS; if(TR){ const root=Folder('troot',process.env.SEED==='someday'?'썸데이 음원':'킹키부츠 음원'); for(const sub of fs.readdirSync(TR)){ const sf=Folder('t_'+sub,sub); folders['t_'+sub].parent='troot'; for(const n of fs.readdirSync(path.join(TR,sub))){ const id='tf'+(++fid); files[id]={bytes:toBytes(fs.readFileSync(path.join(TR,sub,n))),mime:'audio/mpeg',name:n,trashed:false,folder:'t_'+sub}; } } }
const cacheStore={}; const CacheService={getScriptCache:()=>({get:k=>cacheStore[k]||null,put:(k,v)=>{cacheStore[k]=v},remove:k=>{delete cacheStore[k]}})};
const ctx={DriveApp, CacheService, Logger:{log:()=>{}},
 SpreadsheetApp:{getActiveSpreadsheet:()=>({getSheetByName:n=>sheets[n]?Sheet(n):null, insertSheet:n=>{sheets[n]=[];return Sheet(n);}})},
 PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]||null,setProperty:(k,v)=>{props[k]=v}})},
 ContentService:{MimeType:{JSON:'json'},createTextOutput:t=>({setMimeType:()=>t})},
 LockService:{getScriptLock:()=>({waitLock(){},tryLock(){ if(global.BUSYN>0){global.BUSYN--;return false;} return true;},releaseLock(){}})},
 UrlFetchApp, Utilities:{formatDate:(d,tz,f)=>{const k=new Date(d.getTime()+9*3600e3).toISOString();return f.replace('yyyy',k.slice(0,4)).replace('MM',k.slice(5,7)).replace('dd',k.slice(8,10)).replace('HH',k.slice(11,13)).replace('mm',k.slice(14,16));}, getUuid:()=>crypto.randomUUID(), base64Decode:s=>toBytes(Buffer.from(s,'base64')), base64Encode:b=>Buffer.from(b.map(x=>x<0?x+256:x)).toString('base64'), newBlob:(bytes,mime,name)=>({bytes,mime,name})},console};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(SITE,'apps-script/Code.gs'),'utf8'),ctx);
http.createServer((req,res)=>{const u=new URL(req.url,'http://x');
 const cors={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'};
 if(u.pathname==='/__notiondb'){ res.writeHead(200,{...cors,'Content-Type':'application/json'}); return res.end(JSON.stringify(Object.values(ND))); }
 if(u.pathname==='/__notiondb_edit'){ const q=Object.fromEntries(u.searchParams); const p=ND[q.id]; if(q.archive) p.archived=true; if(q.title) p.properties['일정']={type:'title',title:ntitle(q.title).title}; if(q.place&&p) p.properties['장소']={type:'select',select:{name:q.place}}; if(q.new) ndPage(q.new,q.date,null,q.place||null,'정규 연습'); p&&(p.last_edited_time=new Date().toISOString()); res.writeHead(200,{...cors}); return res.end('ok'); }
 if(u.pathname==='/__fetch'){ if(u.searchParams.has('quota')) global.NQUOTA=u.searchParams.get('quota')==='1'; if(u.searchParams.has('et')) global.PAGE_ET=new Date(Date.now()-(+u.searchParams.get('et'))*1000).toISOString(); const n=global.NCALL; global.NCALL=0; res.writeHead(200,cors); return res.end(String(n)); }   // 노션 요청 수 세기 · 한도 초과 흉내 · 페이지 수정 시각
 if(u.pathname==='/__props'){ const k=u.searchParams.get('k'); if(u.searchParams.has('v')) props[k]=u.searchParams.get('v'); res.writeHead(200,cors); return res.end(props[k]||''); }
 if(u.pathname==='/__notion'){ res.writeHead(200,{...cors,'Content-Type':'application/json'}); return res.end(JSON.stringify(NB)); }
 if(u.pathname==='/__flaky'){ global.FLAKY=+u.searchParams.get('n'); global.BUSYN=+(u.searchParams.get('busy')||0); res.writeHead(200,cors); return res.end('ok'); }
 if(u.pathname==='/api' && global.FLAKY>0){ global.FLAKY--; res.writeHead(200,{...cors,'Content-Type':'text/html'}); return res.end('<html><body>Service invoked too many times for one day</body></html>'); }
 if(u.pathname==='/api'){ if(req.method==='GET'){res.writeHead(200,cors);return res.end(ctx.doGet({parameter:Object.fromEntries(u.searchParams)}));}
   const bufs=[];req.on('data',d=>bufs.push(d));req.on('end',()=>{const b=Buffer.concat(bufs).toString('utf8');try{const q=JSON.parse(b); if(q.action&&q.action.startsWith('voice')) console.log('POST',q.action, Object.fromEntries(Object.entries(q).map(([k,v])=>[k,String(v).slice(0,30)])));}catch(e){} res.writeHead(200,cors);res.end(ctx.doPost({postData:{contents:b}}));});return;}
 if(u.pathname==='/drive'){res.writeHead(200,cors);return res.end(JSON.stringify(Object.fromEntries(Object.entries(files).map(([k,v])=>[k,{name:v.name,trashed:v.trashed,size:v.bytes.length}]))));}
 if(u.pathname==='/sheets'){res.writeHead(200,cors);return res.end(JSON.stringify(sheets));}
 let f=path.join(SITE,u.pathname==='/'?'index.html':decodeURIComponent(u.pathname));
 if(u.pathname==='/config.js'){res.writeHead(200,{'Content-Type':'text/javascript'});let cj=''; try{ cj=fs.readFileSync(path.join(SITE,'config.js'),'utf8'); }catch(e){} return res.end(cj.replace(/scriptUrl:\s*"[^"]*"/,'scriptUrl: "http://localhost:8765/api"').replace(/sheetUrl:\s*"[^"]*"/,'sheetUrl: "https://docs.google.com/spreadsheets/d/x"') || 'window.HUB_CONFIG={scriptUrl:"http://localhost:8765/api"};');}
 fs.readFile(f,(e,d)=>{if(e){res.writeHead(404);return res.end();}res.writeHead(200,{'Content-Type':f.endsWith('.js')?'text/javascript':'text/html; charset=utf-8'});res.end(d);});
}).listen(8765,()=>console.log('up'));
