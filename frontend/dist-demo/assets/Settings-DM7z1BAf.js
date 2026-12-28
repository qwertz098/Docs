import{n as e}from"./rolldown-runtime-Dl_DZoUm.js";import{A as t,B as n,C as r,E as i,F as a,G as o,I as s,J as c,N as l,O as u,S as d,V as f,Y as p,a as m,c as h,d as g,f as _,g as v,i as y,m as b,n as x,q as S,r as C,t as w,v as T,z as E}from"./jsx-runtime-BdZeDmTB.js";import{o as D,t as O}from"./api-BV6oCB1P.js";import{C as k,D as A,E as j,F as M,I as N,L as P,S as ee,T as te,a as F,d as ne,g as I,h as re,j as ie,n as ae,o as oe,r as se,s as ce,t as le,v as ue,x as de}from"./themes-DlyYGYCv.js";import{a as L,t as fe}from"./Dialog-CXxsH1qk.js";import{t as R}from"./HelpLink-BBlq9KvE.js";import{i as pe,n as z,r as B}from"./Load-Cbonc8zW.js";import{g as me,l as he,n as ge,p as V,r as _e,s as H,t as U}from"./session-CwPhO-qs.js";import{a as W,t as G}from"./unsaved-Bk9OyHMH.js";import{_ as K,h as q,i as ve,m as ye}from"./docs-CuvN9N0S.js";import{r as be}from"./objects-CymJ28cT.js";import{r as xe,t as Se}from"./Recipients-2heiNTtT.js";var J=e(p(),1),Ce=[[`people`,`people`],[`ai`,`ai`],[`backup`,`backups`],[`import`,`importNav`],[`quarantine`,`quarantine`],[`apps`,`appsNav`],[`bank-codes`,`bankCodes`],[`ocr-languages`,`ocrLangNav`]],we=e=>Ce.some(([t])=>t===e);function Te(e,t){let n=new URLSearchParams(e.replace(/^#/,``)),r=n.has(`device_key`)?n:t.has(`device_key`)?t:null;return r?{key:(r.get(`device_key`)??``).toLowerCase(),name:(r.get(`device_name`)??``).slice(0,80)||`Desktop`}:null}function Ee(e){let t=new URLSearchParams(e.replace(/^#/,``)).get(`device_read`)??``;return/^[0-9a-f-]{36}$/i.test(t)?t.toLowerCase():null}var Y=w(),De=/^[0-9a-f]{64}$/;function Oe(e){return e.connected?[a(`dskConnectedOn`,u(e.created_at)),e.last_used_at?a(`dskLastUsed`,u(e.last_used_at,!0)):``,e.expires_at?a(`rv4DskExpires`,u(e.expires_at)):``].filter(Boolean).join(` · `):a(`dskWaiting`,e.code??``)}function ke(){let e=C(async()=>(await O.devices()).items,[]),[t,n]=c(),[r,i]=x(),[o,s]=(0,J.useState)(location.hash);(0,J.useEffect)(()=>{let e=()=>s(location.hash);return window.addEventListener(`hashchange`,e),()=>window.removeEventListener(`hashchange`,e)},[]);let l=Te(o,t),u=l?.key??``,d=l?.name??`Desktop`,f=!!l,p=Ee(o),m=()=>{if(location.hash&&(history.replaceState(history.state,``,location.pathname+location.search),s(``)),t.has(`device_key`)){let e=new URLSearchParams(t);e.delete(`device_key`),e.delete(`device_name`),n(e,{replace:!0})}},h=async t=>{await L(a(`dskRemoveAsk`,t.name),{text:a(`dskRemoveHint`),ok:a(`dskRemove`),danger:!0})&&await i(async()=>{await O.removeDevice(t.id),e.reload()},a(`dskRemovedToast`,t.name))},g=(t,n)=>i(async()=>{await O.allowDeviceRead(t.id,n),e.reload()},a(n?`dskReadOnToast`:`dskReadOffToast`,t.name)),_=()=>{history.replaceState(history.state,``,location.pathname+location.search),s(``)},v=p&&e.data?e.data.find(e=>e.id===p&&e.connected)??null:void 0;return(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`dskTitle`)}),(0,Y.jsx)(R,{topic:`desktop`})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`dskHint`)}),(0,Y.jsx)(B,{state:e,empty:a(`dskNone`),children:e=>e.map(e=>(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:4},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:e.name}),(0,Y.jsx)(`span`,{className:`small muted`,children:Oe(e)}),(0,Y.jsx)(`button`,{className:`btn sm ghost`,disabled:r,onClick:()=>{h(e).catch(()=>void 0)},children:a(`dskRemove`)})]}),e.connected&&(0,Y.jsxs)(`label`,{className:`check small`,title:a(`dskReadHint`),children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:!!e.read,disabled:r,onChange:t=>{g(e,t.target.checked).catch(()=>void 0)}}),a(`dskReadLabel`),` `,(0,Y.jsxs)(`span`,{className:`muted`,children:[`· `,a(`dskReadHint`)]})]})]},e.id))}),(0,Y.jsx)(Ae,{}),p&&v!==void 0&&!f&&(0,Y.jsx)(fe,{labelledBy:`dsk-read-title`,onClose:_,className:`ask`,children:v?(0,Y.jsxs)(`form`,{className:`col`,onSubmit:e=>{e.preventDefault(),g(v,!0).then(_).catch(()=>void 0)},children:[(0,Y.jsx)(`h2`,{id:`dsk-read-title`,children:a(`dskReadAskTitle`,v.name)}),(0,Y.jsx)(`p`,{className:`small`,style:{margin:0},children:a(`dskReadAskText`)}),(0,Y.jsxs)(`div`,{className:`row dlg-actions`,children:[(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:_,children:a(`cancel`)}),(0,Y.jsx)(`button`,{className:`btn primary`,disabled:r||!!v.read,autoFocus:!0,children:a(`dskReadAllow`)})]})]}):(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsx)(`h2`,{id:`dsk-read-title`,children:a(`dskReadLabel`)}),(0,Y.jsx)(`div`,{className:`warn`,role:`alert`,children:a(`dskReadUnknown`)}),(0,Y.jsx)(`div`,{className:`row dlg-actions`,children:(0,Y.jsx)(`button`,{className:`btn primary`,onClick:_,children:a(`done`)})})]})}),f&&(0,Y.jsx)(fe,{labelledBy:`dsk-title`,onClose:m,className:`ask`,children:De.test(u)?(0,Y.jsxs)(`form`,{className:`col`,onSubmit:t=>{t.preventDefault(),i(async()=>{await O.approveDevice(u,d),e.reload(),m()},a(`dskApprovedToast`,d))},children:[(0,Y.jsx)(`h2`,{id:`dsk-title`,children:a(`dskApproveTitle`,d)}),(0,Y.jsx)(`p`,{className:`small`,style:{margin:0},children:a(`dskApproveText`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`span`,{className:`small muted`,children:a(`dskApproveCode`)}),(0,Y.jsx)(`code`,{className:`mono otp`,children:`${u.slice(0,4)}-${u.slice(4,8)}`.toUpperCase()})]}),(0,Y.jsx)(`p`,{className:`small warn-text`,style:{margin:0},children:a(`dskApproveWarn`)}),(0,Y.jsxs)(`div`,{className:`row dlg-actions`,children:[(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:m,children:a(`cancel`)}),(0,Y.jsx)(`button`,{className:`btn primary`,disabled:r,autoFocus:!0,children:a(`dskApprove`)})]})]}):(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsx)(`h2`,{id:`dsk-title`,children:a(`dskTitle`)}),(0,Y.jsx)(`div`,{className:`warn`,role:`alert`,children:a(`dskBadLink`)}),(0,Y.jsx)(`div`,{className:`row dlg-actions`,children:(0,Y.jsx)(`button`,{className:`btn primary`,onClick:m,children:a(`done`)})})]})})]})}function Ae(){let e=V();return!e?.is_admin||e.auth===`none`?null:(0,Y.jsx)(je,{})}function je(){let e=C(async()=>(await O.allDevices()).items,[]),[t,n]=x(),r=V(),i=async t=>{await L(a(`rv4DskAdminRemoveAsk`,t.name,t.person??t.login??``),{text:a(`dskRemoveHint`),ok:a(`dskRemove`),danger:!0})&&await n(async()=>{await O.removeAnyDevice(t.id),e.reload()},a(`dskRemovedToast`,t.name))};return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,Y.jsx)(`h3`,{style:{margin:`8px 0 0`},children:a(`rv4DskAllTitle`)}),(0,Y.jsx)(B,{state:e,empty:a(`dskNone`),children:e=>e.filter(e=>e.login!==r?.login).map(e=>(0,Y.jsxs)(`div`,{className:`card row`,children:[(0,Y.jsxs)(`b`,{className:`grow`,children:[e.name,` `,(0,Y.jsxs)(`span`,{className:`muted small`,children:[`· `,e.person??e.login]})]}),(0,Y.jsx)(`span`,{className:`small muted`,children:Oe(e)}),(0,Y.jsx)(`button`,{className:`btn sm ghost`,disabled:t,onClick:()=>{i(e).catch(()=>void 0)},children:a(`dskRemove`)})]},e.id))})]})}var Me=[`text`,`number`,`money`,`date`,`boolean`,`select`,`url`,`document`],Ne=e=>({name:``,type:`text`,currency:`EUR`,options:``,space_id:e});function Pe({f:e,edit:t,onSaved:n}){let[r,i]=(0,J.useState)({id:e.id,name:e.name,type:e.type,currency:e.currency??``,options:e.options.join(`, `),space_id:e.space_id,ai:!!e.ai_suggest,hint:e.ai_hint??``}),[o,s]=x(),c=r.name!==e.name||r.type!==e.type||(r.currency||``)!==(e.currency||``)||r.options!==e.options.join(`, `)||!!r.ai!=!!e.ai_suggest||(r.hint??``)!==(e.ai_hint??``);return(0,Y.jsxs)(`div`,{className:`row named-row cf-row`,children:[(0,Y.jsx)(`input`,{className:`field`,style:{width:200},value:r.name,disabled:!t,"aria-label":a(`name`),onChange:e=>i({...r,name:e.target.value})}),(0,Y.jsx)(`select`,{className:`field`,style:{width:150},value:r.type,disabled:!t||e.used>0,"aria-label":a(`cfType`),onChange:e=>i({...r,type:e.target.value}),children:Me.map(e=>(0,Y.jsx)(`option`,{value:e,children:a(`cfType_${e}`)},e))}),r.type===`money`&&(0,Y.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:r.currency,disabled:!t,"aria-label":a(`cfCurrency`),onChange:e=>i({...r,currency:e.target.value.toUpperCase()})}),r.type===`select`&&(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:r.options,disabled:!t,placeholder:a(`cfOptionsHint`),"aria-label":a(`cfOptions`),onChange:e=>i({...r,options:e.target.value})}),(0,Y.jsxs)(`label`,{className:`row small cf-ai`,title:a(`cfAiHint`),children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:!!r.ai&&r.type!==`document`,disabled:!t||r.type===`document`,onChange:e=>i({...r,ai:e.target.checked})}),`✦ `,a(`cfAi`)]}),r.ai&&r.type!==`document`&&(0,Y.jsx)(`input`,{className:`field small`,style:{width:200},value:r.hint??``,maxLength:300,disabled:!t,placeholder:a(`cfAiHintPlaceholder`),"aria-label":`${e.name}: ${a(`cfAiHintLabel`)}`,onChange:e=>i({...r,hint:e.target.value})}),(0,Y.jsx)(`span`,{className:`muted small count-col`,children:a(`count`,e.used)}),t&&(0,Y.jsx)(`button`,{className:`btn`,disabled:!c||o||!r.name.trim(),onClick:()=>s(async()=>{await O.saveField({id:e.id,name:r.name,type:r.type,currency:r.type===`money`?r.currency:null,options:r.type===`select`?r.options.split(`,`).map(e=>e.trim()).filter(Boolean):[],ai_suggest:!!r.ai&&r.type!==`document`,ai_hint:r.hint??``}),n(),v(`docs`)},a(`saved`)),children:a(`save`)}),t&&(0,Y.jsx)(`button`,{className:`btn ghost danger`,disabled:o,"aria-label":`${a(`remove`)}: ${e.name}`,onClick:()=>s(async()=>{(!e.used||await L(a(`cfDeleteUsed`,e.name,e.used),{danger:!0,ok:a(`remove`)}))&&(await O.deleteField(e.id),n(),v(`docs`))},a(`saved`)),children:`×`})]})}function Fe({edit:e}){let t=(V()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[n,r]=(0,J.useState)(()=>Ne(t[0]?.id??``)),i=C(()=>O.fields().then(e=>e.items),[]),[o,s]=x(),c=n.space_id||t[0]?.id||``,l=()=>s(async()=>{await O.saveField({name:n.name.trim(),type:n.type,space_id:c,currency:n.type===`money`?n.currency:null,options:n.type===`select`?n.options.split(`,`).map(e=>e.trim()).filter(Boolean):[]}),r(Ne(c)),i.reload()},a(`saved`));return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`cfHint`)}),e&&(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),n.name.trim()&&l()},children:[t.length>1&&(0,Y.jsx)(`select`,{className:`field`,style:{width:180},value:c,"aria-label":a(`spaces`),onChange:e=>r({...n,space_id:e.target.value}),children:t.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))}),(0,Y.jsx)(`input`,{className:`field`,style:{width:220},value:n.name,placeholder:a(`cfNewField`),"aria-label":a(`name`),onChange:e=>r({...n,name:e.target.value})}),(0,Y.jsx)(`select`,{className:`field`,style:{width:150},value:n.type,"aria-label":a(`cfType`),onChange:e=>r({...n,type:e.target.value}),children:Me.map(e=>(0,Y.jsx)(`option`,{value:e,children:a(`cfType_${e}`)},e))}),n.type===`money`&&(0,Y.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:n.currency,"aria-label":a(`cfCurrency`),onChange:e=>r({...n,currency:e.target.value.toUpperCase()})}),n.type===`select`&&(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:n.options,placeholder:a(`cfOptionsHint`),"aria-label":a(`cfOptions`),onChange:e=>r({...n,options:e.target.value})}),(0,Y.jsx)(`button`,{className:`btn`,disabled:o||!n.name.trim()||n.type===`select`&&!n.options.trim(),children:a(`create`)})]}),(0,Y.jsx)(B,{state:i,children:n=>(0,Y.jsxs)(`div`,{className:`col`,style:{gap:12},children:[t.filter(e=>n.some(t=>t.space_id===e.id)).map(r=>(0,Y.jsxs)(`div`,{className:`card col list-card`,children:[t.length>1&&(0,Y.jsx)(`b`,{className:`small`,children:r.name}),n.filter(e=>e.space_id===r.id).map(t=>(0,Y.jsx)(Pe,{f:t,edit:e,onSaved:i.reload},t.id+t.name+t.type+t.used+t.options.join()+String(t.ai_suggest)+(t.ai_hint??``)))]},r.id)),n.length===0&&(0,Y.jsx)(`p`,{className:`muted`,children:a(`cfEmpty`)})]})})]})}function Ie({r:e,edit:t,onSaved:n}){let r=(V()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[i,o]=(0,J.useState)({id:e.id,name:e.name,prefix:e.prefix,separator:e.separator,digits:e.digits,next_number:e.next_number,space_id:e.space_id??``,box:e.box??``}),[s,c]=x(),l=()=>c(async()=>{await O.saveRange({...i,space_id:i.space_id||null,box:i.box||null}),n()},a(`saved`)),u=`${i.prefix}${i.separator}${String(i.next_number??1).padStart(Number(i.digits)||1,`0`)}`;return(0,Y.jsxs)(`fieldset`,{className:`row plain-fieldset asn-range`,disabled:!t,style:{alignItems:`flex-end`},children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`name`),(0,Y.jsx)(`input`,{className:`field`,style:{width:130},value:i.name,onChange:e=>o({...i,name:e.target.value})})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperPrefix`),(0,Y.jsx)(`input`,{className:`field mono`,style:{width:80},value:i.prefix,disabled:!t||e.papers>0&&!e.default,onChange:e=>o({...i,prefix:e.target.value})})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`asnSeparator`),(0,Y.jsx)(`select`,{className:`field`,style:{width:70},value:i.separator,onChange:e=>o({...i,separator:e.target.value}),children:[` `,`-`,`/`,`.`,``].map(e=>(0,Y.jsx)(`option`,{value:e,children:e===` `?`␣`:e||`–`},e))})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperDigits`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:1,max:9,style:{width:64},value:i.digits,onChange:e=>o({...i,digits:Number(e.target.value)})})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`asnNext`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:90},value:i.next_number??``,onChange:e=>o({...i,next_number:Number(e.target.value)})})]}),!e.default&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`spaces`),(0,Y.jsxs)(`select`,{className:`field`,style:{width:150},value:i.space_id,onChange:e=>o({...i,space_id:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`asnAnySpace`)}),r.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))]})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`asnBox`),(0,Y.jsx)(`input`,{className:`field`,style:{width:150},value:i.box,placeholder:a(`boxExample`),onChange:e=>o({...i,box:e.target.value})})]})]}),(0,Y.jsx)(`span`,{className:`small muted mono`,title:a(`asnExample`),children:u}),(0,Y.jsx)(`span`,{className:`small muted`,children:e.default?a(`asnDefault`):a(`count`,e.papers)}),t&&(0,Y.jsx)(`button`,{type:`button`,className:`btn`,disabled:s||!i.name.trim()||!i.prefix.trim(),onClick:l,children:a(`save`)}),t&&!e.default&&e.papers===0&&(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost danger`,"aria-label":`${a(`remove`)}: ${e.name}`,disabled:s,onClick:()=>c(async()=>{await O.deleteRange(e.id),n()}),children:`×`})]})}function Le({edit:e,ranges:t,onSaved:n}){let[r,i]=x(),[o,s]=(0,J.useState)({name:``,prefix:``});return(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,Y.jsx)(`b`,{children:a(`asnRanges`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`asnRangesHint`)}),t.map(t=>(0,Y.jsx)(Ie,{r:t,edit:e,onSaved:n},t.id+t.next_number+t.prefix+t.papers)),e&&(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i(async()=>{await O.saveRange({name:o.name.trim(),prefix:o.prefix.trim(),separator:`-`,digits:5}),s({name:``,prefix:``}),n()},a(`saved`))},children:[(0,Y.jsx)(`input`,{className:`field`,style:{width:160},value:o.name,placeholder:a(`asnNewRange`),"aria-label":a(`name`),onChange:e=>s({...o,name:e.target.value})}),(0,Y.jsx)(`input`,{className:`field mono`,style:{width:90},value:o.prefix,placeholder:`F`,"aria-label":a(`paperPrefix`),onChange:e=>s({...o,prefix:e.target.value})}),(0,Y.jsxs)(`button`,{className:`btn`,disabled:r||!o.name.trim()||!o.prefix.trim(),children:[`+ `,a(`asnAddRange`)]})]})]})}function Re({h:e,edit:t,spaces:n,types:r,onSaved:i}){let[o,s]=(0,J.useState)({space_id:e.space_id??``,doc_type:e.doc_type??``,text:e.text}),[c,l]=x(),u=o.text!==e.text||o.space_id!==(e.space_id??``)||o.doc_type!==(e.doc_type??``);return(0,Y.jsxs)(`div`,{className:`col ai-hint`,style:{gap:6},"data-testid":`ai-hint`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`select`,{className:`field`,style:{width:180},value:o.space_id,disabled:!t,"aria-label":a(`spaces`),onChange:e=>s({...o,space_id:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`ahAllSpaces`)}),n.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,Y.jsxs)(`select`,{className:`field`,style:{width:180},value:o.doc_type,disabled:!t,"aria-label":a(`type`),onChange:e=>s({...o,doc_type:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`ahAllTypes`)}),r.map(e=>(0,Y.jsx)(`option`,{value:e.code??``,children:q(e.code,e.name)},e.id))]}),(0,Y.jsx)(`span`,{className:`grow small muted`,children:e.updated_by??``}),t&&(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost danger`,"aria-label":`${a(`remove`)}: ${e.text.slice(0,40)}`,title:a(`remove`),onClick:()=>h(a(`removedToast`,e.text.slice(0,40)),e.id,async()=>{await O.deleteAiHint(e.id),i()}),children:`×`})]}),(0,Y.jsx)(`textarea`,{className:`field`,rows:2,maxLength:1e3,value:o.text,disabled:!t,"aria-label":a(`ahText`),onChange:e=>s({...o,text:e.target.value})}),t&&u&&(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{type:`button`,className:`btn primary sm`,disabled:c||!o.text.trim(),onClick:()=>l(async()=>{await O.saveAiHint({id:e.id,space_id:o.space_id||null,doc_type:o.doc_type||null,text:o.text.trim()}),i()},a(`saved`)),children:a(`save`)})})]})}function ze({edit:e}){let t=(V()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),n=C(async()=>{let[e,t]=await Promise.all([O.aiHints(),O.docTypes()]);return{hints:e.items,types:t.items}},[]),r=b(),[i,o]=(0,J.useState)({space_id:``,doc_type:``,text:``}),[s,c]=x();return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`ahHint`)}),(0,Y.jsx)(B,{state:n,children:({hints:l,types:u})=>(0,Y.jsxs)(`div`,{className:`col`,style:{gap:12},children:[e&&(0,Y.jsxs)(`form`,{className:`card col`,style:{gap:6},onSubmit:e=>{e.preventDefault(),i.text.trim()&&c(async()=>{await O.saveAiHint({space_id:i.space_id||null,doc_type:i.doc_type||null,text:i.text.trim()}),o({space_id:``,doc_type:``,text:``}),n.reload()},a(`saved`))},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`select`,{className:`field`,style:{width:180},value:i.space_id,"aria-label":a(`spaces`),onChange:e=>o({...i,space_id:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`ahAllSpaces`)}),t.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,Y.jsxs)(`select`,{className:`field`,style:{width:180},value:i.doc_type,"aria-label":a(`type`),onChange:e=>o({...i,doc_type:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`ahAllTypes`)}),u.map(e=>(0,Y.jsx)(`option`,{value:e.code??``,children:q(e.code,e.name)},e.id))]})]}),(0,Y.jsx)(`textarea`,{className:`field`,rows:2,maxLength:1e3,value:i.text,placeholder:a(`ahExample`),"aria-label":a(`ahText`),onChange:e=>o({...i,text:e.target.value})}),(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{className:`btn`,disabled:s||!i.text.trim(),children:a(`ahAdd`)})})]}),(0,Y.jsxs)(`div`,{className:`card col list-card`,style:{gap:14},children:[l.filter(e=>!r.has(e.id)).map(r=>(0,Y.jsx)(Re,{h:r,edit:e,spaces:t,types:u,onSaved:n.reload},r.id+(r.updated_at??``))),l.length===0&&(0,Y.jsx)(`p`,{className:`muted`,style:{margin:0},children:a(`ahEmpty`)})]})]})})]})}var Be=[[`auto`,`mAuto`],[`any`,`mAny`],[`all`,`mAll`],[`exact`,`mExact`],[`regex`,`mRegex`],[`none`,`mNone`]];function Ve({kind:e,item:t,label:n,others:r,onDone:i}){let o=(e,n)=>h(e,t.id,async()=>{await n(),i(),v(`tags`,`docs`)});return(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`select`,{className:`field`,style:{width:170},value:``,"aria-label":`${a(`mergeInto`)} (${n})`,onChange:i=>{let s=r.find(e=>e.id===i.target.value);s&&o(a(`mergedToast`,n,s.name),()=>O.mergeNamed(e,t.id,s.id))},children:[(0,Y.jsx)(`option`,{value:``,children:a(`mergeInto`)}),r.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,Y.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${a(`remove`)}: ${n}`,title:a(`remove`),onClick:()=>o(a(`removedToast`,n),()=>O.deleteNamed(e,t.id)),children:`×`})]})}function He({tag:e,all:t,value:n,onChange:r,disabled:i,label:o}){let s=k(e,t);return(0,Y.jsxs)(`select`,{className:`field parent-select`,style:{width:170},value:n,disabled:i||e?.kind===`status`,onChange:e=>r(e.target.value),"aria-label":o,title:a(`tagParent`),children:[(0,Y.jsx)(`option`,{value:``,children:a(`tagParentNone`)}),s.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:j(e,t)},e.id)),n&&!s.some(e=>e.id===n)&&(0,Y.jsx)(`option`,{value:n,children:t.find(e=>e.id===n)?.name??n})]})}function Ue({tag:e,onSaved:t,all:n,edit:r,depth:i,kids:o,collapsed:s,onToggle:c}){let[l,u]=(0,J.useState)(e),[d,f]=x(),p=JSON.stringify(l)!==JSON.stringify(e);W(p);let m=ye(e),h=e.count_tree??e.count??0;return(0,Y.jsxs)(`div`,{className:`row list-row tag-row-tree`,style:{paddingInlineStart:i*20},"data-depth":i,children:[o>0?(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost sm tree-toggle`,"aria-expanded":!s,"aria-label":`${a(s?`tagExpand`:`tagCollapse`)}: ${m}`,title:a(s?`tagExpand`:`tagCollapse`),onClick:c,children:(0,Y.jsx)(`span`,{"aria-hidden":`true`,children:s?`▸`:`▾`})}):(0,Y.jsx)(`span`,{className:`tree-toggle`,"aria-hidden":`true`}),(0,Y.jsx)(`input`,{type:`color`,value:l.color,disabled:!r,onChange:e=>u({...l,color:e.target.value}),"aria-label":`${a(`colour`)}: ${m}`,className:`swatch`}),(0,Y.jsx)(`input`,{className:`field`,style:{width:160},value:l.kind===`status`?m:l.name,onChange:e=>u({...l,name:e.target.value}),"aria-label":a(`name`),disabled:!r||l.kind===`status`}),l.kind!==`status`&&(0,Y.jsx)(He,{tag:e,all:n,value:l.parent_id??``,disabled:!r,label:`${a(`tagParent`)}: ${m}`,onChange:e=>u({...l,parent_id:e||null})}),(0,Y.jsx)(`input`,{className:`field`,style:{width:130},value:l.group??``,placeholder:a(`group`),disabled:!r,onChange:e=>u({...l,group:e.target.value}),"aria-label":`${a(`group`)}: ${m}`}),(0,Y.jsx)(`select`,{className:`field`,style:{width:170},value:l.matching??`auto`,disabled:!r,onChange:e=>u({...l,matching:e.target.value}),"aria-label":`${a(`matching`)}: ${m}`,children:Be.map(([e,t])=>(0,Y.jsx)(`option`,{value:e,children:a(t)},e))}),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:l.match??``,placeholder:l.matching===`regex`?a(`regexExample`):a(`wordsExample`),onChange:e=>u({...l,match:e.target.value}),"aria-label":`${a(`matchWords`)}: ${m}`,disabled:!r||l.matching===`auto`||l.matching===`none`}),(0,Y.jsx)(`span`,{className:`muted small count-col`,title:h===(e.count??0)?void 0:a(`tagCountDirect`,e.count??0),children:a(`count`,h)}),r&&(0,Y.jsx)(`button`,{className:`btn`,disabled:!p||d,onClick:()=>f(async()=>{await O.updateTag(l.id,{name:l.name,color:l.color,group:l.group??``,matching:l.matching,match:l.match??``,...l.parent_id===e.parent_id?{}:{parent_id:l.parent_id??``}}),t(),v(`tags`,`docs`)},a(`saved`)),children:a(`save`)}),r&&e.kind!==`status`&&(0,Y.jsx)(Ve,{kind:`tags`,item:e,label:e.name,others:n.filter(t=>t.id!==e.id&&t.kind!==`status`),onDone:t})]})}function We({tags:e,edit:t,onSaved:n,hidden:r}){let[i,a]=(0,J.useState)(de),o=e=>a(t=>{let n=new Set(t);return n.has(e)?n.delete(e):n.add(e),te(n),n}),s=ee(A(e,r),i);return(0,Y.jsx)(Y.Fragment,{children:s.map(({tag:r,depth:a,children:s})=>(0,Y.jsx)(Ue,{tag:r,all:e,onSaved:n,edit:t,depth:a,kids:s,collapsed:i.has(r.id),onToggle:()=>o(r.id)},r.id+r.name+r.group+r.matching+r.match+r.color+r.count+r.count_tree+r.parent_id))})}function Ge({kind:e,item:t,all:n,onSaved:r,edit:i}){let[o,s]=(0,J.useState)(t),[c,l]=x(),u=JSON.stringify(o)!==JSON.stringify(t);return W(u),(0,Y.jsxs)(`div`,{className:`row list-row`,children:[(0,Y.jsx)(`input`,{className:`field`,style:{width:220},value:o.name,disabled:!i,onChange:e=>s({...o,name:e.target.value}),"aria-label":a(`name`)}),e===`doc-types`&&(0,Y.jsx)(`span`,{className:`mono small muted`,style:{width:110},title:a(`code`),children:o.code}),(0,Y.jsx)(`select`,{className:`field`,style:{width:170},value:o.matching,disabled:!i,onChange:e=>s({...o,matching:e.target.value}),"aria-label":`${a(`matching`)}: ${t.name}`,children:Be.map(([e,t])=>(0,Y.jsx)(`option`,{value:e,children:a(t)},e))}),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:o.match??``,placeholder:o.matching===`regex`?a(`regexExample`):a(`wordsExample`),onChange:e=>s({...o,match:e.target.value}),"aria-label":`${a(`matchWords`)}: ${t.name}`,disabled:!i||o.matching===`auto`||o.matching===`none`}),(0,Y.jsx)(`span`,{className:`muted small count-col`,children:a(`count`,t.count??0)}),i&&(0,Y.jsx)(`button`,{className:`btn`,disabled:!u||c,onClick:()=>l(async()=>{await O.updateNamed(e,o.id,{name:o.name,matching:o.matching,match:o.match??``}),r(),v(`tags`,`docs`)},a(`saved`)),children:a(`save`)}),i&&(0,Y.jsx)(Ve,{kind:e,item:t,label:t.name,others:n.filter(e=>e.id!==t.id),onDone:r})]})}var Ke=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`space_id`,`spaces`],[`text`,`f_text`]];function qe({edit:e}){let[t,n]=(0,J.useState)(null),[r,i]=(0,J.useState)({start:0,count:27,skip:0,range:``}),o=C(async()=>{let[e,t]=await Promise.all([d.get(`/paper`),d.get(`/paper/boxes`)]);return n(e),i(t=>({...t,start:((e.ranges??[]).find(e=>e.id===t.range)??(e.ranges??[]).find(e=>e.default))?.next_number??e.next_asn})),t.items??[]},[]),[s,c]=x(),l=()=>t&&c(async()=>{await d.post(`/paper`,{prefix:t.prefix,digits:t.digits,per_folder:t.per_folder,location:t.location,layout:t.layout,keep_years:t.keep_years,mode:t.mode,box_year:t.box_year,box_type:t.box_type,rules:t.rules.filter(e=>e.box.trim()),fallback:t.fallback}),o.reload()},a(`saved`));return(0,Y.jsx)(B,{state:o,children:c=>t?(()=>{let u=(r,i,a=90)=>(0,Y.jsxs)(`label`,{className:`f`,children:[i,(0,Y.jsx)(`input`,{className:`field`,type:`number`,disabled:!e,style:{width:a},value:Number(t[r]),onChange:e=>n({...t,[r]:Number(e.target.value)})})]});return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`paperHint`)}),(0,Y.jsx)(`div`,{className:`small`,children:a(`paperNext`,t.next_asn,t.papers)}),(0,Y.jsxs)(`fieldset`,{className:`card row plain-fieldset`,disabled:!e,style:{alignItems:`flex-end`},children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperPrefix`),(0,Y.jsx)(`input`,{className:`field`,style:{width:90},value:t.prefix,onChange:e=>n({...t,prefix:e.target.value})})]}),u(`digits`,a(`paperDigits`),70),u(`per_folder`,a(`paperPerFolder`)),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`paperPattern`),(0,Y.jsx)(`input`,{className:`field`,value:t.location,onChange:e=>n({...t,location:e.target.value})})]}),u(`keep_years`,a(`paperKeepYears`),70),e&&(0,Y.jsx)(`button`,{className:`btn primary`,disabled:s,onClick:l,children:a(`save`)})]}),(0,Y.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!e,style:{gap:10},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:a(`boxMode`)}),[`single`,`year`,`type`,`rules`].map(e=>(0,Y.jsx)(`button`,{type:`button`,"aria-pressed":t.mode===e,className:`btn sm ${t.mode===e?`primary`:`ghost`}`,onClick:()=>n({...t,mode:e}),children:a(`box_${e}`)},e))]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`box_${t.mode}_hint`)}),t.mode===`year`&&(0,Y.jsxs)(`label`,{className:`f`,children:[a(`boxName`),(0,Y.jsx)(`input`,{className:`field`,value:t.box_year,onChange:e=>n({...t,box_year:e.target.value})})]}),t.mode===`type`&&(0,Y.jsxs)(`label`,{className:`f`,children:[a(`boxName`),(0,Y.jsx)(`input`,{className:`field`,value:t.box_type,onChange:e=>n({...t,box_type:e.target.value})})]}),t.mode===`rules`&&(0,Y.jsxs)(Y.Fragment,{children:[t.rules.map((e,r)=>{let i=e.conditions[0]??{field:`tag`,op:`has`,value:``},o=(e,a)=>n({...t,rules:t.rules.map((t,n)=>n===r?{...t,...e,conditions:[{...i,...a}]}:t)});return(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`span`,{className:`small muted`,style:{width:40},children:a(`when`)}),(0,Y.jsx)(`select`,{className:`field`,style:{width:160},value:i.field,"aria-label":a(`field`),onChange:e=>o({},{field:e.target.value,op:e.target.value===`tag`?`has`:e.target.value===`text`?`contains`:`is`}),children:Ke.map(([e,t])=>(0,Y.jsx)(`option`,{value:e,children:a(t)},e))}),(0,Y.jsx)(`span`,{className:`small`,children:a(`op_${i.op}`)}),(0,Y.jsx)(`input`,{className:`field`,style:{width:180},value:String(i.value??``),onChange:e=>o({},{value:e.target.value}),"aria-label":a(`value`)}),(0,Y.jsx)(`span`,{className:`small`,"aria-hidden":`true`,children:`→`}),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:e.box,placeholder:a(`boxExample`),onChange:e=>o({box:e.target.value}),"aria-label":a(`boxName`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm ghost`,"aria-label":a(`remove`),onClick:()=>n({...t,rules:t.rules.filter((e,t)=>t!==r)}),children:`×`})]},r)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`button`,{type:`button`,className:`btn sm ghost`,onClick:()=>n({...t,rules:[...t.rules,{box:``,conditions:[{field:`tag`,op:`has`,value:``}]}]}),children:[`+ `,a(`boxRule`)]}),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`boxFallback`),(0,Y.jsx)(`input`,{className:`field`,value:t.fallback,onChange:e=>n({...t,fallback:e.target.value})})]})]})]}),e&&(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{type:`button`,className:`btn primary`,disabled:s,onClick:l,children:a(`save`)})})]}),c.length>0&&(0,Y.jsx)(`div`,{className:`acc-grid`,children:c.map(e=>(0,Y.jsxs)(E,{className:`card acc`,to:`/documents?place=${encodeURIComponent(e.place)}`,style:{minHeight:0,textDecoration:`none`},children:[(0,Y.jsxs)(`b`,{children:[`📦 `,e.place]}),(0,Y.jsxs)(`span`,{className:`small muted`,children:[a(`count`,e.papers),` · `,e.first_label??e.first_asn,`–`,e.last_label??e.last_asn]})]},e.place+(e.range_id??``)))}),(0,Y.jsx)(Le,{edit:e,ranges:t.ranges??[],onSaved:o.reload}),(0,Y.jsxs)(`div`,{className:`card row`,style:{alignItems:`flex-end`},children:[(t.ranges??[]).length>1&&(0,Y.jsxs)(`label`,{className:`f`,children:[a(`asnRange`),(0,Y.jsx)(`select`,{className:`field`,value:r.range,onChange:e=>{let n=t.ranges.find(t=>t.id===e.target.value);i({...r,range:e.target.value,start:n?.next_number??t.next_asn})},children:t.ranges.map(e=>(0,Y.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`paperSheet`),(0,Y.jsx)(`select`,{className:`field`,value:t.layout,onChange:e=>n({...t,layout:e.target.value}),children:Object.entries(t.layouts).map(([e,t])=>(0,Y.jsx)(`option`,{value:e,children:t},e))})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperFrom`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,style:{width:100},value:r.start,onChange:e=>i({...r,start:Number(e.target.value)})})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperCount`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:r.count,onChange:e=>i({...r,count:Number(e.target.value)})})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperSkip`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:r.skip,onChange:e=>i({...r,skip:Number(e.target.value)})})]}),(0,Y.jsxs)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:`/api/v1/paper/labels.pdf?start=${r.start}&count=${r.count}&skip=${r.skip}&layout=${t.layout}${r.range?`&range_id=${r.range}`:``}`,children:[`🏷 `,a(`paperPrint`)]})]}),(0,Y.jsx)(Je,{ranges:t.ranges??[],next:t.next_asn}),(0,Y.jsx)(Ye,{})]})})():null})}function Je({ranges:e,next:n}){let[r,i]=(0,J.useState)(()=>X.includes(t())?t():`en`),[o,s]=(0,J.useState)(``),[c,u]=(0,J.useState)(n),[d,f]=(0,J.useState)(10),p=`/api/v1/paper/asn-sheets.pdf?start=${c}&count=${d}&lang=${r}${o?`&range_id=${o}`:``}`;return(0,Y.jsxs)(`div`,{className:`card col`,children:[(0,Y.jsxs)(`b`,{children:[`📄 `,a(`asnSheetTitle`)]}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`asnSheetHint`)}),(0,Y.jsxs)(`div`,{className:`row`,style:{alignItems:`flex-end`},children:[e.length>1&&(0,Y.jsxs)(`label`,{className:`f`,children:[a(`asnRange`),(0,Y.jsx)(`select`,{className:`field`,value:o,onChange:t=>{let r=e.find(e=>e.id===t.target.value);s(t.target.value),u(r?.next_number??n)},children:e.map(e=>(0,Y.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperFrom`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:100},value:c,onChange:e=>u(Number(e.target.value))})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`paperCount`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:1,max:200,style:{width:90},value:d,onChange:e=>f(Number(e.target.value))})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`language`),(0,Y.jsx)(`select`,{className:`field`,style:{width:160},value:r,onChange:e=>i(e.target.value),children:X.map(e=>(0,Y.jsx)(`option`,{value:e,children:l(e)},e))})]}),(0,Y.jsx)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:p,"data-testid":`asn-sheets`,onClick:()=>setTimeout(()=>u(e=>e+d),0),children:a(`asnSheetPrint`)})]})]})}function Ye(){let[e,n]=(0,J.useState)(()=>X.includes(t())?t():`en`);return(0,Y.jsxs)(`div`,{className:`card col`,children:[(0,Y.jsxs)(`b`,{children:[`✂ `,a(`sepTitle`)]}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`sepHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`select`,{className:`field`,style:{width:160},value:e,onChange:e=>n(e.target.value),"aria-label":a(`language`),children:X.map(e=>(0,Y.jsx)(`option`,{value:e,children:l(e)},e))}),(0,Y.jsx)(`a`,{className:`btn`,target:`_blank`,rel:`noreferrer`,href:D(e),children:a(`sepPrint`)})]})]})}var X=[`de`,`en`,`fr`,`es`,`it`,`zh`,`ja`];function Xe(){let e=b(),t=V(),n=U(t),[r,i]=(0,J.useState)(`tags`),[o,s]=(0,J.useState)({name:``,group:``,parent:``}),c=C(async()=>{let[e,t,n]=await Promise.all([O.tags(),O.correspondents(),O.docTypes()]);return{tags:e.items,corrs:t.items,types:n.items}},[],[`tags`]),[l,u]=x();(0,J.useEffect)(()=>s({name:``,group:``,parent:``}),[r]);let d=()=>o.name.trim()&&u(async()=>{r===`tags`?await O.createTag({name:o.name.trim(),group:o.group||null,parent_id:o.parent||null}):await O.createNamed(r,{name:o.name.trim()}),s({name:``,group:``,parent:``}),c.reload(),v(`tags`)}),f=c.data,p=[[`tags`,`tags`,f?.tags.length??0],[`correspondents`,`correspondents`,f?.corrs.length??0],[`doc-types`,`docTypes`,f?.types.length??0],[`fields`,`cfTitle`,0],[`ai-hints`,`ahTitle`,0],[`paper`,`paper`,0]];return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`filingHint`)}),!n&&(0,Y.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:a(`sharedAdminOnly`)}),(0,Y.jsx)(`div`,{className:`row`,role:`tablist`,children:p.map(([e,t,n])=>(0,Y.jsxs)(`button`,{role:`tab`,"aria-selected":r===e,className:`btn ${r===e?`primary`:`ghost`}`,onClick:()=>i(e),children:[a(t),` `,e!==`paper`&&e!==`fields`&&e!==`ai-hints`&&(0,Y.jsx)(`span`,{className:`small`,children:n})]},e))}),r===`paper`?(0,Y.jsx)(qe,{edit:n}):r===`fields`?(0,Y.jsx)(Fe,{edit:n}):r===`ai-hints`?(0,Y.jsx)(ze,{edit:n}):(0,Y.jsxs)(Y.Fragment,{children:[n&&(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),d()},children:[(0,Y.jsx)(`input`,{className:`field`,style:{width:260},value:o.name,onChange:e=>s({...o,name:e.target.value}),placeholder:a(r===`tags`?`addTag`:r===`correspondents`?`newCorrespondent`:`newDocType`),"aria-label":a(`name`)}),r===`tags`&&(0,Y.jsx)(`input`,{className:`field`,style:{width:160},value:o.group,placeholder:a(`group`),onChange:e=>s({...o,group:e.target.value}),"aria-label":a(`group`)}),r===`tags`&&f&&(0,Y.jsx)(He,{tag:null,all:f.tags,value:o.parent,label:a(`tagParent`),onChange:e=>s({...o,parent:e})}),(0,Y.jsx)(`button`,{className:`btn`,disabled:l||!o.name.trim(),children:a(`create`)})]}),(0,Y.jsx)(B,{state:c,children:t=>{let i=r===`correspondents`?t.corrs:t.types;return(0,Y.jsxs)(`div`,{className:`card col list-card`,children:[r===`tags`&&(0,Y.jsx)(`p`,{className:`small muted tag-tree-hint`,children:a(`tagTreeHint`)}),r===`tags`?(0,Y.jsx)(We,{tags:t.tags,edit:n,onSaved:c.reload,hidden:e}):i.filter(t=>!e.has(t.id)).map(e=>(0,Y.jsx)(Ge,{kind:r,item:e,all:i,onSaved:c.reload,edit:n},e.id+e.name+e.matching+e.match+e.count)),(r===`tags`?t.tags:i).length===0&&(0,Y.jsx)(`p`,{className:`muted`,children:a(`empty`)})]})}})]})]})}var Ze={tag:`rv3LearnedKindTag`,correspondent:`rv3LearnedKindCorrespondent`,doc_type:`rv3LearnedKindType`},Qe=e=>e.kind===`doc_type`?q(e.name,e.name):e.name;function $e({items:e,onForget:t,hidden:n}){let r=e.filter(e=>!n.has(`lv:${e.id}`));return r.length?(0,Y.jsx)(`ul`,{className:`plain-list`,children:r.map(e=>(0,Y.jsxs)(`li`,{className:`row small`,children:[(0,Y.jsxs)(`span`,{className:`grow break`,children:[`„`,e.variant,`“ → `,(0,Y.jsx)(`b`,{children:e.name}),` · `,e.count>0?a(`rv3LearnedAssigned`,e.count):a(`rv3LearnedSentBack`,-e.count),` · `,e.sure?a(`rv3LearnedSure`):a(`rv3LearnedCandidate`)]}),(0,Y.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${a(`remove`)}: ${e.variant}`,title:a(`remove`),onClick:()=>t(e),children:`×`})]},e.id))}):(0,Y.jsx)(`div`,{className:`small muted`,children:a(`rv3LearnedNone`)})}function et({sp:e,reload:t,hidden:n}){let r=(e,n,r)=>h(e,n,async()=>{await r(),v(`docs`),t()}),i=t=>r(a(`rv3LearnedResetToast`,e.name),`lr:${e.space_id}:${t}`,()=>O.resetLearned(e.space_id,t)),o=t=>n.has(`lr:${e.space_id}:${t}`),c=o(`suggestions`)?[]:e.suggestions.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),l=o(`costs`)?[]:e.costs.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),u=e=>s(`obCat_${e.category}`)??e.name;return(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,Y.jsxs)(`h3`,{style:{margin:0},children:[e.name,` `,(0,Y.jsx)(`span`,{className:`small muted`,children:a(e.kind===`personal`?`rv3LearnedPersonal`:`rv3LearnedEntity`)})]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:a(`rv3LearnedSuggestions`)}),c.length>0&&(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>i(`suggestions`),children:a(`rv3LearnedReset`)})]}),c.length===0?(0,Y.jsx)(`div`,{className:`small muted`,children:a(`rv3LearnedNone`)}):(0,Y.jsx)(`div`,{className:`table-wrap`,children:(0,Y.jsxs)(`table`,{className:`small`,children:[(0,Y.jsx)(`thead`,{children:(0,Y.jsxs)(`tr`,{children:[(0,Y.jsx)(`th`,{children:a(`rv3LearnedEntry`)}),(0,Y.jsx)(`th`,{children:a(`rv3LearnedWords`)}),(0,Y.jsx)(`th`,{children:a(`rv3LearnedCounts`)}),(0,Y.jsx)(`th`,{})]})}),(0,Y.jsx)(`tbody`,{children:c.map(t=>(0,Y.jsxs)(`tr`,{id:t.key,children:[(0,Y.jsxs)(`td`,{children:[(0,Y.jsx)(`b`,{children:Qe(t)}),(0,Y.jsx)(`div`,{className:`muted`,children:a(Ze[t.kind])})]}),(0,Y.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,Y.jsxs)(`td`,{children:[a(`rv3LearnedFrom`,t.documents),(0,Y.jsx)(`br`,{}),a(`rv3LearnedUsed`,t.used),t.last_used?` · ${ve(t.last_used)}`:``,(0,Y.jsx)(`br`,{}),a(`rv3LearnedCorrected`,t.corrected)]}),(0,Y.jsx)(`td`,{children:(0,Y.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${a(`remove`)}: ${Qe(t)}`,title:a(`remove`),onClick:()=>r(a(`rv3LearnedForgotToast`,Qe(t)),`le:${e.space_id}:${t.key}`,()=>O.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:a(`rv3LearnedVariants`)}),e.variants.length>0&&!o(`variants`)&&(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>i(`variants`),children:a(`rv3LearnedReset`)})]}),(0,Y.jsx)($e,{items:o(`variants`)?[]:e.variants,hidden:n,onForget:e=>r(a(`rv3LearnedForgotToast`,e.variant),`lv:${e.id}`,()=>O.forgetVariant(e.id))}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:a(`obLearned`)}),l.length>0&&(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>i(`costs`),children:a(`rv3LearnedReset`)})]}),l.length===0?(0,Y.jsx)(`div`,{className:`small muted`,children:a(`rv3LearnedNone`)}):(0,Y.jsx)(`div`,{className:`table-wrap`,children:(0,Y.jsxs)(`table`,{className:`small`,children:[(0,Y.jsx)(`thead`,{children:(0,Y.jsxs)(`tr`,{children:[(0,Y.jsx)(`th`,{children:a(`obCategory`)}),(0,Y.jsx)(`th`,{children:a(`rv3LearnedWords`)}),(0,Y.jsx)(`th`,{children:a(`rv3LearnedCounts`)}),(0,Y.jsx)(`th`,{})]})}),(0,Y.jsx)(`tbody`,{children:l.map(t=>(0,Y.jsxs)(`tr`,{id:t.key,children:[(0,Y.jsxs)(`td`,{children:[(0,Y.jsx)(`b`,{children:u(t)}),(0,Y.jsx)(`div`,{className:`muted`,children:be(t.kind,t.kind_name)})]}),(0,Y.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,Y.jsxs)(`td`,{children:[a(`obLearnedFrom`,t.documents),(0,Y.jsx)(`br`,{}),a(`rv3LearnedCorrected`,t.corrected)]}),(0,Y.jsx)(`td`,{children:(0,Y.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${a(`remove`)}: ${u(t)}`,title:a(`remove`),onClick:()=>r(a(`rv3LearnedForgotToast`,u(t)),`le:${e.space_id}:${t.key}`,()=>O.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})})]})}function tt(){let e=C(()=>O.learned(),[],[`docs`]),t=b(),{hash:n}=o();return(0,J.useEffect)(()=>{n&&e.data&&document.getElementById(decodeURIComponent(n.slice(1)))?.scrollIntoView({block:`center`})},[n,e.data]),(0,Y.jsxs)(`section`,{className:`col`,style:{gap:14,maxWidth:980},children:[(0,Y.jsx)(`div`,{className:`small muted`,children:a(`rv3LearnedHint`)}),(0,Y.jsx)(B,{state:e,children:n=>(0,Y.jsxs)(Y.Fragment,{children:[n.spaces.map(n=>(0,Y.jsx)(et,{sp:n,reload:e.reload,hidden:t},n.space_id)),n.all_variants&&(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,Y.jsx)(`b`,{children:a(`rv3LearnedAllVariants`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`rv3LearnedAllVariantsHint`)}),(0,Y.jsx)($e,{items:n.all_variants,hidden:t,onForget:t=>h(a(`rv3LearnedForgotToast`,t.variant),`lv:${t.id}`,async()=>{await O.forgetVariant(t.id),e.reload()})})]}),(0,Y.jsxs)(`div`,{className:`card col small`,style:{gap:4},children:[(0,Y.jsx)(`b`,{children:a(`rv3LearnedRules`)}),(0,Y.jsxs)(`span`,{className:`muted`,children:[a(`rv3LearnedRulesHint`),` `,(0,Y.jsx)(E,{to:`/settings/filing`,children:a(`filing`)})]})]})]})})]})}function nt(){let e=C(()=>I.connection(),[]);return(0,Y.jsx)(B,{state:e,children:t=>(0,Y.jsx)(rt,{c:t,onSaved:t=>{e.setData(t),re()}},`${t.base_url??``}${t.hook}`)})}function rt({c:e,onSaved:t}){let[n,r]=(0,J.useState)({base_url:e.base_url??``,token:``,project:e.default_project_id??``,docs_url:e.docs_url_fixed?``:e.docs_url??location.origin,done_tag:!!e.done_tag,hook_secret:``}),[i,o]=(0,J.useState)(null),[c,l]=x();(0,J.useEffect)(()=>{e.connected&&I.check().then(o).catch(()=>void 0)},[e.connected]);let d=t=>i?.projects.find(e=>e.id===t)?.name??(t===e.default_project_id?e.default_project_name:null)??null,f=()=>l(async()=>{t(await I.connect({base_url:e.base_url_fixed?``:n.base_url.trim(),token:n.token.trim()||void 0,default_project_id:n.project||null,default_project_name:n.project?d(n.project):null,docs_url:e.docs_url_fixed?void 0:n.docs_url.trim()||null,done_tag:n.done_tag,hook_secret:n.hook_secret.trim()||void 0}))},a(`saved`)),p=()=>l(async()=>o(await I.check())),m=async()=>{await L(a(`otDisconnectAsk`),{text:a(`otDisconnectHint`),ok:a(`otDisconnect`),danger:!0})&&await l(async()=>{await I.disconnect(),t({connected:!1,hook:`off`})},a(`otDisconnected`))},h=e=>{navigator.clipboard?.writeText(e).then(()=>g(a(`copied`))).catch(()=>void 0)},_=i?.projects??(e.default_project_id?[{id:e.default_project_id,name:e.default_project_name}]:[]);return(0,Y.jsxs)(`section`,{className:`col`,style:{gap:14,maxWidth:820},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`otIntro`)}),(0,Y.jsxs)(`form`,{className:`card col`,style:{gap:10},onSubmit:e=>{e.preventDefault(),f()},children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`otAddress`),e.base_url_fixed?(0,Y.jsx)(`input`,{className:`field`,value:e.base_url??``,readOnly:!0,"aria-describedby":`ot-address-fixed`}):(0,Y.jsx)(`input`,{className:`field`,type:`url`,required:!0,placeholder:`https://todo.example.com`,value:n.base_url,onChange:e=>r({...n,base_url:e.target.value}),autoComplete:`off`})]}),e.base_url_fixed&&(0,Y.jsx)(`div`,{id:`ot-address-fixed`,className:`small muted`,children:a(`otAddressFixed`)}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`otToken`),(0,Y.jsx)(`input`,{className:`field mono`,type:`password`,autoComplete:`new-password`,value:n.token,required:!e.connected,placeholder:e.connected?a(`otTokenKeep`):`ot_…`,onChange:e=>r({...n,token:e.target.value})})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`otTokenHint`)}),e.connected&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`otDefaultProject`),(0,Y.jsxs)(`select`,{className:`field`,value:n.project,onChange:e=>r({...n,project:e.target.value}),children:[(0,Y.jsx)(`option`,{value:``,children:a(`otInbox`)}),_.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name??`${a(`otEncryptedTitle`)} ${e.id.slice(0,8)}`},e.id))]})]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:n.done_tag,onChange:e=>r({...n,done_tag:e.target.checked})}),a(`otDoneTag`)]})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`otDocsUrl`),e.docs_url_fixed?(0,Y.jsx)(`input`,{className:`field`,value:e.docs_url??``,readOnly:!0,"aria-describedby":`ot-docs-fixed`}):(0,Y.jsx)(`input`,{className:`field`,type:`url`,value:n.docs_url,onChange:e=>r({...n,docs_url:e.target.value})})]}),e.docs_url_fixed&&(0,Y.jsx)(`div`,{id:`ot-docs-fixed`,className:`small muted`,children:a(`otDocsUrlFixed`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn primary`,disabled:c,children:e.connected?a(`save`):a(`otConnect`)}),e.connected&&(0,Y.jsx)(`button`,{type:`button`,className:`btn`,disabled:c,onClick:()=>void p(),children:a(`otCheck`)}),(0,Y.jsx)(`div`,{className:`grow`}),e.connected&&(0,Y.jsx)(`button`,{type:`button`,className:`btn danger`,disabled:c,onClick:()=>void m(),children:a(`otDisconnect`)})]}),e.connected&&(0,Y.jsxs)(`div`,{className:`small`,role:`status`,children:[a(`otCheckOk`,(i?.account??e.account)||`–`,(i?.server_version??e.server_version)||`–`),e.checked_at&&(0,Y.jsxs)(`span`,{className:`muted`,children:[` · `,u(e.checked_at)]})]}),(i?.encrypted??e.encrypted)&&(0,Y.jsx)(`div`,{className:`small warn-text`,role:`note`,children:a(`otEncrypted`)}),e.last_error&&(0,Y.jsx)(`div`,{className:`small warn-text`,role:`alert`,children:e.last_error})]}),e.connected&&(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,Y.jsx)(`b`,{children:a(`otHook`)}),(0,Y.jsxs)(`div`,{className:`small`,children:[a(e.hook===`auto`?`otHookAuto`:e.hook===`manual`?`otHookManual`:`otHookOff`),e.hook_seen_at&&(0,Y.jsxs)(`span`,{className:`muted`,children:[` · `,a(`otHookSeen`,u(e.hook_seen_at))]})]}),e.hook_note&&(0,Y.jsx)(`div`,{className:`small warn-text`,role:`note`,children:s(`otHookNote_${e.hook_note}`)??s(`errCode_${e.hook_note}`)??e.hook_note}),e.hook!==`auto`&&e.hook_url&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`div`,{className:`small muted`,children:a(`otHookManualHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field mono grow`,readOnly:!0,value:e.hook_url,"aria-label":a(`otHookUrl`),onFocus:e=>e.target.select()}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>h(e.hook_url),children:a(`copy`)})]}),(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),f()},children:[(0,Y.jsx)(`input`,{className:`field mono grow`,type:`password`,autoComplete:`off`,placeholder:`whsec_…`,"aria-label":a(`otHookSecret`),value:n.hook_secret,onChange:e=>r({...n,hook_secret:e.target.value})}),(0,Y.jsx)(`button`,{className:`btn sm`,disabled:c||!n.hook_secret.trim(),children:a(`save`)})]})]})]})]})}var it=[[`mail`,`address`,`address`],[`telegram`,`chat_id`,`chatId`],[`whatsapp`,`phone`,`phone`],[`ntfy`,`url`,`url`],[`webhook`,`url`,`url`]],at=[`telegram`,`whatsapp`,`ntfy`,`webhook`];function ot(e){let t=atob(e.replace(/-/g,`+`).replace(/_/g,`/`)+`=`.repeat((4-e.length%4)%4));return Uint8Array.from(t,e=>e.charCodeAt(0))}async function st(e){if(!(`serviceWorker`in navigator)||!(`PushManager`in window))throw Error(a(`pushNeedsHttps`));if(await Notification.requestPermission()!==`granted`)throw Error(a(`pushDenied`));let t=await navigator.serviceWorker.ready,n=await t.pushManager.getSubscription()??await t.pushManager.subscribe({userVisibleOnly:!0,applicationServerKey:ot(e).slice().buffer});await O.saveChannel({kind:`push`,name:navigator.userAgent.includes(`Mobile`)?a(`devicePhone`):a(`deviceBrowser`),config:{subscription:n.toJSON()}})}function ct(){let e=C(()=>O.channels(),[]),t=U(V()),[n]=(0,J.useState)(()=>Date.now()),r=b(),[i,o]=(0,J.useState)({kind:`mail`,value:``}),[s,c]=x(),l=it.find(e=>e[0]===i.kind),d=(t,n=a(`saved`))=>c(async()=>{await t(),e.reload()},n);return(0,Y.jsx)(B,{state:e,children:({items:f,calendar_url:p,calendar_expires:m,vapid_public_key:_,available:v})=>{let y=p.replace(/^https?:/,`webcal:`),b=f.filter(e=>!r.has(e.id));return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:18},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`channelsHint`)}),(0,Y.jsxs)(`div`,{className:`card col`,children:[b.length===0&&(0,Y.jsx)(`p`,{className:`muted`,style:{margin:0},children:a(`empty`)}),b.map(t=>(0,Y.jsxs)(`div`,{className:`row list-row`,children:[(0,Y.jsx)(`b`,{style:{width:150},children:a(`ch_${t.kind}`)}),(0,Y.jsxs)(`span`,{className:`grow small muted mono ellipsis`,children:[t.name,` `,String(t.config.address??t.config.chat_id??t.config.phone??t.config.url??t.config.endpoint_host??``)]}),!v.includes(t.kind)&&(0,Y.jsx)(`span`,{className:`chip warn small`,children:a(`notAvailable`)}),t.external&&(0,Y.jsxs)(`label`,{className:`row small`,title:a(`externalHint`),children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:t.minimal,disabled:s,onChange:()=>d(()=>O.saveChannel({...t,config:{},minimal:!t.minimal}))}),a(`minimal`)]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:t.enabled,disabled:s,onChange:()=>d(()=>O.saveChannel({...t,config:{},enabled:!t.enabled}))}),a(`on`)]}),(0,Y.jsx)(`button`,{className:`btn`,disabled:s,onClick:()=>c(async()=>{let e=await O.testChannel(t.id);g(e.notes.join(`; `)||a(`test`))}),children:a(`test`)}),(0,Y.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${a(`remove`)}: ${t.name}`,title:a(`remove`),onClick:()=>h(a(`removedToast`,t.name),t.id,async()=>{await O.deleteChannel(t.id),e.reload()}),children:`×`})]},t.id)),(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i.value.trim()&&d(async()=>{await O.saveChannel({kind:i.kind,name:i.value.trim(),config:{[l[1]]:i.value.trim()}}),o({...i,value:``})})},children:[(0,Y.jsx)(`select`,{className:`field`,style:{width:150},value:i.kind,onChange:e=>o({kind:e.target.value,value:``}),"aria-label":a(`channelKind`),children:it.map(([e])=>(0,Y.jsxs)(`option`,{value:e,children:[a(`ch_${e}`),v.includes(e)?``:` (${a(`notAvailable`)})`]},e))}),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:200},value:i.value,onChange:e=>o({...i,value:e.target.value}),placeholder:a(l[2]),"aria-label":a(l[2]),type:i.kind===`mail`?`email`:i.kind===`whatsapp`?`tel`:`text`}),(0,Y.jsx)(`button`,{className:`btn`,disabled:s||!i.value.trim(),children:a(`addChannel`)})]}),at.includes(i.kind)&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`externalHint`)}),(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsxs)(`button`,{className:`btn primary`,disabled:s,onClick:()=>d(()=>st(_)),children:[`🔔 `,a(`enablePush`)]})})]}),(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsx)(`h2`,{children:a(`calendar`)}),(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`calendarHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:p,"aria-label":a(`calendar`),onFocus:e=>e.target.select()}),(0,Y.jsx)(`button`,{className:`btn`,onClick:async()=>{try{await navigator.clipboard.writeText(p),g(a(`copied`))}catch{}},children:a(`copy`)}),(0,Y.jsxs)(`a`,{className:`btn primary`,href:y,children:[`📅 `,a(`calendar`)]})]}),(0,Y.jsxs)(`div`,{className:`row small`,children:[m&&(new Date(`${m}T12:00:00`).getTime()-n<24192e5?(0,Y.jsx)(`span`,{className:`warn-text grow`,role:`note`,children:a(`rvCalendarSoon`,u(m))}):(0,Y.jsx)(`span`,{className:`muted grow`,children:a(`calendarExpires`,u(m))})),(0,Y.jsx)(`button`,{className:`btn sm ghost`,disabled:s,onClick:async()=>{await L(a(`calendarRenew`),{text:a(`calendarRenewHint`),ok:a(`calendarRenew`)})&&d(()=>O.renewCalendar())},children:a(`calendarRenew`)})]})]}),t&&(0,Y.jsx)(ue,{})]})}})}var lt={ssl:993,starttls:143,none:143},ut=e=>e instanceof T&&e.code===`password_required`,dt={name:``,host:``,port:``,security:`ssl`,username:``,password:``,folder:`INBOX`,only_keyword:``,interval_min:15,read_only:!0,sync_tags:!0,store_mail:!1,mark_filed:!0,filed_keyword:`DocsFiled`,enabled:!1,tags:``},ft={name:``,kind:`folder`,path:`/consume`,username:``,password:``,recursive:!0,subfolder_tags:!0,tags:``,after:`move`,interval_min:5,enabled:!1,shared_inbox:!1,separator_sheets:!1,drop_blank_pages:!1,client_id:``,tenant:``},pt={folder:`/consume`,webdav:`https://cloud.example.org/remote.php/dav/files/me/Scans/`,m365:``},mt=e=>String(e??``).split(`,`).map(e=>e.trim()).filter(Boolean);function ht({init:e,onSaved:t,onCancel:n}){let[r,i]=(0,J.useState)(e?{...e,password:``,only_keyword:e.only_keyword??``,port:e.port??``,security:e.security||`ssl`,tags:(e.tags??[]).join(`, `)}:{...dt}),[o]=(0,J.useState)(r);W(G(r,o));let[s,c]=x(),[l,u]=(0,J.useState)(!1),d=String(r.security||`ssl`),f=(e,t,n=`text`,a)=>(0,Y.jsxs)(`label`,{className:`f`,children:[t,(0,Y.jsx)(`input`,{className:`field`,type:n,value:String(r[e]??``),placeholder:a,onChange:t=>i({...r,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),p=(e,t)=>(0,Y.jsxs)(`label`,{className:`check`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:!!r[e],onChange:t=>i({...r,[e]:t.target.checked})}),t]});return(0,Y.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),c(async()=>{try{await O.saveMailbox({...r,port:r.port?Number(r.port):null,security:d,password:r.password||null,only_keyword:r.only_keyword||null,tags:mt(r.tags)})}catch(e){throw ut(e)?(u(!0),Error(a(`passwordRequired`))):e}t()},a(`saved`))},children:[(0,Y.jsxs)(`div`,{className:`kv`,children:[f(`name`,a(`name`)),f(`host`,a(`host`),`text`,a(`hostExample`)),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`security`),(0,Y.jsxs)(`select`,{className:`field`,value:d,onChange:e=>i({...r,security:e.target.value}),children:[(0,Y.jsx)(`option`,{value:`ssl`,children:a(`secSsl`)}),(0,Y.jsx)(`option`,{value:`starttls`,children:a(`secStarttls`)}),(0,Y.jsx)(`option`,{value:`none`,children:a(`secNone`)})]})]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`port`),(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:1,max:65535,value:String(r.port??``),placeholder:String(lt[d]),onChange:e=>i({...r,port:e.target.value})})]}),f(`username`,a(`user`)),f(`password`,a(`password`),`password`,e?a(`passwordKeep`):``),f(`folder`,a(`folder`),`text`,a(`folderExample`)),f(`only_keyword`,a(`onlyKeyword`),`text`,`Docs`),f(`interval_min`,a(`interval`),`number`),f(`filed_keyword`,a(`filedKeyword`)),f(`tags`,a(`tags`),`text`,a(`mailboxTagsExample`))]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`mailboxTagsHint`)}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`folderHint`)}),d===`none`&&(0,Y.jsx)(`div`,{className:`small warnbox`,children:a(`secNoneHint`)}),l&&!r.password&&(0,Y.jsx)(`div`,{className:`small warn`,role:`alert`,children:a(`passwordRequired`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[p(`read_only`,a(`readOnly`)),p(`mark_filed`,a(`markFiled`)),p(`sync_tags`,a(`syncTags`)),p(`store_mail`,a(`storeMail`)),p(`enabled`,a(`enabled`))]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn primary`,disabled:s,children:a(`save`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:n,children:a(`cancel`)})]})]})}function gt({init:e,defaults:n,onSaved:r,onCancel:i}){let[o,s]=(0,J.useState)(e?{...e,password:``,tags:e.tags.join(`, `),client_id:e.m365?.client_id??``,tenant:e.m365?.tenant??``}:{...ft,client_id:n?.client_id??``,tenant:n?.tenant??`common`}),c=o.kind===`m365`,[l]=(0,J.useState)(o);W(G(o,l));let[u,d]=x(),[f,p]=(0,J.useState)(!1),m=(e,t,n=`text`,r)=>(0,Y.jsxs)(`label`,{className:`f`,children:[t,(0,Y.jsx)(`input`,{className:`field`,type:n,value:String(o[e]??``),placeholder:r,onChange:t=>s({...o,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),h=(e,t)=>(0,Y.jsxs)(`label`,{className:`check`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:!!o[e],onChange:t=>s({...o,[e]:t.target.checked})}),t]});return(0,Y.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),d(async()=>{let e={...o};delete e.m365;try{await O.saveSource({...e,password:o.password||null,tags:String(o.tags??``).split(`,`).map(e=>e.trim()).filter(Boolean),client_id:c?o.client_id:null,tenant:c?o.tenant:null})}catch(e){throw ut(e)?(p(!0),Error(a(`passwordRequired`))):e}r()},a(`saved`))},children:[(0,Y.jsxs)(`div`,{className:`kv`,children:[m(`name`,a(`name`)),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`kind`),(0,Y.jsxs)(`select`,{className:`field`,value:String(o.kind),disabled:!!e,onChange:e=>s({...o,kind:e.target.value,path:pt[e.target.value]??``}),children:[(0,Y.jsx)(`option`,{value:`folder`,children:a(`kindFolder`)}),(0,Y.jsx)(`option`,{value:`webdav`,children:a(`kindWebdav`)}),(0,Y.jsx)(`option`,{value:`m365`,children:a(`m365KindLong`)})]})]}),!c&&m(`path`,o.kind===`webdav`?a(`url`):a(`path`)),c&&m(`client_id`,a(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),c&&m(`tenant`,a(`m365Tenant`),`text`,`common`),m(`tags`,a(`tags`),`text`,a(`sourceTagsExample`)),o.kind===`webdav`&&m(`username`,a(`user`)),o.kind===`webdav`&&m(`password`,a(`password`),`password`,e?a(`passwordKeep`):``),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`afterImport`),(0,Y.jsxs)(`select`,{className:`field`,value:String(o.after),onChange:e=>s({...o,after:e.target.value}),children:[(0,Y.jsx)(`option`,{value:`move`,children:a(`afterMove`)}),(0,Y.jsx)(`option`,{value:`delete`,children:a(`afterDelete`)}),(0,Y.jsx)(`option`,{value:`keep`,children:a(`afterKeep`)})]})]}),m(`interval_min`,a(`interval`),`number`)]}),f&&!o.password&&(0,Y.jsx)(`div`,{className:`small warn`,role:`alert`,children:a(`passwordRequired`)}),c&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`m365FormHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[h(`recursive`,a(`recursive`)),h(`subfolder_tags`,a(`subfolderTags`)),h(`shared_inbox`,a(`grpSourceShared`)),h(`separator_sheets`,a(`sepSource`)),h(`drop_blank_pages`,a(`blankSource`)),h(`enabled`,a(`enabled`))]}),!!o.shared_inbox&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`grpSourceSharedHint`)}),!!o.drop_blank_pages&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`blankSourceHint`)}),!!o.separator_sheets&&(0,Y.jsxs)(`div`,{className:`small muted`,children:[a(`sepSourceHint`),` `,(0,Y.jsx)(`a`,{href:D(t()),target:`_blank`,rel:`noreferrer`,children:a(`sepPrint`)})]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn primary`,disabled:u,children:a(`save`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:i,children:a(`cancel`)})]})]})}var _t=e=>String(e??``).split(`,`).map(e=>e.trim()).filter(Boolean);function vt({src:e,onChange:t}){let[n,r]=(0,J.useState)(null),[i,o]=x(),s=e.m365;return s?(0,Y.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,Y.jsxs)(`div`,{className:`row small`,children:[(0,Y.jsxs)(`span`,{className:`grow`,children:[s.signed_in?a(`m365SignedInAs`,s.account||`?`):a(`m365NotSignedIn`),s.signed_in&&!s.writes&&e.after!==`keep`?` · ${a(`m365NeedsWrite`)}`:``]}),!s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm primary`,onClick:()=>r(`signin`),children:a(`m365SignIn`)}),s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm`,onClick:()=>r(n===`pick`?null:`pick`),children:a(`m365ChooseFolder`)}),s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>o(async()=>{await O.m365SignOut(e.id),t()},a(`m365SignedOut`)),children:a(`m365SignOut`)})]}),n===`signin`&&(0,Y.jsx)(yt,{base:`sources`,id:e.id,onDone:()=>{r(null),t()},onCancel:()=>r(null)}),n===`pick`&&(0,Y.jsx)(bt,{src:e,onDone:()=>{r(null),t()}})]}):null}function yt({base:e,id:t,onDone:n,onCancel:r}){let[i,o]=(0,J.useState)(null),[s,c]=(0,J.useState)(`start`),[l,u]=(0,J.useState)(null),f=(0,J.useRef)(void 0),p=(0,J.useRef)(n);return(0,J.useEffect)(()=>{p.current=n}),(0,J.useEffect)(()=>{let n=!0,r=i=>{f.current=window.setTimeout(async()=>{try{let o=await d.post(`/${e}/${t}/m365/poll`);if(!n)return;o.status===`pending`?r(i):o.status===`done`?(g(a(`m365SignedInAs`,(o.source??o.mailbox)?.m365?.account||``)),p.current()):c(o.status)}catch(e){n&&u(e)}},i*1e3)};return d.post(`/${e}/${t}/m365/signin`).then(e=>{n&&(o(e),c(`waiting`),r(Math.max(2,e.interval)))}).catch(e=>{n&&u(e)}),()=>{n=!1,window.clearTimeout(f.current)}},[e,t]),l?(0,Y.jsx)(z,{error:l}):(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},role:`status`,children:[!i&&(0,Y.jsx)(`span`,{className:`muted`,children:a(`loading`)}),i&&s===`waiting`&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`span`,{children:a(`m365SignInSteps`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`a`,{className:`btn sm`,href:i.verification_uri,target:`_blank`,rel:`noreferrer`,children:i.verification_uri}),(0,Y.jsx)(`code`,{className:`mono`,style:{fontSize:`1.3em`,letterSpacing:`0.1em`},children:i.user_code}),(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:async()=>{try{await navigator.clipboard.writeText(i.user_code),g(a(`copied`))}catch{}},children:a(`copy`)})]}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`m365SignInWaiting`)})]}),s===`declined`&&(0,Y.jsx)(`span`,{className:`warn-text`,children:a(`m365SignInDeclined`)}),s===`expired`&&(0,Y.jsx)(`span`,{className:`warn-text`,children:a(`m365SignInExpired`)}),(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:r,children:a(`cancel`)})})]})}function bt({src:e,onDone:t}){let[n,r]=(0,J.useState)(null),[i,o]=(0,J.useState)(``),[s,c]=x(),l=t=>c(async()=>r(await O.m365Browse(e.id,t)));(0,J.useEffect)(()=>{l(e.m365?.drive_id?{drive_id:e.m365.drive_id,item_id:e.m365.item_id}:{})},[e.id]);let u=n?.drive_id&&n.item_id;return(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i.trim()&&l({url:i.trim()})},children:[(0,Y.jsx)(`input`,{className:`field grow`,value:i,placeholder:`https://contoso.sharepoint.com/sites/Office/Shared Documents/Scans`,"aria-label":a(`m365Address`),onChange:e=>o(e.target.value)}),(0,Y.jsx)(`button`,{className:`btn sm`,disabled:s||!i.trim(),children:a(`m365Open`)})]}),n&&!n.drive_id&&(0,Y.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,Y.jsx)(`b`,{className:`small`,children:a(`m365Drives`)}),n.drives.map(e=>(0,Y.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:s,onClick:()=>l({drive_id:e.id}),children:[e.name,e.owner?` · ${e.owner}`:``,` `,(0,Y.jsx)(`span`,{className:`muted small`,children:e.kind})]},e.id)),n.drives.length===0&&(0,Y.jsx)(`span`,{className:`muted small`,children:a(`m365NoDrives`)})]}),u&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`div`,{className:`row small`,children:[(0,Y.jsx)(`b`,{className:`grow break`,children:n.path}),(0,Y.jsxs)(`button`,{className:`btn sm ghost`,disabled:s,onClick:()=>l(n.parent_id?{drive_id:n.drive_id,item_id:n.parent_id}:{}),children:[`↑ `,a(`m365Up`)]}),(0,Y.jsx)(`button`,{className:`btn sm primary`,disabled:s,onClick:()=>c(async()=>{await O.m365Folder(e.id,n.drive_id,n.item_id),t()},a(`saved`)),children:a(`m365UseFolder`)})]}),(0,Y.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n.folders.map(e=>(0,Y.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:s,onClick:()=>l({drive_id:n.drive_id,item_id:e.id}),children:[`📁 `,e.name]},e.id)),n.folders.length===0&&(0,Y.jsx)(`span`,{className:`muted small`,children:a(`m365NoFolders`)})]})]})]})}var xt=e=>Object.entries(e).map(([e,t])=>`${e} = ${t}`).join(`
`),St=e=>Object.fromEntries(e.split(`
`).map(e=>e.split(`=`)).filter(e=>e[0]?.trim()).map(e=>[e[0].trim(),(e[1]??``).trim()]));function Ct({init:e,defaults:t,onSaved:n,onCancel:r}){let i=e?.m365,[o,s]=(0,J.useState)({name:e?.name??`Outlook`,client_id:i?.client_id??t?.client_id??``,tenant:i?.tenant??t?.tenant??`common`,after:i?.after??`keep`,move_to:i?.move_to??`Docs-abgelegt`,category:i?.category??`Docs`,only_category:i?.only_category??``,categories:xt(i?.categories??{}),sync_tags:e?.sync_tags??!0,store_mail:e?.store_mail??!1,interval_min:e?.interval_min??15,enabled:e?.enabled??!1,tags:(e?.tags??[]).join(`, `)}),[c]=(0,J.useState)(o);W(G(o,c));let[l,u]=x(),d=(e,t,n=`text`,r)=>(0,Y.jsxs)(`label`,{className:`f`,children:[t,(0,Y.jsx)(`input`,{className:`field`,type:n,value:String(o[e]??``),placeholder:r,onChange:t=>s({...o,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),f=(e,t)=>(0,Y.jsxs)(`label`,{className:`check`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:!!o[e],onChange:t=>s({...o,[e]:t.target.checked})}),t]});return(0,Y.jsxs)(`form`,{className:`card col`,onSubmit:t=>{t.preventDefault(),u(async()=>{await O.saveM365Mailbox({...o,id:e?.id??null,only_category:String(o.only_category||``)||null,categories:St(String(o.categories??``)),tags:_t(o.tags)}),n()},a(`saved`))},children:[(0,Y.jsxs)(`div`,{className:`kv`,children:[d(`name`,a(`name`)),d(`client_id`,a(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),d(`tenant`,a(`m365Tenant`),`text`,`common`),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`m365MailAfter`),(0,Y.jsxs)(`select`,{className:`field`,value:String(o.after),onChange:e=>s({...o,after:e.target.value}),children:[(0,Y.jsx)(`option`,{value:`keep`,children:a(`m365MailAfterKeep`)}),(0,Y.jsx)(`option`,{value:`move`,children:a(`m365MailAfterMove`)}),(0,Y.jsx)(`option`,{value:`read`,children:a(`m365MailAfterRead`)}),(0,Y.jsx)(`option`,{value:`category`,children:a(`m365MailAfterCategory`)})]})]}),o.after===`move`&&d(`move_to`,a(`m365MailMoveTo`)),o.after===`category`&&d(`category`,a(`m365MailCategory`)),d(`only_category`,a(`m365MailOnlyCategory`),`text`,`Docs`),d(`tags`,a(`tags`),`text`,a(`mailboxTagsExample`)),d(`interval_min`,a(`interval`),`number`)]}),(0,Y.jsxs)(`label`,{className:`f`,children:[a(`m365MailCategories`),(0,Y.jsx)(`textarea`,{className:`field`,rows:3,value:String(o.categories??``),placeholder:`Rechnung = Rechnung
Privat =`,onChange:e=>s({...o,categories:e.target.value})})]}),!!i?.seen_categories?.length&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`m365MailSeen`,i.seen_categories.join(`, `))}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`m365MailFormHint`)}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`mailboxTagsHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[f(`sync_tags`,a(`m365MailSyncTags`)),f(`store_mail`,a(`storeMail`)),f(`enabled`,a(`enabled`))]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn primary`,disabled:l,children:a(`save`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:r,children:a(`cancel`)})]})]})}function wt({box:e,onChange:t}){let[n,r]=(0,J.useState)(null),[i,o]=x(),s=e.m365;return s?(0,Y.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,Y.jsxs)(`div`,{className:`row small`,children:[(0,Y.jsx)(`span`,{className:`grow`,children:s.signed_in?a(`m365SignedInAs`,s.account||`?`):a(`m365NotSignedIn`)}),!s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm primary`,onClick:()=>r(`signin`),children:a(`m365SignIn`)}),s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm`,onClick:()=>r(n===`pick`?null:`pick`),children:a(`m365ChooseFolder`)}),s.signed_in&&(0,Y.jsx)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>o(async()=>{await O.m365MailSignOut(e.id),t()},a(`m365SignedOut`)),children:a(`m365SignOut`)})]}),n===`signin`&&(0,Y.jsx)(yt,{base:`mailboxes`,id:e.id,onDone:()=>{r(null),t()},onCancel:()=>r(null)}),n===`pick`&&(0,Y.jsx)(Tt,{box:e,onDone:()=>{r(null),t()}})]}):null}function Tt({box:e,onDone:t}){let[n,r]=(0,J.useState)(null),[i,o]=x(),s=t=>o(async()=>r(await O.m365MailFolders(e.id,t)));return(0,J.useEffect)(()=>{s(e.m365?.folder_id)},[e.id]),(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[n?.folder_id&&(0,Y.jsxs)(`div`,{className:`row small`,children:[(0,Y.jsx)(`b`,{className:`grow break`,children:n.path}),(0,Y.jsxs)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>s(n.parent_id),children:[`↑ `,a(`m365Up`)]}),(0,Y.jsx)(`button`,{className:`btn sm primary`,disabled:i,onClick:()=>o(async()=>{await O.m365MailFolder(e.id,n.folder_id),t()},a(`saved`)),children:a(`m365UseFolder`)})]}),n&&!n.folder_id&&(0,Y.jsx)(`b`,{className:`small`,children:a(`m365MailFolders`)}),(0,Y.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n?.folders.map(e=>(0,Y.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:i,onClick:()=>s(e.id),children:[`✉ `,e.name,e.total==null?null:(0,Y.jsxs)(`span`,{className:`muted small`,children:[` · `,e.total]})]},e.id)),n&&n.folders.length===0&&(0,Y.jsx)(`span`,{className:`muted small`,children:a(`m365NoFolders`)})]})]})}var Et=`@echo off\r
rem docs-send.bat - send every file of this folder (and its sub-folders) to Docs. Windows 10 and 11, only what\r
rem Windows brings: cmd and curl.exe (part of Windows since Windows 10 version 1803). No PowerShell.\r
rem\r
rem   docs-send [URL] [-t "tag1,tag2"] [--levels "list"] [--move] [--dry-run]\r
rem\r
rem Put it into the folder and double-click it, or call it in a command window inside the folder.\r
rem URL: your intake link (https://in.example.com/i/CODE; Docs - Settings - Sources) or the plain Docs address\r
rem (http://localhost:8080) when Docs runs without sign-in (DOCS_AUTH=none). Without URL: %DOCS_SEND_URL%, else\r
rem DOCS_URL below (the script downloaded in Docs has your link filled in there).\r
rem Lists in quotes: cmd splits arguments at commas, so write -t "Steuer,2026" and --levels "korrespondent,feld:Jahr".\r
rem\r
rem Sub-folders: by default every folder level becomes a tag of the files in it. --levels (or DOCS_LEVELS below, or\r
rem %DOCS_SEND_LEVELS%) says per level, from this folder down, what the folder name is: tag (schlagwort),\r
rem correspondent (korrespondent), type (dokumentart), field:Name (feld:Name, a custom field), skip (ignorieren).\r
rem Deeper levels are tags. Docs itself maps the levels (the same as for docs-send.sh): this script sends the file's\r
rem folder below the start folder and the list.\r
rem\r
rem One request per file. Taken files (accepted, already in Docs, or held for checking) stay; with --move they go to\r
rem the sub-folder "gesendet". Skipped: hidden files and folders, names starting with a dot, Thumbs.db, desktop.ini,\r
rem partial downloads (*.part, *.crdownload, *.tmp), the folder "gesendet" and this script.\r
rem Exit code: 0 all taken, 1 something failed (or the address, sign-in or certificate stopped the run), 2 wrong call.\r
rem Certificates are checked as usual; with Caddy's own certificate authority (a home-network name) import its root\r
rem certificate into the Windows certificate store first (Trusted Root Certification Authorities).\r
rem\r
rem How this script stays safe with any file name (self-review; it is tested on Linux only through docs-send.sh):\r
rem - Names are only ever expanded inside double quotes (Windows names cannot contain "), so & | < > ^ ( ) and ; ,\r
rem   in names are plain text, and never with CALL (which would expand % in a name a second time).\r
rem - Delayed expansion (!var!) is off while names are read and on only for single lines that use !var!: a name with\r
rem   ! is read with it off (it would lose its !), and a value expanded as !var! is not parsed again.\r
rem - Values leave a SETLOCAL block through a small temporary file (echo, then set /p), not through FOR /F, which\r
rem   would drop a name starting with ";".\r
rem - curl reads the file name from a config file (-K) in quotes, so ; and , in names are not taken as curl's own\r
rem   separators. Backslashes are doubled twice there: once for the config file, once for the quoted -F file name.\r
rem   The name Docs gets is given as filename="..." (a Windows name has no backslash and no quote to escape).\r
rem - The texts of this script are ASCII on purpose (German without umlauts): cmd reads the script in the console's\r
rem   code page, older Windows 10 builds misread UTF-8 lines of a batch file. File names themselves are UTF-8: the\r
rem   script switches the console to code page 65001 and back at the end.\r
rem - Known limits: a curl.exe of Windows older than 2021 may not open file names beyond ASCII (it then reports\r
rem   "Failed to open/read local data" for that file); paths longer than about 1000 characters are not sent.\r
\r
setlocal EnableExtensions DisableDelayedExpansion\r
set "DS_OLDCP="\r
for /f "tokens=2 delims=:" %%c in ('chcp') do set "DS_OLDCP=%%c"\r
if defined DS_OLDCP set "DS_OLDCP=%DS_OLDCP: =%"\r
if defined DS_OLDCP set "DS_OLDCP=%DS_OLDCP:.=%"\r
chcp 65001 >nul\r
\r
set "DOCS_URL="\r
set "DOCS_LEVELS="\r
\r
set "DS_SELF=%~f0"\r
set "DS_DE="\r
set "DS_LOC="\r
for /f "tokens=3" %%l in ('reg query "HKCU\\Control Panel\\International" /v LocaleName 2^>nul ^| find /i "LocaleName"') do set "DS_LOC=%%l"\r
if defined DS_LOC if /i "%DS_LOC:~0,2%"=="de" set "DS_DE=1"\r
set "DS_ACCEPT=en"\r
if defined DS_DE set "DS_ACCEPT=de"\r
call :texts\r
\r
set "DS_URL="\r
set "DS_TAGS="\r
set "DS_LEVELS="\r
set "DS_LSET="\r
set "DS_MOVE="\r
set "DS_DRY="\r
:args\r
if "%~1"=="" goto args_done\r
if /i "%~1"=="-h" goto help\r
if /i "%~1"=="--help" goto help\r
if /i "%~1"=="/?" goto help\r
if /i "%~1"=="--move" (set "DS_MOVE=1" & shift & goto args)\r
if /i "%~1"=="--dry-run" (set "DS_DRY=1" & shift & goto args)\r
if /i "%~1"=="-n" (set "DS_DRY=1" & shift & goto args)\r
if /i "%~1"=="-t" (set "DS_TAGS=%~2" & shift & shift & goto args)\r
if /i "%~1"=="--tags" (set "DS_TAGS=%~2" & shift & shift & goto args)\r
if /i "%~1"=="-l" (set "DS_LEVELS=%~2" & set "DS_LSET=1" & shift & shift & goto args)\r
if /i "%~1"=="--levels" (set "DS_LEVELS=%~2" & set "DS_LSET=1" & shift & shift & goto args)\r
set "DS_ARG=%~1"\r
if "%DS_ARG:~0,1%"=="-" (call :sayv DS_T_OPTION DS_ARG & goto usage_error)\r
if defined DS_URL (call :sayv DS_T_ONEURL DS_ARG & goto usage_error)\r
set "DS_URL=%~1"\r
shift\r
goto args\r
:args_done\r
\r
if not defined DS_URL set "DS_URL=%DOCS_SEND_URL%"\r
if not defined DS_URL set "DS_URL=%DOCS_URL%"\r
if not defined DS_LSET set "DS_LEVELS=%DOCS_SEND_LEVELS%"\r
if not defined DS_LSET if not defined DS_LEVELS set "DS_LEVELS=%DOCS_LEVELS%"\r
if not defined DS_URL goto help_error\r
if "%DS_URL:~-1%"=="/" set "DS_URL=%DS_URL:~0,-1%"\r
if /i "%DS_URL:~0,7%"=="http://" goto url_ok\r
if /i "%DS_URL:~0,8%"=="https://" goto url_ok\r
call :sayv DS_T_SCHEME DS_URL\r
goto usage_error\r
:url_ok\r
set "DS_KIND=intake"\r
set "DS_TARGET=%DS_URL%"\r
if "%DS_URL:/i/=%"=="%DS_URL%" set "DS_KIND=docs"\r
if "%DS_KIND%"=="docs" set "DS_TARGET=%DS_URL%/api/v1/device/upload"\r
\r
rem the list of levels: every entry known (Docs checks it again)\r
set "DS_BAD="\r
if defined DS_LEVELS for %%L in ("%DS_LEVELS:,=" "%") do call :check_level "%%~L"\r
if defined DS_BAD (call :sayv DS_T_LEVEL DS_BAD & goto usage_error)\r
\r
where curl.exe >nul 2>nul || (call :say DS_T_NOCURL & goto usage_error)\r
\r
rem the start folder, with a backslash at the end, and its length (the relative path of a file starts after it)\r
set "DS_START=%CD%"\r
set "DS_PREFIX=%CD%"\r
if not "%DS_PREFIX:~-1%"=="\\" set "DS_PREFIX=%DS_PREFIX%\\"\r
call :strlen\r
set "DS_WORK=%TEMP%\\docs-send-%RANDOM%%RANDOM%"\r
mkdir "%DS_WORK%" 2>nul || (call :say DS_T_NOTEMP & goto usage_error)\r
rem its short (8.3) name: plain ASCII also under a user name with umlauts, for an older curl.exe\r
for %%W in ("%DS_WORK%") do set "DS_WORK=%%~sW"\r
\r
rem what every request carries: the address, where the answer goes, the -t tags and the levels\r
set "DS_OUTQ=%DS_WORK:\\=\\\\%\\\\out.json"\r
> "%DS_WORK%\\base.cfg" echo(url = "%DS_TARGET%"\r
>>"%DS_WORK%\\base.cfg" echo(output = "%DS_OUTQ%"\r
>>"%DS_WORK%\\base.cfg" echo(write-out = "%%{http_code}"\r
>>"%DS_WORK%\\base.cfg" echo(header = "Accept-Language: %DS_ACCEPT%"\r
>>"%DS_WORK%\\base.cfg" echo(silent\r
>>"%DS_WORK%\\base.cfg" echo(show-error\r
>>"%DS_WORK%\\base.cfg" echo(connect-timeout = 30\r
if defined DS_TAGS set "DS_TAGS=%DS_TAGS:"=%"\r
if defined DS_TAGS set "DS_TAGS=%DS_TAGS:\\=\\\\%"\r
if defined DS_TAGS for %%T in ("%DS_TAGS:,=" "%") do if not "%%~T"=="" >>"%DS_WORK%\\base.cfg" echo(form-string = "tags=%%~T"\r
if defined DS_LEVELS set "DS_LEVELS=%DS_LEVELS:"=%"\r
if defined DS_LEVELS >>"%DS_WORK%\\base.cfg" echo(form-string = "levels=%DS_LEVELS%"\r
\r
set /a DS_N=0, DS_TOTAL=0, DS_OK=0, DS_TAKEN=0, DS_FAILED=0, DS_SKIPPED=0, DS_STOP=0\r
for /f %%c in ('dir /b /s /a:-d-h-s "%DS_START%" 2^>nul ^| find /c /v ""') do set "DS_TOTAL=%%c"\r
if defined DS_DRY (call :sayv DS_T_DRY DS_TARGET)\r
for /f "delims=" %%F in ('dir /b /s /o:n /a:-d-h-s "%DS_START%" 2^>nul') do (\r
  set "DS_FULL=%%F"\r
  set "DS_NAME=%%~nxF"\r
  set "DS_STEM=%%~nF"\r
  set "DS_EXT=%%~xF"\r
  set "DS_DIRP=%%~dpF"\r
  call :one\r
  if errorlevel 3 goto stop\r
)\r
goto summary\r
\r
:stop\r
set "DS_STOP=1"\r
:summary\r
if not defined DS_DRY call :summary_line\r
rd /s /q "%DS_WORK%" 2>nul\r
set "DS_EXIT=0"\r
if %DS_FAILED% gtr 0 set "DS_EXIT=1"\r
if "%DS_STOP%"=="1" set "DS_EXIT=1"\r
goto end\r
\r
rem ---------------------------------------------------------------------------------------------------------------\r
rem One file (delayed expansion off; the main loop set DS_FULL, DS_NAME, DS_STEM, DS_EXT, DS_DIRP).\r
rem exit /b 3: stop the whole run.\r
:one\r
set /a DS_N+=1\r
setlocal EnableDelayedExpansion\r
>"!DS_WORK!\\v1.txt" echo(!DS_FULL:~%DS_LEN%!\r
>"!DS_WORK!\\v2.txt" echo(!DS_DIRP:~%DS_LEN%!\r
endlocal\r
set "DS_REL="\r
set "DS_RDIR="\r
<"%DS_WORK%\\v1.txt" set /p "DS_REL="\r
<"%DS_WORK%\\v2.txt" set /p "DS_RDIR="\r
if defined DS_RDIR set "DS_RDIR=%DS_RDIR:~0,-1%"\r
if not defined DS_REL goto one_skip\r
if /i "%DS_FULL%"=="%DS_SELF%" exit /b 0\r
if /i "%DS_NAME%"=="Thumbs.db" goto one_skip\r
if /i "%DS_NAME%"=="desktop.ini" goto one_skip\r
if /i "%DS_NAME%"=="docs-send.bat" goto one_skip\r
if /i "%DS_NAME%"=="docs-send.sh" goto one_skip\r
if /i "%DS_EXT%"==".part" goto one_skip\r
if /i "%DS_EXT%"==".crdownload" goto one_skip\r
if /i "%DS_EXT%"==".tmp" goto one_skip\r
if "%DS_NAME:~0,1%"=="." goto one_skip\r
if not defined DS_RDIR goto one_checked\r
set "DS_T=\\%DS_RDIR%"\r
if not "%DS_T:\\.=%"=="%DS_T%" goto one_skip\r
if /i "%DS_RDIR%"=="gesendet" goto one_skip\r
if /i "%DS_RDIR:~0,9%"=="gesendet\\" goto one_skip\r
call :hidden\r
if defined DS_HID goto one_skip\r
:one_checked\r
if not defined DS_DRY goto one_send\r
setlocal EnableDelayedExpansion\r
if defined DS_RDIR (echo([!DS_N!/!DS_TOTAL!] !DS_REL!   !DS_T_FOLDER! !DS_RDIR!) else (echo([!DS_N!/!DS_TOTAL!] !DS_REL!)\r
endlocal\r
exit /b 0\r
\r
:one_send\r
copy /y "%DS_WORK%\\base.cfg" "%DS_WORK%\\req.cfg" >nul\r
set "DS_P=%DS_REL:\\=\\\\\\\\%"\r
set "DS_Q="\r
if defined DS_RDIR set "DS_Q=%DS_RDIR:\\=\\\\%"\r
setlocal EnableDelayedExpansion\r
>>"!DS_WORK!\\req.cfg" echo(form = "files=@\\"!DS_P!\\";filename=\\"!DS_NAME!\\""\r
if defined DS_Q >>"!DS_WORK!\\req.cfg" echo(form-string = "folder=!DS_Q!"\r
<nul set /p "=[!DS_N!/!DS_TOTAL!] !DS_REL! ... "\r
endlocal\r
set /a DS_TRY=0\r
:one_again\r
del "%DS_WORK%\\out.json" 2>nul\r
set "DS_CODE="\r
set "DS_J="\r
curl.exe -K "%DS_WORK%\\req.cfg" >"%DS_WORK%\\code.txt" 2>"%DS_WORK%\\err.txt"\r
set "DS_RC=%errorlevel%"\r
<"%DS_WORK%\\code.txt" set /p "DS_CODE="\r
if exist "%DS_WORK%\\out.json" <"%DS_WORK%\\out.json" set /p "DS_J="\r
if not "%DS_RC%"=="0" goto one_curl_failed\r
if not "%DS_CODE%"=="429" goto one_answer\r
if %DS_TRY% geq 3 goto one_answer\r
set /a DS_TRY+=1\r
call :say_on DS_T_WAIT\r
ping -n 62 127.0.0.1 >nul\r
goto one_again\r
\r
:one_curl_failed\r
call :say DS_T_FAILED\r
type "%DS_WORK%\\err.txt"\r
set /a DS_FAILED+=1\r
if "%DS_RC%"=="6" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)\r
if "%DS_RC%"=="7" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)\r
if "%DS_RC%"=="28" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)\r
if "%DS_RC%"=="35" (call :sayv DS_T_TLS DS_TARGET & exit /b 3)\r
for %%r in (51 58 59 60 77 83 90 91) do if "%DS_RC%"=="%%r" (call :say DS_T_CERT & exit /b 3)\r
exit /b 0\r
\r
:one_answer\r
if "%DS_CODE%"=="401" goto one_signin\r
if "%DS_CODE%"=="403" goto one_signin\r
if "%DS_CODE%"=="404" (call :say DS_T_FAILED & call :sayv DS_T_LINK DS_TARGET & set /a DS_FAILED+=1 & exit /b 3)\r
set "DS_R=failed"\r
setlocal EnableDelayedExpansion\r
set "R=failed"\r
set "J=!DS_J!"\r
if "!DS_CODE:~0,1!"=="2" (\r
  if not "!J:"status":202=!"=="!J!" set "R=held"\r
  if not "!J:"status":409=!"=="!J!" set "R=there"\r
  if not "!J:"errors":[]=!"=="!J!" set "R=ok"\r
  if not "!J:"accepted":1=!"=="!J!" set "R=ok"\r
)\r
endlocal & set "DS_R=%R%"\r
if "%DS_R%"=="ok" (call :say DS_T_OK & set /a DS_OK+=1 & goto one_taken)\r
if "%DS_R%"=="there" (call :say DS_T_THERE & set /a DS_TAKEN+=1 & goto one_taken)\r
if "%DS_R%"=="held" (call :say DS_T_HELD & set /a DS_TAKEN+=1 & goto one_taken)\r
call :say_code DS_T_FAILED\r
call :messages errors\r
set /a DS_FAILED+=1\r
if "%DS_CODE%"=="400" (call :say DS_T_REFUSED & exit /b 3)\r
exit /b 0\r
\r
:one_signin\r
call :say DS_T_FAILED\r
set /a DS_FAILED+=1\r
if "%DS_KIND%"=="docs" (call :say DS_T_SIGNIN) else (call :say DS_T_NOTALLOWED)\r
exit /b 3\r
\r
:one_taken\r
call :messages warnings\r
if defined DS_MOVE call :move\r
exit /b 0\r
\r
:one_skip\r
set /a DS_SKIPPED+=1\r
exit /b 0\r
\r
rem ---------------------------------------------------------------------------------------------------------------\r
rem A folder between the start folder and the file with the attribute "hidden": DS_HID=1 (dir /a:-h only leaves\r
rem out hidden files, not the files in hidden folders).\r
:hidden\r
set "DS_HID="\r
set "DS_D=%DS_DIRP%"\r
set /a DS_GUARD=0\r
:hidden_next\r
if /i "%DS_D%"=="%DS_PREFIX%" exit /b 0\r
if "%DS_D:~-2%"==":\\" exit /b 0\r
set /a DS_GUARD+=1\r
if %DS_GUARD% gtr 100 exit /b 0\r
set "DS_AT="\r
for %%A in ("%DS_D:~0,-1%") do (\r
  set "DS_AT=%%~aA"\r
  set "DS_D=%%~dpA"\r
)\r
if not defined DS_AT exit /b 0\r
if /i "%DS_AT:~3,1%"=="h" (set "DS_HID=1" & exit /b 0)\r
goto hidden_next\r
\r
rem Move the file to gesendet\\<its folder>\\, with " (2)" before the extension when the name is taken there.\r
:move\r
set "DS_TO=%DS_PREFIX%gesendet"\r
if defined DS_RDIR set "DS_TO=%DS_TO%\\%DS_RDIR%"\r
if not exist "%DS_TO%\\" mkdir "%DS_TO%" 2>nul\r
set "DS_DEST=%DS_TO%\\%DS_NAME%"\r
if not exist "%DS_DEST%" goto move_now\r
set /a DS_I=2\r
:move_next\r
set "DS_DEST=%DS_TO%\\%DS_STEM% (%DS_I%)%DS_EXT%"\r
if not exist "%DS_DEST%" goto move_now\r
set /a DS_I+=1\r
goto move_next\r
:move_now\r
move /y "%DS_FULL%" "%DS_DEST%" >nul 2>nul && exit /b 0\r
call :say DS_T_NOTMOVED\r
set /a DS_FAILED+=1\r
exit /b 0\r
\r
rem The "message" texts of one array of the answer (errors or warnings), one per line. The answer starts\r
rem {"accepted":N,"warnings":[...],"errors":[...]} (intake link) or {"warnings":[...],"errors":[...],"added":...}\r
rem (Docs); DS_J holds its first 1021 characters. A ! in a message is lost here (only in what is shown).\r
:messages\r
setlocal EnableDelayedExpansion\r
set "W=!DS_J!"\r
set "W=!W:*"%~1":[=!"\r
if "!W!"=="!DS_J!" goto messages_end\r
if "!W:~0,1!"=="]" goto messages_end\r
set "W=!W:],"errors":=|!"\r
set "W=!W:],"added":=|!"\r
for /f "tokens=1 delims=|" %%a in ("!W!") do set "W=%%a"\r
:messages_next\r
set "V=!W:*"message":"=!"\r
if "!V!"=="!W!" goto messages_end\r
set "W=!V!"\r
for /f tokens^=1^ delims^=^" %%a in ("!W!") do echo(    !DS_T_NOTE! %%a\r
goto messages_next\r
:messages_end\r
endlocal\r
exit /b 0\r
\r
rem Level entry %1: known key, or DS_BAD.\r
:check_level\r
set "DS_L=%~1"\r
for /f "tokens=*" %%x in ("%DS_L%") do set "DS_L=%%x"\r
:check_level_trim\r
if not defined DS_L exit /b 0\r
if "%DS_L:~-1%"==" " (set "DS_L=%DS_L:~0,-1%" & goto check_level_trim)\r
for %%k in (tag tags schlagwort correspondent korrespondent type doctype dokumentart skip ignorieren) do if /i "%DS_L%"=="%%k" exit /b 0\r
if /i "%DS_L:~0,6%"=="field:" if not "%DS_L:~6%"=="" exit /b 0\r
if /i "%DS_L:~0,5%"=="feld:" if not "%DS_L:~5%"=="" exit /b 0\r
set "DS_BAD=%DS_L%"\r
exit /b 0\r
\r
rem Length of DS_PREFIX in DS_LEN.\r
:strlen\r
setlocal EnableDelayedExpansion\r
set "s=!DS_PREFIX!#"\r
set "len=0"\r
for %%P in (4096 2048 1024 512 256 128 64 32 16 8 4 2 1) do if not "!s:~%%P,1!"=="" (\r
  set /a "len+=%%P"\r
  set "s=!s:~%%P!"\r
)\r
endlocal & set "DS_LEN=%len%"\r
exit /b 0\r
\r
rem Texts: say VAR prints the text in VAR; sayv VAR VALUE prints "text: value"; say_on prints without a line end;\r
rem say_code adds the HTTP status. Always through !var!, so no character of a value is read as a command.\r
:say\r
setlocal EnableDelayedExpansion\r
echo(!%~1!\r
endlocal\r
exit /b 0\r
:sayv\r
setlocal EnableDelayedExpansion\r
echo(!%~1!: !%~2!\r
endlocal\r
exit /b 0\r
:say_on\r
setlocal EnableDelayedExpansion\r
<nul set /p "=!%~1! "\r
endlocal\r
exit /b 0\r
:say_code\r
setlocal EnableDelayedExpansion\r
echo(!%~1! (HTTP !DS_CODE!)\r
endlocal\r
exit /b 0\r
\r
:summary_line\r
setlocal EnableDelayedExpansion\r
echo(!DS_T_SENT! !DS_OK!, !DS_T_SUMTAKEN! !DS_TAKEN!, !DS_T_SUMFAILED! !DS_FAILED!, !DS_T_SUMSKIPPED! !DS_SKIPPED!\r
endlocal\r
exit /b 0\r
\r
:texts\r
if defined DS_DE goto texts_de\r
set "DS_T_OK=ok"\r
set "DS_T_THERE=already in Docs"\r
set "DS_T_HELD=taken, held for checking"\r
set "DS_T_FAILED=failed"\r
set "DS_T_NOTE=note:"\r
set "DS_T_FOLDER=folder:"\r
set "DS_T_WAIT=(limit of the intake link: waiting a minute)"\r
set "DS_T_DRY=Dry run, nothing is sent. Target"\r
set "DS_T_SENT=Sent:"\r
set "DS_T_SUMTAKEN=already there or held:"\r
set "DS_T_SUMFAILED=failed:"\r
set "DS_T_SUMSKIPPED=skipped:"\r
set "DS_T_OPTION=Unknown option (see --help)"\r
set "DS_T_ONEURL=Only one address (lists in quotes: -t "a,b")"\r
set "DS_T_SCHEME=The address starts with https:// or http://"\r
set "DS_T_LEVEL=Unknown entry in --levels (tag, correspondent, type, field:Name, skip)"\r
set "DS_T_NOCURL=curl.exe is missing (it comes with Windows 10 from version 1803 on)"\r
set "DS_T_NOTEMP=No temporary folder could be made"\r
set "DS_T_UNREACHABLE=Docs cannot be reached"\r
set "DS_T_TLS=The secure connection failed (right address and port? https:// or http://?)"\r
set "DS_T_CERT=The server's certificate is not trusted (with an own certificate authority, import its root certificate into the Windows certificate store)"\r
set "DS_T_LINK=This intake link is not valid (any more); the current one is in Docs under Settings - Sources"\r
set "DS_T_SIGNIN=Docs asks for sign-in: its plain address works only without sign-in (DOCS_AUTH=none). Use your intake link (Settings - Sources)"\r
set "DS_T_NOTALLOWED=Not allowed"\r
set "DS_T_REFUSED=Docs refused the request"\r
set "DS_T_NOTMOVED=    could not be moved"\r
exit /b 0\r
:texts_de\r
set "DS_T_OK=ok"\r
set "DS_T_THERE=schon in Docs"\r
set "DS_T_HELD=angenommen, zur Pruefung zurueckgehalten"\r
set "DS_T_FAILED=fehlgeschlagen"\r
set "DS_T_NOTE=Hinweis:"\r
set "DS_T_FOLDER=Ordner:"\r
set "DS_T_WAIT=(Grenze des Einwurf-Links: eine Minute warten)"\r
set "DS_T_DRY=Probelauf, nichts wird gesendet. Ziel"\r
set "DS_T_SENT=Gesendet:"\r
set "DS_T_SUMTAKEN=schon da oder zurueckgehalten:"\r
set "DS_T_SUMFAILED=fehlgeschlagen:"\r
set "DS_T_SUMSKIPPED=uebersprungen:"\r
set "DS_T_OPTION=Unbekannte Option (siehe --help)"\r
set "DS_T_ONEURL=Nur eine Adresse (Listen in Anfuehrungszeichen: -t "a,b")"\r
set "DS_T_SCHEME=Die Adresse beginnt mit https:// oder http://"\r
set "DS_T_LEVEL=Unbekannter Eintrag in --levels (schlagwort, korrespondent, dokumentart, feld:Name, ignorieren)"\r
set "DS_T_NOCURL=curl.exe fehlt (es ist ab Windows 10 Version 1803 dabei)"\r
set "DS_T_NOTEMP=Es liess sich kein temporaerer Ordner anlegen"\r
set "DS_T_UNREACHABLE=Docs ist nicht erreichbar"\r
set "DS_T_TLS=Die sichere Verbindung kam nicht zustande (Adresse und Port richtig? https:// oder http://?)"\r
set "DS_T_CERT=Dem Zertifikat des Servers wird nicht vertraut (bei eigener Zertifizierungsstelle deren Stammzertifikat in den Windows-Zertifikatspeicher importieren)"\r
set "DS_T_LINK=Dieser Einwurf-Link gilt nicht (mehr); den aktuellen gibt es in Docs unter Einstellungen - Quellen"\r
set "DS_T_SIGNIN=Docs verlangt eine Anmeldung: die Adresse von Docs selbst geht nur ohne Anmeldung (DOCS_AUTH=none). Bitte den Einwurf-Link nehmen (Einstellungen - Quellen)"\r
set "DS_T_NOTALLOWED=Nicht erlaubt"\r
set "DS_T_REFUSED=Docs hat die Anfrage abgelehnt"\r
set "DS_T_NOTMOVED=    konnte nicht verschoben werden"\r
exit /b 0\r
\r
:help\r
call :help_text\r
set "DS_EXIT=0"\r
goto end\r
:help_error\r
call :help_text\r
:usage_error\r
set "DS_EXIT=2"\r
if defined DS_WORK rd /s /q "%DS_WORK%" 2>nul\r
goto end\r
\r
:help_text\r
if defined DS_DE goto help_de\r
echo docs-send.bat - sends every file of this folder (with its sub-folders) to Docs.\r
echo.\r
echo   docs-send [URL] [-t "tag1,tag2"] [--levels "list"] [--move] [--dry-run]\r
echo.\r
echo URL        Your intake link (https://in.example.com/i/CODE; Docs - Settings - Sources) or the address of\r
echo            Docs itself (http://localhost:8080) when Docs runs without sign-in. Without it: DOCS_SEND_URL,\r
echo            else DOCS_URL at the top of this script.\r
echo -t         Tags for all files, separated by commas, in quotes.\r
echo --levels   What each folder level is, in quotes, from here down: tag, correspondent, type, field:Name,\r
echo            skip (or schlagwort, korrespondent, dokumentart, feld:Name, ignorieren). Deeper levels become\r
echo            tags. Without it every level is a tag. Example:\r
echo              --levels "correspondent,field:Year"   Utility\\2026\\bill.pdf: correspondent Utility, Year 2026\r
echo --move     Move sent files into the sub-folder "gesendet" (else they stay; Docs recognises files sent twice).\r
echo --dry-run  Only show what would be sent.\r
echo.\r
echo Skipped: hidden files and folders, Thumbs.db, desktop.ini, partial downloads (*.part, *.crdownload, *.tmp),\r
echo the folder "gesendet" and this script. Certificates are checked; with an own certificate authority (Caddy in\r
echo the home network) import its root certificate into the Windows certificate store first.\r
exit /b 0\r
:help_de\r
echo docs-send.bat - schickt alle Dateien dieses Ordners (mit Unterordnern) an Docs.\r
echo.\r
echo   docs-send [ADRESSE] [-t "schlagwort1,schlagwort2"] [--levels "liste"] [--move] [--dry-run]\r
echo.\r
echo ADRESSE    Dein Einwurf-Link (https://in.example.com/i/CODE; Docs - Einstellungen - Quellen) oder die Adresse\r
echo            von Docs selbst (http://localhost:8080), wenn Docs ohne Anmeldung laeuft. Ohne Angabe:\r
echo            DOCS_SEND_URL, sonst DOCS_URL oben im Skript.\r
echo -t         Schlagworte fuer alle Dateien, mit Komma getrennt, in Anfuehrungszeichen.\r
echo --levels   Was jede Ordnerebene ist, in Anfuehrungszeichen, von hier abwaerts: schlagwort, korrespondent,\r
echo            dokumentart, feld:Name, ignorieren (oder tag, correspondent, type, field:Name, skip). Tiefere\r
echo            Ebenen werden Schlagworte. Ohne Angabe ist jede Ebene ein Schlagwort. Beispiel:\r
echo              --levels "korrespondent,feld:Jahr"   Stadtwerke\\2026\\rechnung.pdf: Korrespondent Stadtwerke, Jahr 2026\r
echo --move     Gesendete Dateien in den Unterordner "gesendet" verschieben (sonst bleiben sie liegen; Docs\r
echo            erkennt doppelt Geschicktes).\r
echo --dry-run  Nur anzeigen, was gesendet wuerde.\r
echo.\r
echo Uebersprungen werden versteckte Dateien und Ordner, Thumbs.db, desktop.ini, halbe Downloads (*.part,\r
echo *.crdownload, *.tmp), der Ordner "gesendet" und das Skript selbst. Zertifikate werden geprueft; bei eigener\r
echo Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher in Windows importieren.\r
exit /b 0\r
\r
:end\r
rem Double-clicked (cmd /c with this script): keep the window open to read the result.\r
setlocal EnableDelayedExpansion\r
set "DS_PAUSE="\r
if not "!cmdcmdline:%~nx0=!"=="!cmdcmdline!" set "DS_PAUSE=1"\r
endlocal & set "DS_PAUSE=%DS_PAUSE%"\r
if defined DS_PAUSE pause\r
if defined DS_OLDCP chcp %DS_OLDCP% >nul\r
endlocal & exit /b %DS_EXIT%\r
`,Dt=`#!/bin/sh
# docs-send.sh - send every file of the current folder (and its sub-folders) to Docs. Linux and macOS; needs curl.
#
#   docs-send.sh [URL] [-t tag1,tag2] [--levels list] [--move] [--dry-run]
#
# URL: your intake link (https://in.example.com/i/<code>, or http://host:8091/i/<code> in the home network; Docs ›
# Settings › Sources), or the plain Docs address (http://localhost:8080) when Docs runs without sign-in
# (DOCS_AUTH=none). Without URL on the command line: $DOCS_SEND_URL, else DOCS_URL below (the script downloaded in Docs
# has your link filled in there).
#
# Sub-folders: by default every folder level becomes a tag of the files in it (Rechnungen/Strom/a.pdf: tags Rechnungen
# and Strom). --levels (or DOCS_LEVELS below, or $DOCS_SEND_LEVELS) says per level, from this folder down, what the
# folder name is: tag (schlagwort), correspondent (korrespondent), type (dokumentart), field:<Name> (feld:<Name>, a
# custom field of Docs), skip (ignorieren). Deeper levels than the list are tags. Example:
#   docs-send.sh --levels korrespondent,feld:Jahr     Stadtwerke/2026/rechnung.pdf -> correspondent Stadtwerke, Jahr 2026
#
# One request per file. Taken files (accepted, already in Docs, or held for checking) stay where they are; with --move
# they go to the sub-folder "gesendet" (same sub-path). Skipped: hidden files and folders (.name), Thumbs.db,
# desktop.ini, .DS_Store, partial downloads (*.part, *.crdownload, *.tmp), the folder "gesendet" and this script.
# Exit code: 0 all taken, 1 something failed (or the address, sign-in or certificate stopped the run), 2 wrong call.
#
# Certificates are checked as usual (there is no option to switch that off). With Caddy's own certificate authority
# (a home-network name), put its root certificate into the system's certificate store first.

DOCS_URL=""
DOCS_LEVELS=""

set -u

case "\${LC_ALL:-\${LC_MESSAGES:-\${LANG:-}}}" in
  de*) DE=1 ;;
  *) DE= ;;
esac

# t EN DE: the text in the reader's language (German or English); never pass file names as the format of printf.
t() {
  if [ -n "$DE" ]; then printf '%s' "$2"; else printf '%s' "$1"; fi
}

usage() {
  if [ -n "$DE" ]; then
    cat <<'EOF'
docs-send.sh – schickt alle Dateien dieses Ordners (mit Unterordnern) an Docs.

  docs-send.sh [ADRESSE] [-t schlagwort1,schlagwort2] [--levels liste] [--move] [--dry-run]

ADRESSE   Dein Einwurf-Link (https://in.example.com/i/<code>; Docs › Einstellungen › Quellen) oder die Adresse von
          Docs selbst (http://localhost:8080), wenn Docs ohne Anmeldung läuft. Ohne Angabe: $DOCS_SEND_URL, sonst
          DOCS_URL oben im Skript.
-t        Schlagworte für alle Dateien, mit Komma getrennt.
--levels  Was jede Ordnerebene ist, mit Komma getrennt, von hier abwärts: schlagwort, korrespondent, dokumentart,
          feld:<Name>, ignorieren (oder tag, correspondent, type, field:<Name>, skip). Tiefere Ebenen werden
          Schlagworte. Ohne Angabe ist jede Ebene ein Schlagwort. Beispiel:
            --levels korrespondent,feld:Jahr   Stadtwerke/2026/rechnung.pdf -> Korrespondent Stadtwerke, Jahr 2026
--move    Gesendete Dateien in den Unterordner "gesendet" verschieben (sonst bleiben sie liegen; Docs erkennt
          doppelt Geschicktes).
--dry-run Nur anzeigen, was gesendet würde.

Übersprungen werden versteckte Dateien und Ordner, Thumbs.db, desktop.ini, .DS_Store, halbe Downloads (*.part,
*.crdownload, *.tmp), der Ordner "gesendet" und das Skript selbst. Zertifikate werden geprüft; bei einer eigenen
Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher im System hinterlegen.
EOF
  else
    cat <<'EOF'
docs-send.sh - sends every file of this folder (with its sub-folders) to Docs.

  docs-send.sh [URL] [-t tag1,tag2] [--levels list] [--move] [--dry-run]

URL       Your intake link (https://in.example.com/i/<code>; Docs › Settings › Sources) or the address of Docs
          itself (http://localhost:8080) when Docs runs without sign-in. Without it: $DOCS_SEND_URL, else DOCS_URL
          at the top of this script.
-t        Tags for all files, separated by commas.
--levels  What each folder level is, separated by commas, from here down: tag, correspondent, type, field:<Name>,
          skip (or schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren). Deeper levels become tags.
          Without it every level is a tag. Example:
            --levels correspondent,field:Year   Utility/2026/bill.pdf -> correspondent Utility, Year 2026
--move    Move sent files into the sub-folder "gesendet" (else they stay; Docs recognises files sent twice).
--dry-run Only show what would be sent.

Skipped: hidden files and folders, Thumbs.db, desktop.ini, .DS_Store, partial downloads (*.part, *.crdownload,
*.tmp), the folder "gesendet" and this script. Certificates are checked; with an own certificate authority (Caddy in
the home network) add its root certificate to the system's store first.
EOF
  fi
}

die() {  # die EN DE [detail]: wrong call or nothing to do
  printf '%s\\n' "$(t "$1" "$2")\${3:+: $3}" >&2
  exit 2
}

abort() {  # abort EN DE [detail]: no use going on (address, sign-in, certificate)
  printf '%s\\n' "$(t "$1" "$2")\${3:+: $3}" >&2
  exit 1
}

URL="" TAGS="" LEVELS="" LEVELS_SET="" MOVE="" DRY=""
while [ $# -gt 0 ]; do
  case $1 in
    -h|--help) usage; exit 0 ;;
    -t|--tags) [ $# -ge 2 ] || die "-t needs a list of tags" "-t braucht eine Liste von Schlagworten"; TAGS=$2; shift 2 ;;
    --tags=*) TAGS=\${1#*=}; shift ;;
    -l|--levels) [ $# -ge 2 ] || die "--levels needs a list" "--levels braucht eine Liste"; LEVELS=$2; LEVELS_SET=1; shift 2 ;;
    --levels=*) LEVELS=\${1#*=}; LEVELS_SET=1; shift ;;
    --move) MOVE=1; shift ;;
    -n|--dry-run) DRY=1; shift ;;
    --) shift; [ $# -gt 0 ] && { URL=$1; shift; } ;;
    -*) die "Unknown option (see --help)" "Unbekannte Option (siehe --help)" "$1" ;;
    *) [ -z "$URL" ] || die "Only one address" "Nur eine Adresse" "$1"; URL=$1; shift ;;
  esac
done
[ -n "$URL" ] || URL=\${DOCS_SEND_URL:-$DOCS_URL}
[ -n "$LEVELS_SET" ] || LEVELS=\${DOCS_SEND_LEVELS:-$DOCS_LEVELS}
[ -n "$URL" ] || { usage >&2; exit 2; }

URL=\${URL%/}
case $URL in
  http://*|https://*) ;;
  *) die "The address starts with https:// or http://" "Die Adresse beginnt mit https:// oder http://" "$URL" ;;
esac
case $URL in
  */i/*) TARGET=$URL; KIND=intake ;;
  *) TARGET=$URL/api/v1/device/upload; KIND=docs ;;
esac

trim() { printf '%s' "$1" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'; }
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

# level N: the Nth entry of LEVELS as "tag", "correspondent", "type", "field:<Name>" or "skip" (empty past the end)
level() {
  e=$(printf '%s\\n' "$LEVELS" | awk -F, -v n="$1" '{ print $n }')
  e=$(trim "$e")
  [ -n "$e" ] || return 0
  k=$(lower "$(trim "\${e%%:*}")")
  case $k in
    tag|tags|schlagwort) [ "$e" = "\${e%%:*}" ] && echo tag ;;
    correspondent|korrespondent) [ "$e" = "\${e%%:*}" ] && echo correspondent ;;
    type|doctype|dokumentart) [ "$e" = "\${e%%:*}" ] && echo type ;;
    skip|ignorieren) [ "$e" = "\${e%%:*}" ] && echo skip ;;
    field|feld) fname=$(trim "\${e#*:}"); [ "$e" != "\${e%%:*}" ] && [ -n "$fname" ] && printf 'field:%s\\n' "$fname" ;;
  esac
  return 0
}

if [ -n "$(trim "$LEVELS")" ]; then
  count=$(printf '%s\\n' "$LEVELS" | awk -F, '{ print NF }')
  i=1
  while [ "$i" -le "$count" ]; do
    [ -n "$(level "$i")" ] || die "Unknown entry in --levels (tag, correspondent, type, field:<Name>, skip)" \\
      "Unbekannter Eintrag in --levels (schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren)" \\
      "$(trim "$(printf '%s\\n' "$LEVELS" | awk -F, -v n="$i" '{ print $n }')")"
    i=$((i + 1))
  done
fi

command -v curl >/dev/null 2>&1 || die "curl is missing (install it with the system's package manager)" \\
  "curl fehlt (mit der Paketverwaltung des Systems installieren)"

# this script, if it lies in the folder: never sent
SELF=$(cd "$(dirname "$0")" 2>/dev/null && pwd -P)/$(basename "$0")
HERE=$(pwd -P)
WORK=$(mktemp -d "\${TMPDIR:-/tmp}/docs-send.XXXXXX") || exit 2
trap 'rm -rf "$WORK"' EXIT
trap 'rm -rf "$WORK"; exit 130' INT TERM
LIST=$WORK/list BODY=$WORK/body ERR=$WORK/err
ACCEPT=en
[ -n "$DE" ] && ACCEPT=de

# what the folders mean for one file (dry run): "tags: A, B; correspondent: C; Jahr: 2026"
preview() {
  p_tags="" p_rest=""
  if [ -n "$1" ]; then
    old_ifs=$IFS
    IFS=/
    set -f
    # shellcheck disable=SC2086  # split at the slashes on purpose (globbing is off)
    set -- $1
    set +f
    IFS=$old_ifs
    i=0
    for part in "$@"; do
      i=$((i + 1))
      lv=$(level "$i")
      case $lv in
        ""|tag) p_tags="$p_tags\${p_tags:+, }$part" ;;
        skip) ;;
        correspondent) p_rest="$p_rest; $(t correspondent Korrespondent): $part" ;;
        type) p_rest="$p_rest; $(t type Dokumentart): $part" ;;
        field:*) p_rest="$p_rest; \${lv#field:}: $part" ;;
      esac
    done
  fi
  [ -n "$TAGS" ] && p_tags="$p_tags\${p_tags:+, }$(printf '%s' "$TAGS" | sed 's/[[:space:]]*,[[:space:]]*/, /g')"
  printf '%s%s' "\${p_tags:+$(t tags Schlagworte): $p_tags}" "$p_rest"
}

# the "message" texts of one array of the answer ("warnings" or "errors"), one per line. The answer is
# {"accepted":N,"warnings":[...],"errors":[...]} (intake link) or {"warnings":[...],"errors":[...],"added":[...]}.
messages() {
  awk -v key="\\"$1\\":[" '
    { body = body $0 }
    END {
      i = index(body, key); if (!i) exit
      s = substr(body, i + length(key))
      e = index(s, "],\\"errors\\":"); if (key == "\\"errors\\":[") e = index(s, "],\\"added\\":")
      if (e) s = substr(s, 1, e)
      m = "\\"message\\":\\""
      while ((j = index(s, m)) > 0) {
        s = substr(s, j + length(m)); out = ""
        while (length(s) > 0) {
          c = substr(s, 1, 1)
          if (c == "\\\\") { out = out substr(s, 2, 1); s = substr(s, 3); continue }
          if (c == "\\"") break
          out = out c; s = substr(s, 2)
        }
        print out
      }
    }' "$BODY"
}

detail() { sed -n 's/.*"detail":"\\([^"]*\\)".*/\\1/p' "$BODY" | head -n 1; }

# send FILE DIR: one request; sets CODE (HTTP status) and RC (curl's exit code)
send() {
  esc=$(printf '%s' "$1" | sed 's/\\\\/\\\\\\\\/g; s/"/\\\\"/g')  # curl -F reads the quoted name: \\ and " escaped
  set -- -sS --connect-timeout 30 -o "$BODY" -w '%{http_code}' -H "Accept-Language: $ACCEPT" -F "files=@\\"$esc\\"" \\
    \${2:+--form-string} \${2:+"folder=$2"}
  [ -n "$(trim "$LEVELS")" ] && set -- "$@" --form-string "levels=$LEVELS"
  if [ -n "$TAGS" ]; then
    old_ifs=$IFS
    IFS=,
    set -f
    for tag in $TAGS; do
      [ -n "$(trim "$tag")" ] && set -- "$@" --form-string "tags=$tag"
    done
    set +f
    IFS=$old_ifs
  fi
  : >"$BODY"
  CODE=$(curl "$@" "$TARGET" </dev/null 2>"$ERR")
  RC=$?
}

# move FILE DIR NAME into gesendet/DIR/, with " (2)" before the extension when that name is taken
move() {
  to=gesendet\${2:+/$2}
  mkdir -p -- "$to" || return 1
  dest=$to/$3
  if [ -e "$dest" ]; then
    case $3 in
      ?*.*) stem=\${3%.*} ext=.\${3##*.} ;;
      *) stem=$3 ext= ;;
    esac
    i=2
    while [ -e "$to/$stem ($i)$ext" ]; do i=$((i + 1)); done
    dest="$to/$stem ($i)$ext"
  fi
  mv -- "$1" "$dest"
}

find . \\( -name '.?*' -o -path ./gesendet \\) -prune -o -type f -print 2>/dev/null | LC_ALL=C sort >"$LIST"
total=$(wc -l <"$LIST" | tr -d ' ')
n=0 ok=0 taken=0 failed=0 skipped=0

if [ -n "$DRY" ]; then
  printf '%s %s\\n' "$(t "Dry run, nothing is sent. Target:" "Probelauf, nichts wird gesendet. Ziel:")" "$TARGET"
fi

while IFS= read -r f || [ -n "$f" ]; do
  n=$((n + 1))
  rel=\${f#./}
  name=\${rel##*/}
  case $rel in
    */*) dir=\${rel%/*} ;;
    *) dir= ;;
  esac
  if [ ! -f "$f" ]; then  # e.g. a name with a line break: not sent
    printf '[%s/%s] %s: %s\\n' "$n" "$total" "$rel" "$(t "skipped (name not readable)" "übersprungen (Name nicht lesbar)")"
    skipped=$((skipped + 1))
    continue
  fi
  if [ "$HERE/$rel" = "$SELF" ]; then
    continue
  fi
  case $(lower "$name") in
    thumbs.db|desktop.ini|docs-send.sh|docs-send.bat|*.part|*.crdownload|*.tmp) skipped=$((skipped + 1)); continue ;;
  esac
  if [ -n "$DRY" ]; then
    printf '[%s/%s] %s  %s\\n' "$n" "$total" "$rel" "$(preview "$dir")"
    continue
  fi
  printf '[%s/%s] %s ... ' "$n" "$total" "$rel"
  tries=0
  while :; do
    send "$rel" "$dir"
    if [ "$RC" -ne 0 ] || [ "$CODE" != 429 ] || [ "$tries" -ge 3 ]; then
      break
    fi
    tries=$((tries + 1))
    printf '%s ' "$(t "(limit of the intake link: waiting a minute)" "(Grenze des Einwurf-Links: eine Minute warten)")"
    sleep 61
  done
  if [ "$RC" -ne 0 ]; then
    printf '%s\\n' "$(t failed fehlgeschlagen)"
    sed 's/^/    /' "$ERR"
    case $RC in
      6|7|28) abort "Docs cannot be reached" "Docs ist nicht erreichbar" "$TARGET" ;;
      35) abort "The secure connection failed (right address and port? https:// or http://?)" \\
        "Die sichere Verbindung kam nicht zustande (Adresse und Port richtig? https:// oder http://?)" "$TARGET" ;;
      51|58|59|60|77|83|90|91)
        abort "The server's certificate is not trusted (with an own certificate authority, add its root certificate to the system's store)" \\
          "Dem Zertifikat des Servers wird nicht vertraut (bei eigener Zertifizierungsstelle deren Stammzertifikat im System hinterlegen)" ;;
    esac
    failed=$((failed + 1))
    continue
  fi
  result=""
  case $CODE in
    2??)
      if grep -q '"accepted": *[1-9]' "$BODY" || grep -q '"added": *\\[ *{' "$BODY"; then
        result=ok
      elif grep -q '"status": *409' "$BODY"; then
        result=there
      elif grep -q '"status": *202' "$BODY"; then
        result=held
      fi ;;
    401|403)
      printf '%s\\n' "$(t failed fehlgeschlagen)"
      if [ "$KIND" = docs ]; then
        abort "Docs asks for sign-in: its plain address works only without sign-in (DOCS_AUTH=none). Use your intake link (Settings › Sources)" \\
          "Docs verlangt eine Anmeldung: die Adresse von Docs selbst geht nur ohne Anmeldung (DOCS_AUTH=none). Bitte den Einwurf-Link nehmen (Einstellungen › Quellen)"
      fi
      abort "Not allowed" "Nicht erlaubt" "$(detail)" ;;
    404)
      printf '%s\\n' "$(t failed fehlgeschlagen)"
      abort "This intake link is not valid (any more); the current one is in Docs under Settings › Sources" \\
        "Dieser Einwurf-Link gilt nicht (mehr); den aktuellen gibt es in Docs unter Einstellungen › Quellen" "$TARGET" ;;
  esac
  case $result in
    ok) printf '%s\\n' "$(t ok ok)"; ok=$((ok + 1)) ;;
    there) printf '%s\\n' "$(t "already in Docs" "schon in Docs")"; taken=$((taken + 1)) ;;
    held) printf '%s\\n' "$(t "taken, held for checking" "angenommen, zur Prüfung zurückgehalten")"; taken=$((taken + 1)) ;;
    *)
      why=$(messages errors | head -n 1)
      [ -n "$why" ] || why=$(detail)
      printf '%s (HTTP %s)%s\\n' "$(t failed fehlgeschlagen)" "$CODE" "\${why:+: $why}"
      [ "$CODE" = 400 ] && abort "Docs refused the request" "Docs hat die Anfrage abgelehnt" "$why"
      failed=$((failed + 1))
      continue ;;
  esac
  messages warnings | while IFS= read -r w; do
    printf '    %s %s\\n' "$(t "note:" "Hinweis:")" "$w"
  done
  if [ -n "$MOVE" ]; then
    move "$f" "$dir" "$name" || { printf '    %s\\n' "$(t "could not be moved" "konnte nicht verschoben werden")"; failed=$((failed + 1)); }
  fi
done <"$LIST"

if [ -z "$DRY" ]; then
  printf '%s %s, %s %s, %s %s, %s %s\\n' "$(t "Sent:" "Gesendet:")" "$ok" "$(t "already there or held:" "schon da oder zurückgehalten:")" \\
    "$taken" "$(t "failed:" "fehlgeschlagen:")" "$failed" "$(t "skipped:" "übersprungen:")" "$skipped"
fi
[ "$failed" -eq 0 ]
`,Ot={bat:`docs-send.bat`,sh:`docs-send.sh`};function kt(e,t,n=e===`bat`?Et:Dt){if(!/^https?:\/\/[^\s"'`\\]+$/.test(t))throw Error(`Not a link for the folder script: ${t}`);let r=n.replace(/\r\n/g,`
`),[i,a]=e===`bat`?[/^set "DOCS_URL="$/m,()=>`set "DOCS_URL=${t.replace(/%/g,`%%`)}"`]:[/^DOCS_URL=""$/m,()=>`DOCS_URL='${t}'`];if(!i.test(r))throw Error(`The folder script has no DOCS_URL line.`);let o=r.replace(i,a);return e===`bat`?o.replace(/\n/g,`\r
`):o}function At(e,t){let n=e===`bat`?`application/x-bat`:`application/x-sh`;r(new Blob([kt(e,t)],{type:n}),Ot[e])}var jt=e=>e.split(/[,;\s]+/).map(e=>e.trim()).filter(Boolean);function Mt({link:e}){let t=t=>{try{At(t,e)}catch(e){_(e)}};return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`small grow`,children:a(`sendScript`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`bat`),children:a(`sendScriptWindows`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`sh`),children:a(`sendScriptUnix`)})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`sendScriptHint`)})]})}function Nt(){let[e,t]=(0,J.useState)(null),[n,r]=(0,J.useState)(``),[i,o]=(0,J.useState)(null),[s,l]=(0,J.useState)(``),u=!!V()?.is_admin,f=C(async()=>{let[e,n,r,i]=await Promise.all([d.get(`/intake-link`),d.get(`/inbox`),d.get(`/me`),u?O.users().then(e=>e.items):Promise.resolve([])]);return t(n),l((n.shared_addresses??[]).join(`, `)),{link:e,me:r,users:i}},[u]),[p,m]=(0,J.useState)(``),[v,y]=(0,J.useState)(null),[b,S]=x(),[w,T]=c(),E=w.get(`confirm`);(0,J.useEffect)(()=>{E&&(T(e=>(e.delete(`confirm`),e),{replace:!0}),O.confirmOwn(E).then(()=>{g(a(`rv3OwnConfirmed`)),f.reload()}).catch(_))},[E]);let D=n||f.data?.me.id||``;if(f.error)return(0,Y.jsx)(z,{error:f.error,onRetry:f.reload});if(!f.data||!e)return null;let k=e.pending?.[D]??[],{link:A,me:j,users:M}=f.data,N=i&&i.person===D?i:{person:D,own:[...e.own[D]??[],...e.pending?.[D]??[]].join(`, `),allowed:(e.allowed[D]??[]).join(`, `)},P=e=>o({...e,person:D}),ee=()=>S(async()=>{let e=await O.saveSenders({user_id:D,own:jt(N.own),allowed:jt(N.allowed)});o(null),f.reload(),e.pending.length&&g(a(e.confirm_by===`mail`?`rv3OwnPendingMail`:`rv3OwnPendingAdmin`,e.pending.join(`, `)))},a(`saved`)),te=()=>S(async()=>{await d.post(`/inbox`,{domain:e.domain,require_sender:e.require_sender,shared_addresses:jt(s)}),f.reload()},a(`saved`)),F=`versicherung+auto+${j.login}@${e.domain||`docs.example.com`}`;return(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsx)(`h2`,{children:a(`mailInTitle`)}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`mailInHint`)}),(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,Y.jsx)(`b`,{children:a(`intakeLink`)}),A.link?(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:A.link,onFocus:e=>e.target.select(),"aria-label":a(`intakeLink`)}),(0,Y.jsx)(`button`,{className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(A.link),g(a(`copied`))}catch{}},children:a(`copy`)}),(0,Y.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>h(a(`intakeRotateToast`),`intake-link`,async()=>{await d.post(`/intake-link`),f.reload()}),children:a(`intakeRotate`)})]}):(0,Y.jsx)(`div`,{className:`small muted`,children:a(`intakeNoUrl`)}),A.link&&(0,Y.jsx)(Mt,{link:A.link})]}),(0,Y.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,Y.jsx)(`b`,{children:a(`mailInAddress`)}),u&&(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`f`,children:[a(`mailInDomain`),(0,Y.jsx)(`input`,{className:`field`,style:{width:240,maxWidth:`100%`},value:e.domain,placeholder:`docs.example.com`,onChange:n=>t({...e,domain:n.target.value})})]}),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`grpSharedAddresses`),(0,Y.jsx)(`input`,{className:`field`,value:s,placeholder:`eingang, inbox`,onChange:e=>l(e.target.value)})]}),(0,Y.jsx)(`button`,{className:`btn`,disabled:b,onClick:te,children:a(`save`)})]}),(0,Y.jsxs)(`form`,{className:`col`,style:{gap:8},onSubmit:e=>{e.preventDefault(),ee()},children:[u&&M.length>1&&(0,Y.jsxs)(`label`,{className:`f`,style:{maxWidth:280},children:[a(`grpListsOf`),(0,Y.jsx)(`select`,{className:`field`,value:D,onChange:e=>r(e.target.value),children:M.map(e=>(0,Y.jsx)(`option`,{value:e.id,children:e.name},e.id))})]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`grpOwnAddresses`),(0,Y.jsx)(`input`,{className:`field`,value:N.own,placeholder:`ich@example.org, ich@example.net`,onChange:e=>P({...N,own:e.target.value})})]}),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`mailInSenders`),(0,Y.jsx)(`input`,{className:`field`,value:N.allowed,placeholder:a(`sendersExample`),onChange:e=>P({...N,allowed:e.target.value})})]}),(0,Y.jsx)(`button`,{className:`btn primary`,disabled:b,children:a(`save`)})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`grpOwnAddressesHint`)}),k.length>0&&(0,Y.jsx)(`div`,{className:`col small`,style:{gap:4},role:`note`,children:k.map(e=>(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`span`,{className:`chip warn`,children:e}),(0,Y.jsx)(`span`,{className:`muted grow`,children:a(`rv3OwnPending`)}),u&&(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:b,onClick:()=>S(async()=>{await O.approveOwn(D,e,!0),f.reload()},a(`saved`)),children:a(`rv3OwnApprove`)}),u&&(0,Y.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:b,onClick:()=>S(async()=>{await O.approveOwn(D,e,!1),f.reload()},a(`saved`)),children:a(`rv3OwnDrop`)})]},e))})]}),(!n||n===j.id)&&(0,Y.jsx)(Pt,{domain:e.domain}),(0,Y.jsxs)(`div`,{className:`small muted`,children:[a(`mailInExample`),` `,(0,Y.jsx)(`code`,{className:`break`,children:F})]}),e.shared_addresses.length>0&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`grpSharedAddressHint`,`${e.shared_addresses[0]}@${e.domain||`docs.example.com`}`)}),(0,Y.jsxs)(`div`,{className:`small muted`,children:[a(`grpMarkersHint`),` `,(0,Y.jsxs)(`code`,{className:`break`,children:[`Fwd: Stromrechnung @`,j.login,` #steuer`]})]}),(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),S(async()=>y(await d.post(`/inbox/try`,{address:p||F})))},children:[(0,Y.jsx)(`input`,{className:`field grow mono`,value:p,placeholder:F,onChange:e=>m(e.target.value),"aria-label":a(`mailInTry`)}),(0,Y.jsx)(`button`,{className:`btn sm`,children:a(`mailInTry`)})]}),v&&(0,Y.jsxs)(`div`,{className:`row small`,style:{gap:6},children:[(0,Y.jsxs)(`span`,{className:v.user?``:`warn-text`,children:[`→ `,v.user??a(`mailNoPerson`),v.space?` · ${v.space}`:``]}),v.tags.map(e=>(0,Y.jsx)(`span`,{className:`chip small`,children:e},e)),Object.entries(v.corrected).map(([e,t])=>(0,Y.jsxs)(`span`,{className:`muted`,children:[e,` → `,t]},e)),v.unknown.map(e=>(0,Y.jsxs)(`span`,{className:`chip small warn`,children:[e,`? (`,a(`mailInSuggested`),`)`]},e))]})]})]})}function Pt({domain:e}){let t=C(()=>O.secret(),[]),[n,r]=x();if(!t.data)return null;let i=t.data,o=e=>r(async()=>{await O.saveSecret(e),t.reload()},a(`saved`));return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,Y.jsx)(`b`,{className:`small`,children:a(`rv3SecretTitle`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`rv3SecretHint`)}),i.local?(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:i.address??`${i.local}@${e||`…`}`,"aria-label":a(`rv3SecretTitle`),onFocus:e=>e.target.select()}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>h(a(`rv3SecretRotateToast`),`secret-rotate`,async()=>{await O.saveSecret({enabled:!0,only:i.only,rotate:!0}),t.reload()}),children:a(`rv4SecretRotate`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>o({enabled:!1,only:!1}),children:a(`rv3SecretOff`)})]}),(0,Y.jsxs)(`label`,{className:`check small`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:i.only,disabled:n,onChange:e=>o({enabled:!0,only:e.target.checked})}),a(`rv3SecretOnly`)]})]}):(0,Y.jsx)(`div`,{children:(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:n,onClick:()=>o({enabled:!0,only:!1}),children:a(`rv3SecretMake`)})})]})}function Ft({value:e,label:t}){return(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:e,"aria-label":t,onFocus:e=>e.target.select()}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(e),g(a(`copied`))}catch{}},children:a(`copy`)})]})}function It(){let e=C(()=>d.get(`/dav-access`),[]),[t,n]=x(),[r,i]=(0,J.useState)(!1),[o,s]=(0,J.useState)(null);if(e.error)return(0,Y.jsx)(z,{error:e.error,onRetry:e.reload});if(!e.data)return null;let c=e.data,l=[...new Set([...c.urls,`${location.origin}/dav/`])],u=async()=>{(!c.enabled||await L(a(`davRenewQ`),{ok:a(`davRenew`),danger:!0}))&&n(async()=>{await d.post(`/dav-access`),i(!0),e.reload()},c.enabled?a(`davRenewed`):a(`davMade`))},f=async()=>{await L(a(`davOffQ`),{ok:a(`davOff`),danger:!0})&&n(async()=>{await d.del(`/dav-access`),e.reload()},a(`saved`))},p=o??c.levels;return(0,Y.jsxs)(`div`,{className:`card col dav-card`,style:{gap:8},children:[(0,Y.jsx)(`b`,{children:a(`davTitle`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`davHint`,c.show_minutes)}),c.enabled?(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`span`,{className:`small`,children:a(`davAddress`)}),l.map(e=>(0,Y.jsx)(Ft,{value:e,label:a(`davAddress`)},e)),(0,Y.jsxs)(`div`,{className:`row`,style:{gap:12},children:[(0,Y.jsxs)(`label`,{className:`f`,style:{minWidth:160},children:[a(`davUser`),(0,Y.jsx)(`input`,{className:`field mono`,readOnly:!0,value:c.user,onFocus:e=>e.target.select()})]}),(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`davPassword`),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow mono`,readOnly:!0,type:r?`text`:`password`,value:c.password??``,onFocus:e=>e.target.select(),"aria-label":a(`davPassword`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>i(!r),"aria-pressed":r,children:a(r?`hide`:`show`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(c.password??``),g(a(`copied`))}catch{}},children:a(`copy`)})]})]})]}),(0,Y.jsxs)(`form`,{className:`row`,onSubmit:t=>{t.preventDefault(),n(async()=>{await d.post(`/dav-access/settings`,{levels:p}),s(null),e.reload()},a(`saved`))},children:[(0,Y.jsxs)(`label`,{className:`f grow`,children:[a(`davLevels`),(0,Y.jsx)(`input`,{className:`field mono`,value:p,placeholder:`korrespondent,feld:Jahr`,onChange:e=>s(e.target.value)})]}),(0,Y.jsx)(`button`,{className:`btn`,disabled:t||p===c.levels,children:a(`save`)})]}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`davLevelsHint`)}),(0,Y.jsxs)(`ul`,{className:`small muted dav-clients`,children:[(0,Y.jsx)(`li`,{children:a(`davWindows`)}),(0,Y.jsx)(`li`,{children:a(`davMac`)}),(0,Y.jsx)(`li`,{children:a(`davLinux`)}),(0,Y.jsx)(`li`,{children:a(`davScanner`,c.max_upload_mb)})]}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn sm`,disabled:t,onClick:()=>void u(),children:a(`davRenew`)}),(0,Y.jsx)(`button`,{className:`btn sm ghost danger`,disabled:t,onClick:()=>void f(),children:a(`davOff`)})]})]}):(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{className:`btn primary`,disabled:t,onClick:()=>void u(),children:a(`davMake`)})})]})}function Lt(){let e=C(()=>O.scanSettings(),[]),[t,n]=x();if(!e.data)return null;let r=e.data,i=t=>n(async()=>{await O.saveScanSettings({inbox_visibility:r.inbox_visibility,personal_folders:r.personal_folders,...t}),e.reload(),H().catch(()=>void 0)},a(`saved`));return(0,Y.jsxs)(`div`,{className:`card col`,children:[(0,Y.jsx)(`b`,{children:a(`grpSharedInbox`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`grpSharedInboxHint`)}),(0,Y.jsxs)(`label`,{className:`f`,style:{maxWidth:360},children:[a(`grpVisibility`),(0,Y.jsxs)(`select`,{className:`field`,value:r.inbox_visibility,disabled:t,onChange:e=>i({inbox_visibility:e.target.value}),children:[(0,Y.jsx)(`option`,{value:`admins`,children:a(`grpVisibilityAdmins`)}),(0,Y.jsx)(`option`,{value:`all`,children:a(`grpVisibilityAll`)})]})]}),r.inbox_visibility===`all`&&(0,Y.jsx)(`span`,{className:`small warnbox`,role:`note`,children:a(`rv3InboxAllHint`)}),(0,Y.jsx)(`b`,{children:a(`grpDropFolders`)}),(0,Y.jsxs)(`label`,{className:`check`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:r.personal_folders,disabled:t,onChange:e=>i({personal_folders:e.target.checked})}),a(`grpDropFoldersOn`)]}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`grpDropFoldersHint`,(e=>e.includes(`\\`)?`${e}\\<login>\\`:`${e}/<login>/`)(r.personal_root??`/consume/personal`))})]})}function Rt(){let e=C(()=>d.get(`/network`),[]),[t,n]=(0,J.useState)(null),[r,i]=x();if(!e.data)return null;let o=(e.data.allow_internal??[]).join(`, `),s=t??o,c=e.data.from_env??[];return(0,Y.jsxs)(`form`,{className:`card col`,onSubmit:t=>{t.preventDefault();let r=s.split(/[\s,;]+/).map(e=>e.trim()).filter(Boolean);i(async()=>{await d.post(`/network`,{allow_internal:r}),n(null),e.reload()},a(`saved`))},children:[(0,Y.jsx)(`b`,{children:a(`networkInternal`)}),(0,Y.jsx)(`span`,{className:`small muted`,children:a(`networkInternalHint`)}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`input`,{className:`field grow`,value:s,placeholder:`nas.home.arpa, 192.168.178.20, 192.168.178.0/24`,"aria-label":a(`networkInternal`),onChange:e=>n(e.target.value)}),(0,Y.jsx)(`button`,{className:`btn`,disabled:r||s===o,children:a(`save`)})]}),c.length>0&&(0,Y.jsx)(`span`,{className:`small muted`,children:a(`networkInternalEnv`,c.join(`, `))})]})}var zt=e=>[a(`fetchResult`,e.found??e.new??0,e.documents,e.failed),...e.errors.slice(0,3)].join(` · `);function Bt({mailAllowed:e}){let t=!!V()?.is_admin,n=C(async()=>{let[e,n]=await Promise.all([O.mailboxes(),t?O.sources():Promise.resolve({items:[],m365_defaults:void 0})]);return{boxes:e.items,srcs:n.items,defaults:n.m365_defaults,mailDefaults:e.m365_defaults}},[t]),[r,i]=(0,J.useState)(null),[o,s]=x(),c=()=>{i(null),n.reload()},l=e=>s(async()=>{let t=await e();g(t),v(`docs`,`counts`),n.reload()});return(0,Y.jsxs)(`section`,{className:`col`,style:{gap:22,maxWidth:980},children:[(0,Y.jsx)(Nt,{}),(0,Y.jsx)(It,{}),t&&(0,Y.jsx)(Rt,{}),t&&(0,Y.jsx)(Lt,{}),(0,Y.jsx)(B,{state:n,children:({boxes:s,srcs:u,defaults:d,mailDefaults:f})=>(0,Y.jsxs)(Y.Fragment,{children:[t&&(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`folderSources`)}),(0,Y.jsxs)(`button`,{className:`btn`,onClick:()=>i(`src-new`),children:[`+ `,a(`newSource`)]})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`folderSourcesHint`)}),r===`src-new`&&(0,Y.jsx)(gt,{defaults:d,onSaved:c,onCancel:()=>i(null)}),u.map(e=>r===e.id?(0,Y.jsx)(gt,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,Y.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,Y.jsx)(`b`,{children:e.name}),e.shared_inbox&&(0,Y.jsx)(`span`,{className:`chip`,children:a(`grpSharedInbox`)}),(0,Y.jsxs)(`span`,{className:`muted small grow break`,children:[e.kind===`m365`?a(`kindM365`):e.kind,` · `,e.path||(e.kind===`m365`?a(`m365NoFolder`):``),` · `,e.enabled?a(`on`):a(`off`),e.last_run_at?` · ${a(`lastRun`)} ${ve(e.last_run_at)}`:``]}),e.last_error&&(0,Y.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,Y.jsx)(`button`,{className:`btn`,disabled:o||e.kind===`m365`&&!(e.m365?.signed_in&&e.m365.item_id),onClick:()=>l(async()=>zt(await O.runSource(e.id))),children:a(`fetch`)}),(0,Y.jsx)(`button`,{className:`btn ghost`,onClick:()=>i(e.id),children:a(`edit`)}),e.kind===`m365`&&(0,Y.jsx)(vt,{src:e,onChange:n.reload})]},e.id))]}),(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`mailboxes`)}),e&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsxs)(`button`,{className:`btn`,onClick:()=>i(`box-new`),children:[`+ `,a(`newMailbox`)]}),(0,Y.jsxs)(`button`,{className:`btn`,onClick:()=>i(`m365-new`),children:[`+ `,a(`m365MailNew`)]})]})]}),!e&&(0,Y.jsx)(`div`,{className:`muted`,children:a(`erpMail`)}),r===`box-new`&&(0,Y.jsx)(ht,{onSaved:c,onCancel:()=>i(null)}),r===`m365-new`&&(0,Y.jsx)(Ct,{defaults:f,onSaved:c,onCancel:()=>i(null)}),s.map(e=>r===e.id?e.kind===`m365-mail`?(0,Y.jsx)(Ct,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,Y.jsx)(ht,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,Y.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,Y.jsx)(`b`,{children:e.name}),e.kind===`m365-mail`?(0,Y.jsxs)(`span`,{className:`muted small grow break`,children:[a(`m365MailKind`),` · `,e.folder||a(`m365NoFolder`),e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.enabled?a(`on`):a(`off`)]}):(0,Y.jsxs)(`span`,{className:`muted small grow break`,children:[e.host,`:`,e.port??lt[e.security||`ssl`],` · `,a(e.security===`starttls`?`secStarttls`:e.security===`none`?`secNone`:`secSsl`),` · `,e.folder,e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.read_only?a(`readOnly`):``,` `,e.enabled?a(`on`):a(`off`)]}),(e.tags??[]).map(e=>(0,Y.jsx)(`span`,{className:`chip small`,children:e},e)),e.last_error&&(0,Y.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,Y.jsx)(`button`,{className:`btn`,disabled:o,onClick:()=>l(async()=>{let t=await O.testMailbox(e.id);return a(`mailboxTestResult`,t.messages,t.matching)}),children:a(`test`)}),(0,Y.jsx)(`button`,{className:`btn`,disabled:o,onClick:()=>l(async()=>zt(await O.fetchMailbox(e.id))),children:a(`fetch`)}),(0,Y.jsx)(`button`,{className:`btn ghost`,onClick:()=>i(e.id),children:a(`edit`)}),e.kind===`m365-mail`&&(0,Y.jsx)(wt,{box:e,onChange:n.reload})]},e.id))]})]})})]})}var Vt=[`added`,`filed`,`tagged`,`changed`,`date`,`schedule`,`button`],Ht=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`doc_date`,`date`],[`title`,`title`],[`status`,`f_status`],[`note`,`note`]],Ut=[`is`,`is_not`,`has`,`has_not`,`contains`,`gt`,`lt`,`set`,`unset`],Wt=[[`doc_type`,`type`],[`tag`,`tags`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`status`,`f_status`],[`source`,`f_source`],[`mailbox`,`f_mailbox`],[`text`,`f_text`]],Gt=[`add_tags`,`remove_tags`,`set_field`,`notify`,`log`,`todo`],Kt=[`mail`,`push`,`telegram`,`whatsapp`,`ntfy`,`webhook`],qt=[`due_date`,`doc_date`,`amount`,`title`,`note`,`fields.paid_on`],Jt=null;function Yt(){let[e,t]=(0,J.useState)([]);return(0,J.useEffect)(()=>{Jt??=O.mailboxes().then(e=>e.items.map(e=>e.name)).catch(()=>[]),Jt.then(t)},[]),e}var Xt=null;function Zt(){let[e,t]=(0,J.useState)([]);return(0,J.useEffect)(()=>{Xt??=O.fields().then(e=>[...new Set(e.items.map(e=>e.name))]).catch(()=>[]);let e=!0;return Xt.then(n=>{e&&t(n)}).catch(()=>void 0),()=>{e=!1}},[]),e}var Qt=e=>new Date(2026,0,4+e).toLocaleDateString(t(),{weekday:`long`}),Z=(e,t,n,r,i=170)=>(0,Y.jsx)(`select`,{className:`field`,style:{width:i},value:e,onChange:e=>n(e.target.value),"aria-label":r,children:t.map(([e,t])=>(0,Y.jsx)(`option`,{value:e,children:t},e))}),Q=(e,t,n,r=0,i=99)=>(0,Y.jsx)(`input`,{className:`field`,type:`number`,min:r,max:i,style:{width:72},value:Number(e??0),onChange:e=>t(Number(e.target.value)),"aria-label":n});function $t({tr:e,set:t}){let n=String(e.type??`filed`);return(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{style:{width:60},children:a(`when`)}),Z(n,Vt.map(e=>[e,a(`tr_${e}`)]),e=>t({type:e,...e===`date`?{field:`due_date`,days:3,hour:8}:e===`schedule`?{every:`weekly`,weekday:1,hour:8}:e===`changed`?{fields:[`tag`]}:{}}),a(`when`),220),n===`tagged`&&(0,Y.jsx)(`input`,{className:`field`,style:{width:160},value:String(e.tag??``),placeholder:a(`tags`),onChange:n=>t({...e,tag:n.target.value}),"aria-label":a(`tags`)}),n===`changed`&&(0,Y.jsx)(en,{tr:e,set:t}),n===`date`&&(0,Y.jsxs)(Y.Fragment,{children:[Z(String(e.field??`due_date`),[[`due_date`,a(`due`)],[`doc_date`,a(`date`)]],n=>t({...e,field:n}),a(`field`),130),Q(e.days,n=>t({...e,days:n}),a(`daysBefore`)),(0,Y.jsxs)(`span`,{className:`small`,children:[a(`daysBefore`),`, `,a(`atHour`)]}),Q(e.hour??8,n=>t({...e,hour:n}),a(`hourSuffix`),0,23),(0,Y.jsx)(`span`,{className:`small`,children:a(`hourSuffix`)})]}),n===`schedule`&&(0,Y.jsxs)(Y.Fragment,{children:[Z(String(e.every??`daily`),[`daily`,`weekly`,`monthly`].map(e=>[e,a(`every_${e}`)]),n=>t({...e,every:n}),a(`tr_schedule`),140),e.every===`weekly`&&Z(String(e.weekday??1),[1,2,3,4,5,6,7].map(e=>[String(e),Qt(e)]),n=>t({...e,weekday:Number(n)}),a(`weekdayLabel`),140),e.every===`monthly`&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`span`,{className:`small`,children:a(`onDay`)}),Q(e.day??1,n=>t({...e,day:n}),a(`onDay`),1,28)]}),(0,Y.jsx)(`span`,{className:`small`,children:a(`atHour`)}),Q(e.hour??8,n=>t({...e,hour:n}),a(`hourSuffix`),0,23),(0,Y.jsx)(`span`,{className:`small`,children:a(`hourSuffix`)})]})]})}function en({tr:e,set:t}){let n=Array.isArray(e.fields)?e.fields:[],r=n.filter(e=>e.startsWith(`fields.`)).map(e=>e.slice(7)),[i,o]=(0,J.useState)(r.join(`, `)),s=(r,i)=>t({...e,fields:i?[...n,r]:n.filter(e=>e!==r)}),c=Zt();return(0,Y.jsxs)(`span`,{className:`row small`,style:{gap:4},role:`group`,"aria-label":a(`wfWatch`),children:[(0,Y.jsx)(`span`,{children:a(`wfWatch`)}),Ht.map(([e,t])=>(0,Y.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:n.includes(e),onChange:t=>s(e,t.target.checked)}),a(t)]},e)),c.map(e=>(0,Y.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:n.includes(`custom.${e}`),onChange:t=>s(`custom.${e}`,t.target.checked)}),`✎ `,e]},`custom.${e}`)),(0,Y.jsx)(`input`,{className:`field`,style:{width:170},value:i,placeholder:a(`wfWatchOwn`),"aria-label":a(`wfWatchOwn`),onChange:e=>o(e.target.value),onBlur:()=>t({...e,fields:[...n.filter(e=>!e.startsWith(`fields.`)),...i.split(`,`).map(e=>e.trim()).filter(Boolean).map(e=>`fields.${e}`)]})})]})}function tn({a:e,set:t,remove:n,targets:r,made:i}){let o=t=>Array.isArray(e[t])?e[t]:[];return(0,Y.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[Z(e.type,Gt.map(e=>[e,a(`act_${e}`)]),e=>t({type:e,...e===`notify`&&r?{to:[{type:`person`,id:r.me}]}:{}}),a(`then`),190),(e.type===`add_tags`||e.type===`remove_tags`)&&(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:o(`tags`).join(`, `),placeholder:a(`wfTagsExample`),onChange:n=>t({...e,tags:n.target.value.split(`,`).map(e=>e.trim()).filter(Boolean)}),"aria-label":a(`tags`)}),e.type===`set_field`&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`input`,{className:`field`,list:`wf-fields`,style:{width:150},value:String(e.field??``),onChange:n=>t({...e,field:n.target.value}),"aria-label":a(`field`),placeholder:a(`field`)}),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.value??``),placeholder:a(`valueHint`),onChange:n=>t({...e,value:n.target.value}),"aria-label":a(`value`)})]}),e.type===`notify`&&(0,Y.jsxs)(Y.Fragment,{children:[(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:String(e.message??``),placeholder:a(`message`),onChange:n=>t({...e,message:n.target.value}),"aria-label":a(`message`)}),(0,Y.jsxs)(`span`,{className:`row small`,style:{gap:4},children:[Kt.map(n=>(0,Y.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:o(`channels`).includes(n),onChange:r=>t({...e,channels:r.target.checked?[...o(`channels`),n]:o(`channels`).filter(e=>e!==n)})}),a(`ch_${n}`)]},n)),o(`channels`).length===0&&(0,Y.jsxs)(`span`,{className:`muted`,children:[`(`,a(`allChannels`),`)`]})]}),(0,Y.jsx)(`div`,{style:{flexBasis:`100%`,order:1},children:(0,Y.jsx)(Se,{value:e.to??[],onChange:n=>t({...e,to:n}),targets:r,docSpace:!0,emptyLabel:a(i?`rmCreator`:`rmDocSpaceWrite`)})})]}),e.type===`log`&&(0,Y.jsx)(`input`,{className:`field grow`,value:String(e.text??``),onChange:n=>t({...e,text:n.target.value}),"aria-label":a(`note`)}),e.type===`todo`&&(0,Y.jsxs)(Y.Fragment,{children:[Z(String(e.kind??`task`),[[`task`,a(`otKind_task`)],[`note`,a(`otKind_note`)]],n=>t({...e,kind:n}),a(`kind`),110),(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.title??``),placeholder:a(`otWfTitle`),"aria-label":a(`title`),onChange:n=>t({...e,title:n.target.value})}),(0,Y.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:e.days==null?``:String(e.days),placeholder:a(`otWfDays`),"aria-label":a(`otWfDays`),onChange:n=>t({...e,days:n.target.value===``?void 0:Number(n.target.value)})})]}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,"aria-label":`${a(`remove`)}: ${a(`act_${e.type}`)}`,onClick:n,children:`×`})]})}function nn({wf:e,onSaved:t,edit:n,onDiscard:r,targets:i}){let[o,s]=(0,J.useState)(e),[c,l]=x(),[u,d]=(0,J.useState)(!1),f=Zt(),p=Yt(),m=[...Wt.map(([e,t])=>[e,a(t)]),...f.map(e=>[`custom.${e}`,`✎ ${e}`]),...o.conditions.filter(e=>!Wt.some(([t])=>t===e.field)&&!f.some(t=>`custom.${t}`===e.field)).map(e=>[e.field,e.field])],g=JSON.stringify(o)!==JSON.stringify(e)||!e.id;W(G(o,e));let _=(e,t)=>s({...o,conditions:t?o.conditions.map((n,r)=>r===e?t:n):o.conditions.filter((t,n)=>n!==e)}),v=(e,t)=>s({...o,actions:t?o.actions.map((n,r)=>r===e?t:n):o.actions.filter((t,n)=>n!==e)}),y=e=>l(async()=>t(await O.saveWorkflow(e)),a(`saved`));return(0,Y.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!n,style:{gap:8,opacity:o.enabled?1:.7},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`row small`,children:[(0,Y.jsx)(`input`,{type:`checkbox`,checked:o.enabled,onChange:()=>{let e={...o,enabled:!o.enabled};s(e),o.id&&y(e)}}),o.enabled?a(`on`):a(`off`)]}),(0,Y.jsx)(`input`,{className:`field grow`,style:{fontWeight:600},value:K(o.name),onChange:e=>s({...o,name:e.target.value}),"aria-label":a(`name`)}),o.trigger.type===`button`&&(0,Y.jsx)(`span`,{className:`chip`,children:a(`buttonLabel`)}),n&&(0,Y.jsx)(`button`,{className:`btn primary`,disabled:!g||c,onClick:()=>y(o),children:a(`save`)}),n&&o.id&&(0,Y.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${a(`remove`)}: ${K(o.name)}`,onClick:()=>h(a(`removedToast`,K(o.name)),o.id,async()=>{await O.deleteWorkflow(o.id),t(o)}),children:`×`}),!o.id&&r&&(0,Y.jsx)(`button`,{className:`btn ghost`,onClick:r,children:a(`cancel`)})]}),(0,Y.jsx)($t,{tr:o.trigger,set:e=>s({...o,trigger:e})}),o.conditions.map((e,t)=>(0,Y.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[(0,Y.jsx)(`span`,{className:`small muted`,style:{width:30},children:a(`andIf`)}),Z(e.field,m,n=>_(t,{...e,field:n,op:n!==`tag`&&(e.op===`has`||e.op===`has_not`)?e.op===`has`?`is`:`is_not`:e.op}),a(`field`),150),Z(e.op,Ut.map(e=>[e,a(`op_${e}`)]),n=>_(t,{...e,op:n}),a(`operator`),140),e.op!==`set`&&e.op!==`unset`&&(0,Y.jsx)(`input`,{className:`field grow`,style:{minWidth:120},value:String(e.value??``),onChange:n=>_(t,{...e,value:n.target.value}),"aria-label":a(`value`),list:e.field===`mailbox`?`wf-mailboxes`:void 0,placeholder:e.field===`doc_type`?`invoice`:e.field===`status`?`inbox`:e.field===`mailbox`?p[0]??``:``}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,"aria-label":`${a(`remove`)}: ${a(`andIf`)} ${t+1}`,onClick:()=>_(t,null),children:`×`})]},t)),o.conditions.some(e=>e.field===`mailbox`)&&(0,Y.jsx)(`datalist`,{id:`wf-mailboxes`,children:p.map(e=>(0,Y.jsx)(`option`,{value:e},e))}),o.actions.map((e,t)=>(0,Y.jsx)(tn,{a:e,set:e=>v(t,e),remove:()=>v(t,null),targets:i,made:!o.id||!!o.created_by},t)),n&&(0,Y.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>s({...o,conditions:[...o.conditions,{field:`tag`,op:`has`,value:``}]}),children:a(`addCondition`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>s({...o,actions:[...o.actions,{type:`add_tags`,tags:[]}]}),children:a(`addAction`)}),(0,Y.jsx)(`div`,{className:`grow`}),e.id&&(0,Y.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:g,title:g?a(`btSaveFirst`):void 0,onClick:()=>d(!0),children:a(`btApplyExisting`)})]}),u&&e.id&&(0,Y.jsx)(ne,{id:e.id,name:K(e.name),onClose:()=>d(!1)})]})}function rn(){let e=b(),t=V(),n=U(t),r=C(async()=>(await O.workflows()).items,[]),i=xe(),[o,s]=(0,J.useState)([]),c=e=>n||!!e.space_id,l=Zt();return(0,Y.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,Y.jsx)(`p`,{className:`small muted`,style:{margin:0},children:a(`workflowsHint`)}),!n&&(0,Y.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:a(`sharedAdminOnly`)}),(0,Y.jsx)(`datalist`,{id:`wf-fields`,children:[...qt,...l.map(e=>`custom.${e}`)].map(e=>(0,Y.jsx)(`option`,{value:e},e))}),(0,Y.jsx)(B,{state:r,children:t=>t.filter(t=>!t.id||!e.has(t.id)).map(e=>(0,Y.jsx)(nn,{wf:e,edit:c(e),onSaved:r.reload,targets:i.data},e.id+JSON.stringify(e)))}),o.map(e=>(0,Y.jsx)(nn,{wf:e.wf,edit:!0,targets:i.data,onSaved:()=>{s(t=>t.filter(t=>t.key!==e.key)),r.reload()},onDiscard:()=>s(t=>t.filter(t=>t.key!==e.key))},e.key)),n&&(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsxs)(`button`,{className:`btn`,onClick:()=>s([...o,{key:crypto.randomUUID(),wf:{name:a(`newWorkflow`),enabled:!0,position:(r.data?.length??0)+o.length,trigger:{type:`filed`},conditions:[],actions:[]}}]),children:[`+ `,a(`newWorkflow`)]})})]})}var an=[[``,`general`],[`sources`,`sourcesNav`],[`filing`,`filing`],[`workflows`,`workflows`],[`reminders`,`reminders`],[`opentodo`,`otNav`],[`learned`,`rv3Learned`]],on={learned:`learned`,sources:`mail`,filing:`filing`,workflows:`workflows`,reminders:`reminders`,opentodo:`opentodo`};function sn(){let{tab:e=``}=S(),t=o(),n=V();(0,J.useEffect)(()=>{n||H().catch(()=>void 0)},[n]);let r=an.find(([t])=>t===e)?.[1];if(m(r?`${a(r)} · ${a(`settings`)}`:a(`settings`)),we(e))return(0,Y.jsx)(f,{to:`/admin/${e}${t.search}${t.hash}`,replace:!0});if(!r)return(0,Y.jsx)(pe,{});let i=e===`filing`?(0,Y.jsx)(Xe,{}):e===`workflows`?(0,Y.jsx)(rn,{}):e===`reminders`?(0,Y.jsx)(ct,{}):e===`sources`?(0,Y.jsx)(Bt,{mailAllowed:!0}):e===`opentodo`?(0,Y.jsx)(nt,{}):e===`learned`?(0,Y.jsx)(tt,{}):(0,Y.jsx)(dn,{});return(0,Y.jsxs)(`section`,{className:`col`,style:{gap:18,maxWidth:1100},children:[(0,Y.jsxs)(`div`,{className:`page-head`,children:[(0,Y.jsx)(`h1`,{children:a(`settings`)}),on[e]&&(0,Y.jsx)(R,{topic:on[e]})]}),(0,Y.jsx)(cn,{label:a(`settings`),base:`/settings`,tabs:an}),(0,Y.jsx)(J.Suspense,{fallback:(0,Y.jsx)(`p`,{className:`muted loading`,role:`status`,children:a(`loading`)}),children:i})]})}function cn({label:e,base:t,tabs:r}){let i=(0,J.useRef)(null),{pathname:s}=o();return(0,J.useEffect)(()=>{let e=i.current,t=e?.querySelector(`.settings-tab.active`);e&&t&&(e.scrollLeft+=t.getBoundingClientRect().left-e.getBoundingClientRect().left-(e.clientWidth-t.offsetWidth)/2)},[s]),(0,Y.jsx)(`nav`,{ref:i,className:`settings-tabs`,"aria-label":e,children:(0,Y.jsx)(`div`,{className:`settings-tab-group`,children:r.map(([e,r])=>(0,Y.jsx)(n,{end:!0,to:`${t}${e?`/`+e:``}`,className:({isActive:e})=>`settings-tab${e?` active`:``}`,children:a(r)},e))})})}var ln=`AT.AU.BE.BG.CA.CH.CN.CY.CZ.DE.DK.EE.ES.FI.FR.GB.GR.HK.HR.HU.IE.IN.IS.IT.JP.KR.LI.LT.LU.LV.MC.MT.NL.NO.NZ.PH.PL.PT.RO.SE.SI.SK.TW.US.ZA`.split(`.`);function un(){let e=C(()=>d.get(`/settings/region`),[]),[n,r]=x(),i=(()=>{try{return new Intl.DisplayNames([t()],{type:`region`})}catch{return null}})(),o=e=>i?.of(e)??e,s=t=>r(async()=>{await d.post(`/settings/region`,{country:t||null}),e.reload()},a(`saved`));return(0,Y.jsx)(B,{state:e,children:e=>(0,Y.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`row small grow`,children:[a(`country`),(0,Y.jsxs)(`select`,{className:`field`,style:{width:240},disabled:n,value:e.stored?e.country??``:``,onChange:e=>s(e.target.value),children:[(0,Y.jsx)(`option`,{value:``,children:a(`countryFromLocale`,e.country?o(e.country):`—`)}),[...ln].sort((e,t)=>o(e).localeCompare(o(t))).map(e=>(0,Y.jsx)(`option`,{value:e,children:o(e)},e))]})]}),(0,Y.jsx)(R,{topic:`pay`})]}),(0,Y.jsxs)(`div`,{className:`small muted`,children:[a(`countryHint`),` `,a(`taxYear`,u(e.current[0]),u(e.current[1]))]})]})})}function dn(){let e=V(),n=C(async()=>e?.is_admin?(await O.users()).items:[],[e?.is_admin]),r=C(async()=>(await O.groups()).items,[]),[o,c]=(0,J.useState)(``),[u,f]=(0,J.useState)(!1),[p,m]=x();if(!e)return(0,Y.jsx)(`p`,{className:`muted loading`,role:`status`,children:a(`loading`)});let h=()=>{H().catch(_)},v=he(e)&&e.has_password!==!1;return(0,Y.jsxs)(`section`,{className:`col`,style:{gap:22,maxWidth:980},children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`span`,{className:`muted small grow`,children:[e.name,` · `,e.auth===`none`?a(`singleUser`):e.login]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[a(`language`),(0,Y.jsx)(`select`,{className:`field`,style:{width:160},value:t(),onChange:e=>void _e(e.target.value),children:i.map(e=>(0,Y.jsx)(`option`,{value:e,children:l(e)},e))})]}),(0,Y.jsx)(R,{topic:`languages`})]}),(0,Y.jsx)(un,{}),(0,Y.jsx)(gn,{}),(0,Y.jsx)(vn,{}),ge(e)&&(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`signInSection`)}),(0,Y.jsx)(R,{topic:`security`})]}),v&&(u?(0,Y.jsxs)(`div`,{className:`card col`,children:[(0,Y.jsx)(`b`,{children:a(`changePassword`)}),(0,Y.jsx)(M,{onDone:()=>{f(!1),g(a(`passwordChanged`))}})]}):null),(0,Y.jsxs)(`div`,{className:`row`,children:[v&&!u&&(0,Y.jsx)(`button`,{className:`btn`,onClick:()=>f(!0),children:a(`changePassword`)}),e.auth_portal_url&&(0,Y.jsxs)(`a`,{className:`btn`,href:e.auth_portal_url,target:`_blank`,rel:`noreferrer`,children:[a(`secondFactorSetup`),` ↗`]}),(0,Y.jsx)(`button`,{className:`btn`,onClick:()=>P().catch(_),children:a(`signOut`)}),me(e)&&(0,Y.jsx)(`button`,{className:`btn ghost`,onClick:async()=>{await L(a(`signOutAll`),{text:a(`signOutAllHint`),ok:a(`signOutAll`)})&&P(!0).catch(_)},children:a(`signOutAll`)})]}),e.auth_portal_url&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`secondFactorHint`)}),e.oidc&&(0,Y.jsx)(N,{name:e.oidc.name,linked:e.oidc.linked,hasPassword:v,onChange:()=>{h(),g(a(`saved`))}})]}),(0,Y.jsx)(ke,{}),e.drop_folder&&(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`grpDropFolder`)}),(0,Y.jsx)(R,{topic:`scan`})]}),(0,Y.jsxs)(`div`,{className:`card row`,children:[(0,Y.jsx)(`code`,{className:`mono break grow`,children:e.drop_folder}),(0,Y.jsx)(`button`,{className:`btn sm`,onClick:()=>navigator.clipboard?.writeText(e.drop_folder).then(()=>g(a(`copied`))).catch(()=>void 0),children:a(`copy`)})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`grpDropFolderHint`)})]}),(0,Y.jsxs)(`div`,{className:`col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`h2`,{className:`grow`,children:a(`spaces`)}),(0,Y.jsx)(R,{topic:`people`})]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`spacesHint`)}),n.error?(0,Y.jsx)(z,{error:n.error,onRetry:n.reload}):null,e.spaces.map(t=>(0,Y.jsxs)(`div`,{className:`card col`,children:[(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`b`,{className:`grow`,children:t.kind===`inbox`?a(`grpSharedInbox`):t.name}),(0,Y.jsx)(`span`,{className:`chip`,children:t.kind===`personal`?a(`personal`):t.kind===`inbox`?a(`grpSharedInbox`):a(`entity`)}),(0,Y.jsx)(`span`,{className:`chip`,children:s(`acc_${t.access}`)??t.access})]}),t.kind===`inbox`?(0,Y.jsx)(`div`,{className:`small muted`,children:a(`grpSharedInboxSpaceHint`)}):(0,Y.jsx)(Y.Fragment,{children:(0,Y.jsx)(hn,{space:t,meId:e.id,users:n.data??[],groups:r.data??[],onChange:h,mayShare:t.kind===`personal`?t.access===`owner`:t.access===`write`||e.is_admin})}),(0,Y.jsxs)(`div`,{className:`row small space-tools`,children:[t.kind!==`inbox`&&(t.kind===`personal`?t.access===`owner`:t.access===`write`)&&(0,Y.jsx)(pn,{space:t}),(t.access===`owner`||t.access===`write`||e.is_admin)&&(0,Y.jsx)(mn,{space:t})]})]},t.id)),(0,Y.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),o.trim()&&m(async()=>{await d.post(`/entities`,{name:o.trim()}),c(``),h()},a(`saved`))},children:[(0,Y.jsx)(`input`,{className:`field`,style:{width:260},value:o,placeholder:a(`newEntity`),onChange:e=>c(e.target.value),"aria-label":a(`newEntity`)}),(0,Y.jsx)(`button`,{className:`btn`,disabled:p||!o.trim(),children:a(`create`)})]})]})]})}var fn=[[`name`,`name`,`organization`],[`street`,`rpStreet`,`street-address`],[`postal_code`,`rpPostal`,`postal-code`],[`city`,`rpCity`,`address-level2`],[`country`,`country`,`country-name`],[`email`,`email`,`email`],[`phone`,`phone`,`tel`],[`signature`,`rpSignature`,`name`]];function pn({space:e}){let[t,n]=(0,J.useState)(null),[r,i]=(0,J.useState)(null),[o,s]=x();return W(!!t&&!!r&&JSON.stringify(t)!==JSON.stringify(r)),t?(0,Y.jsxs)(`form`,{className:`col space-open`,style:{gap:6},onSubmit:e=>{e.preventDefault(),s(async()=>{let{stored:e,may_edit:r,...a}=t,o=await O.saveLetterhead(a);n(null),i(o)},a(`saved`))},children:[(0,Y.jsxs)(`b`,{className:`small`,children:[`✉ `,a(`rpAddress`)]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`rpAddressHint`)}),(0,Y.jsx)(`div`,{className:`kv`,children:fn.map(([r,i,o])=>(0,Y.jsxs)(`label`,{className:`f`,children:[a(i),(0,Y.jsx)(`input`,{className:`field`,autoComplete:o,value:String(t[r]??``),placeholder:r===`name`?e.name:r===`signature`?a(`rpSignatureHint`):``,onChange:e=>n({...t,[r]:e.target.value})})]},r))}),(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsx)(`button`,{className:`btn primary sm`,disabled:o||!t.may_edit,children:a(`save`)}),(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>n(null),children:a(`cancel`)})]})]}):(0,Y.jsxs)(`button`,{className:`btn sm ghost`,onClick:()=>s(async()=>{let t=await O.letterhead(e.id);n(t),i(t)}),children:[`✉ `,a(`rpAddress`)]})}function mn({space:e}){let[t,n]=(0,J.useState)(null),[r,i]=x(),o=()=>i(async()=>n(await O.pdfPasswords(e.id)));return t?(0,Y.jsxs)(`div`,{className:`col pdf-passwords space-open`,style:{gap:6},children:[(0,Y.jsxs)(`b`,{className:`small`,children:[`🔑 `,a(`pdfPwList`)]}),(0,Y.jsx)(`div`,{className:`small muted`,children:a(`pdfPwListHint`)}),t.length===0&&(0,Y.jsx)(`div`,{className:`small muted`,children:a(`pdfPwNone`)}),t.map(t=>(0,Y.jsxs)(`div`,{className:`row small`,style:{flexWrap:`wrap`},children:[(0,Y.jsx)(`b`,{children:t.label}),(0,Y.jsx)(`span`,{className:`chip`,children:t.scope===`space`?a(`pdfPwScopeSpace`):t.document_id?(0,Y.jsx)(E,{to:`/documents/${t.document_id}`,children:t.document_title??a(`pdfPwScopeDoc`)}):a(`pdfPwScopeDoc`)}),!t.usable&&(0,Y.jsx)(`span`,{className:`chip`,style:{color:`var(--bad)`,borderColor:`var(--bad)`},children:a(`pdfPwUnusable`)}),(0,Y.jsxs)(`span`,{className:`muted grow`,children:[a(`pdfPwCreated`,u(t.created_at),t.created_by),t.last_used_at?` · ${a(`pdfPwUsed`,u(t.last_used_at))}`:``,` · `,a(`pdfPwOpened`,t.opened_count),t.scope===`space`&&(t.stored_opened||t.stored_pending)?` · ${a(t.stored_pending?`pdfStoredPending`:`pdfStoredOpened`,t.stored_opened??0)}`:``]}),(0,Y.jsx)(`button`,{className:`btn ghost sm`,disabled:r,onClick:async()=>{await L(a(`pdfPwForget`),{text:`${t.label}: ${a(`pdfPwForgetHint`)}`,ok:a(`pdfPwForget`),danger:!0})&&i(async()=>{await O.forgetPdfPassword(t.id),n(await O.pdfPasswords(e.id))},a(`pdfPwForgotten`))},children:a(`pdfPwForget`)})]},t.id)),(0,Y.jsx)(`div`,{className:`row`,children:(0,Y.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>n(null),children:a(`close`)})})]}):(0,Y.jsxs)(`button`,{className:`btn sm ghost`,disabled:r,onClick:()=>void o(),children:[`🔑 `,a(`pdfPwList`)]})}var $=8;function hn({space:e,meId:t,users:n,groups:r,mayShare:i,onChange:o}){let s=b(),[c,l]=x(),[u,f]=(0,J.useState)(!1),[p,m]=(0,J.useState)(null),[h,v]=(0,J.useState)(`read`),y=e.members.filter(t=>!s.has(`${e.id}:${t.user_id}`)),S=(e.groups??[]).filter(t=>!s.has(`sg:${e.id}:${t.group_id}`)),C=(t,n)=>d.post(`/spaces/${e.id}/members`,{user_id:t,access:n}),w=[...y.map(t=>(0,Y.jsxs)(`span`,{className:`chip`,children:[t.name,`: `,(0,Y.jsx)(_n,{value:t.access,may:i,busy:c,what:t.name,onSwitch:e=>l(async()=>{await C(t.user_id,e),o()},a(`saved`))}),i&&(0,Y.jsx)(`button`,{className:`x`,"aria-label":a(`removeMember`,t.name,e.name),title:a(`remove`),onClick:()=>l(async()=>{await C(t.user_id,`none`),o(),g(a(`memberRemovedToast`,t.name,e.name),()=>{C(t.user_id,t.access).then(o).catch(_)})}),children:`×`})]},`u`+t.user_id)),...S.map(t=>(0,Y.jsxs)(`span`,{className:`chip`,children:[a(`grpChip`,t.name),`: `,(0,Y.jsx)(_n,{value:t.access,may:i,busy:c,what:t.name,onSwitch:n=>l(async()=>{await O.spaceGroup(e.id,t.group_id,n),o()},a(`saved`))}),i&&(0,Y.jsx)(`button`,{className:`x`,"aria-label":a(`grpRemoveSpace`,e.name,t.name),title:a(`remove`),onClick:()=>l(async()=>{await O.spaceGroup(e.id,t.group_id,`none`),o(),g(a(`grpSpaceRemovedToast`,e.name,t.name),()=>{O.spaceGroup(e.id,t.group_id,t.access).then(o).catch(_)})}),children:`×`})]},`g`+t.group_id))],T=[...n.filter(n=>n.id!==t&&!e.members.some(e=>e.user_id===n.id)).map(e=>({key:`u`+e.id,label:e.name,add:()=>C(e.id,h)})),...r.filter(t=>!(e.groups??[]).some(e=>e.group_id===t.id)).map(t=>({key:`g`+t.id,label:a(`grpChip`,t.name),add:()=>O.spaceGroup(e.id,t.id,h)}))],E=(p??``).trim().toLowerCase(),D=T.filter(e=>e.label.toLowerCase().includes(E)).slice(0,8),k=e=>l(async()=>{await e.add(),m(null),o()},a(`saved`));return!w.length&&(!i||!T.length)?null:(0,Y.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,Y.jsxs)(`div`,{className:`row small`,children:[u?w:w.slice(0,$),w.length>$&&(0,Y.jsx)(`button`,{className:`btn ghost sm`,onClick:()=>f(!u),children:u?a(`showLess`):a(`moreCount`,w.length-$)}),i&&T.length>0&&p===null&&(0,Y.jsxs)(`button`,{className:`btn ghost sm`,onClick:()=>m(``),"aria-label":a(`shareSpace`,e.name),children:[`+ `,a(`share`)]})]}),i&&p!==null&&(0,Y.jsxs)(`div`,{className:`col share-find`,style:{gap:6},children:[(0,Y.jsxs)(`div`,{className:`row small`,children:[(0,Y.jsx)(`input`,{className:`field grow`,autoFocus:!0,value:p,placeholder:a(`shareFind`),"aria-label":a(`shareSpace`,e.name),disabled:c,onChange:e=>m(e.target.value),onKeyDown:e=>{e.key===`Enter`&&E&&D[0]&&(e.preventDefault(),k(D[0])),e.key===`Escape`&&m(null)}}),(0,Y.jsxs)(`select`,{className:`field`,style:{width:`auto`},value:h,onChange:e=>v(e.target.value),"aria-label":a(`shareAccess`),children:[(0,Y.jsx)(`option`,{value:`read`,children:a(`acc_read`)}),(0,Y.jsx)(`option`,{value:`write`,children:a(`acc_write`)})]}),(0,Y.jsx)(`button`,{className:`btn ghost sm`,onClick:()=>m(null),children:a(`cancel`)})]}),(0,Y.jsxs)(`div`,{className:`row small`,children:[D.map(e=>(0,Y.jsx)(`button`,{className:`btn sm`,disabled:c,onClick:()=>void k(e),children:e.label},e.key)),!D.length&&(0,Y.jsx)(`span`,{className:`muted`,children:a(`shareNoMatch`)}),T.filter(e=>e.label.toLowerCase().includes(E)).length>D.length&&(0,Y.jsx)(`span`,{className:`muted`,children:a(`shareTypeMore`)})]})]})]})}function gn(){let e=ce(),t=oe(),n=F();return(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`row small`,children:[a(`thScheme`),(0,Y.jsx)(`select`,{className:`field`,style:{width:`auto`},value:e.scheme,onChange:t=>e.setScheme(t.target.value),"data-testid":`theme-scheme`,children:se.map(e=>(0,Y.jsx)(`option`,{value:e,children:a(`th_${e}`)},e))})]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[a(`thLook`),(0,Y.jsxs)(`select`,{className:`field`,style:{width:`auto`},value:e.look,onChange:t=>e.setLook(t.target.value),"data-testid":`theme-look`,title:a(`thLookHint`),children:[(0,Y.jsx)(`option`,{value:`standard`,children:a(`th_standard`)}),(0,Y.jsx)(`option`,{value:`contrast`,children:a(`th_contrast`)})]})]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[a(`icStyle`),(0,Y.jsx)(`select`,{className:`field`,style:{width:`auto`},value:t.style,onChange:e=>t.setStyle(e.target.value),"data-testid":`icon-style`,title:a(`icStyleHint`),children:ae.map(e=>(0,Y.jsx)(`option`,{value:e,children:a(`ic_${e}`)},e))})]}),(0,Y.jsxs)(`label`,{className:`row small`,children:[a(`coColour`),(0,Y.jsx)(`select`,{className:`field`,style:{width:`auto`},value:n.colour,onChange:e=>n.setColour(e.target.value),"data-testid":`colour-setting`,title:a(`coColourHint`),children:le.map(e=>(0,Y.jsx)(`option`,{value:e,children:a(`co_${e}`)},e))})]})]})}function _n({value:e,may:t,busy:n,what:r,onSwitch:i}){let o=s(`acc_${e}`)??e;if(!t||e!==`read`&&e!==`write`)return(0,Y.jsx)(Y.Fragment,{children:o});let c=e===`read`?`write`:`read`;return(0,Y.jsx)(`button`,{className:`link`,disabled:n,onClick:()=>i(c),title:a(`accSwitch`,r,a(`acc_${c}`)),children:o})}function vn(){let[e,t]=ie();return y(`(min-width: 900px) and (pointer: fine)`)?(0,Y.jsxs)(`div`,{className:`row`,children:[(0,Y.jsxs)(`label`,{className:`row small grow`,children:[a(`wkViewer`),(0,Y.jsxs)(`select`,{className:`field`,style:{width:`auto`},value:e?`pdf`:`pictures`,onChange:e=>t(e.target.value===`pdf`),"data-testid":`viewer-setting`,children:[(0,Y.jsx)(`option`,{value:`pictures`,children:a(`wkViewerPictures`)}),(0,Y.jsx)(`option`,{value:`pdf`,children:a(`wkViewerPdf`)})]})]}),(0,Y.jsx)(R,{topic:`documents`})]}):null}export{cn as n,Ce as r,sn as t};