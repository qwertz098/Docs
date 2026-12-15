import{n as e}from"./rolldown-runtime-Dl_DZoUm.js";import{B as t,D as n,F as r,J as i,K as a,M as o,P as s,R as c,S as l,T as u,W as d,_ as f,d as p,h as m,i as h,k as g,n as _,p as v,q as ee,r as y,s as b,t as x,u as S,x as C,z as te}from"./jsx-runtime-DON1Znq8.js";import{o as w,t as T}from"./api-CS4I1sxy.js";import{S as E,_ as D,c as O,f as k,g as A,i as j,l as M,m as ne,p as re,v as N,x as ie}from"./Batch-DmaZGw7k.js";import{a as P,t as ae}from"./Dialog-DVQjHml1.js";import{t as F}from"./HelpLink-DqE6rvq7.js";import{i as oe,n as I,r as L}from"./Load-DLVnOIGI.js";import{c as se,f as R,h as ce,n as le,o as z,r as ue,t as de}from"./session-DZwWCjWK.js";import{r as B,t as V}from"./unsaved-DPLgMDNn.js";import{_ as H,h as fe,i as pe,m as me}from"./docs-D4_BZFTl.js";import{r as he}from"./objects-B9WupnzF.js";import{r as ge,t as _e}from"./Recipients-CNKEdN48.js";var U=e(i(),1),ve=[[`people`,`people`],[`ai`,`ai`],[`backup`,`backups`],[`import`,`importNav`],[`quarantine`,`quarantine`],[`apps`,`appsNav`],[`bank-codes`,`bankCodes`],[`ocr-languages`,`ocrLangNav`]],ye=e=>ve.some(([t])=>t===e);function be(e,t){let n=new URLSearchParams(e.replace(/^#/,``)),r=n.has(`device_key`)?n:t.has(`device_key`)?t:null;return r?{key:(r.get(`device_key`)??``).toLowerCase(),name:(r.get(`device_name`)??``).slice(0,80)||`Desktop`}:null}var W=x(),xe=/^[0-9a-f]{64}$/;function G(e){return e.connected?[s(`dskConnectedOn`,n(e.created_at)),e.last_used_at?s(`dskLastUsed`,n(e.last_used_at,!0)):``,e.expires_at?s(`rv4DskExpires`,n(e.expires_at)):``].filter(Boolean).join(` · `):s(`dskWaiting`,e.code??``)}function Se(){let e=y(async()=>(await T.devices()).items,[]),[t,n]=ee(),[r,i]=_(),[a,o]=(0,U.useState)(location.hash);(0,U.useEffect)(()=>{let e=()=>o(location.hash);return window.addEventListener(`hashchange`,e),()=>window.removeEventListener(`hashchange`,e)},[]);let c=be(a,t),l=c?.key??``,u=c?.name??`Desktop`,d=!!c,f=()=>{if(location.hash&&(history.replaceState(history.state,``,location.pathname+location.search),o(``)),t.has(`device_key`)){let e=new URLSearchParams(t);e.delete(`device_key`),e.delete(`device_name`),n(e,{replace:!0})}},p=async t=>{await P(s(`dskRemoveAsk`,t.name),{text:s(`dskRemoveHint`),ok:s(`dskRemove`),danger:!0})&&await i(async()=>{await T.removeDevice(t.id),e.reload()},s(`dskRemovedToast`,t.name))};return(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`dskTitle`)}),(0,W.jsx)(F,{topic:`desktop`})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`dskHint`)}),(0,W.jsx)(L,{state:e,empty:s(`dskNone`),children:e=>e.map(e=>(0,W.jsxs)(`div`,{className:`card row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:e.name}),(0,W.jsx)(`span`,{className:`small muted`,children:G(e)}),(0,W.jsx)(`button`,{className:`btn sm ghost`,disabled:r,onClick:()=>{p(e).catch(()=>void 0)},children:s(`dskRemove`)})]},e.id))}),(0,W.jsx)(Ce,{}),d&&(0,W.jsx)(ae,{labelledBy:`dsk-title`,onClose:f,className:`ask`,children:xe.test(l)?(0,W.jsxs)(`form`,{className:`col`,onSubmit:t=>{t.preventDefault(),i(async()=>{await T.approveDevice(l,u),e.reload(),f()},s(`dskApprovedToast`,u))},children:[(0,W.jsx)(`h2`,{id:`dsk-title`,children:s(`dskApproveTitle`,u)}),(0,W.jsx)(`p`,{className:`small`,style:{margin:0},children:s(`dskApproveText`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`span`,{className:`small muted`,children:s(`dskApproveCode`)}),(0,W.jsx)(`code`,{className:`mono otp`,children:`${l.slice(0,4)}-${l.slice(4,8)}`.toUpperCase()})]}),(0,W.jsx)(`p`,{className:`small warn-text`,style:{margin:0},children:s(`dskApproveWarn`)}),(0,W.jsxs)(`div`,{className:`row dlg-actions`,children:[(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:f,children:s(`cancel`)}),(0,W.jsx)(`button`,{className:`btn primary`,disabled:r,autoFocus:!0,children:s(`dskApprove`)})]})]}):(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsx)(`h2`,{id:`dsk-title`,children:s(`dskTitle`)}),(0,W.jsx)(`div`,{className:`warn`,role:`alert`,children:s(`dskBadLink`)}),(0,W.jsx)(`div`,{className:`row dlg-actions`,children:(0,W.jsx)(`button`,{className:`btn primary`,onClick:f,children:s(`done`)})})]})})]})}function Ce(){let e=R();return!e?.is_admin||e.auth===`none`?null:(0,W.jsx)(we,{})}function we(){let e=y(async()=>(await T.allDevices()).items,[]),[t,n]=_(),r=R(),i=async t=>{await P(s(`rv4DskAdminRemoveAsk`,t.name,t.person??t.login??``),{text:s(`dskRemoveHint`),ok:s(`dskRemove`),danger:!0})&&await n(async()=>{await T.removeAnyDevice(t.id),e.reload()},s(`dskRemovedToast`,t.name))};return(0,W.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,W.jsx)(`h3`,{style:{margin:`8px 0 0`},children:s(`rv4DskAllTitle`)}),(0,W.jsx)(L,{state:e,empty:s(`dskNone`),children:e=>e.filter(e=>e.login!==r?.login).map(e=>(0,W.jsxs)(`div`,{className:`card row`,children:[(0,W.jsxs)(`b`,{className:`grow`,children:[e.name,` `,(0,W.jsxs)(`span`,{className:`muted small`,children:[`· `,e.person??e.login]})]}),(0,W.jsx)(`span`,{className:`small muted`,children:G(e)}),(0,W.jsx)(`button`,{className:`btn sm ghost`,disabled:t,onClick:()=>{i(e).catch(()=>void 0)},children:s(`dskRemove`)})]},e.id))})]})}var K=[`text`,`number`,`money`,`date`,`boolean`,`select`,`url`,`document`],Te=e=>({name:``,type:`text`,currency:`EUR`,options:``,space_id:e});function Ee({f:e,edit:t,onSaved:n}){let[r,i]=(0,U.useState)({id:e.id,name:e.name,type:e.type,currency:e.currency??``,options:e.options.join(`, `),space_id:e.space_id}),[a,o]=_(),c=r.name!==e.name||r.type!==e.type||(r.currency||``)!==(e.currency||``)||r.options!==e.options.join(`, `);return(0,W.jsxs)(`div`,{className:`row named-row cf-row`,children:[(0,W.jsx)(`input`,{className:`field`,style:{width:200},value:r.name,disabled:!t,"aria-label":s(`name`),onChange:e=>i({...r,name:e.target.value})}),(0,W.jsx)(`select`,{className:`field`,style:{width:150},value:r.type,disabled:!t||e.used>0,"aria-label":s(`cfType`),onChange:e=>i({...r,type:e.target.value}),children:K.map(e=>(0,W.jsx)(`option`,{value:e,children:s(`cfType_${e}`)},e))}),r.type===`money`&&(0,W.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:r.currency,disabled:!t,"aria-label":s(`cfCurrency`),onChange:e=>i({...r,currency:e.target.value.toUpperCase()})}),r.type===`select`&&(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:r.options,disabled:!t,placeholder:s(`cfOptionsHint`),"aria-label":s(`cfOptions`),onChange:e=>i({...r,options:e.target.value})}),(0,W.jsx)(`span`,{className:`muted small count-col`,children:s(`count`,e.used)}),t&&(0,W.jsx)(`button`,{className:`btn`,disabled:!c||a||!r.name.trim(),onClick:()=>o(async()=>{await T.saveField({id:e.id,name:r.name,type:r.type,currency:r.type===`money`?r.currency:null,options:r.type===`select`?r.options.split(`,`).map(e=>e.trim()).filter(Boolean):[]}),n(),m(`docs`)},s(`saved`)),children:s(`save`)}),t&&(0,W.jsx)(`button`,{className:`btn ghost danger`,disabled:a,"aria-label":`${s(`remove`)}: ${e.name}`,onClick:()=>o(async()=>{(!e.used||await P(s(`cfDeleteUsed`,e.name,e.used),{danger:!0,ok:s(`remove`)}))&&(await T.deleteField(e.id),n(),m(`docs`))},s(`saved`)),children:`×`})]})}function De({edit:e}){let t=(R()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[n,r]=(0,U.useState)(()=>Te(t[0]?.id??``)),i=y(()=>T.fields().then(e=>e.items),[]),[a,o]=_(),c=n.space_id||t[0]?.id||``,l=()=>o(async()=>{await T.saveField({name:n.name.trim(),type:n.type,space_id:c,currency:n.type===`money`?n.currency:null,options:n.type===`select`?n.options.split(`,`).map(e=>e.trim()).filter(Boolean):[]}),r(Te(c)),i.reload()},s(`saved`));return(0,W.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`cfHint`)}),e&&(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),n.name.trim()&&l()},children:[t.length>1&&(0,W.jsx)(`select`,{className:`field`,style:{width:180},value:c,"aria-label":s(`spaces`),onChange:e=>r({...n,space_id:e.target.value}),children:t.map(e=>(0,W.jsx)(`option`,{value:e.id,children:e.name},e.id))}),(0,W.jsx)(`input`,{className:`field`,style:{width:220},value:n.name,placeholder:s(`cfNewField`),"aria-label":s(`name`),onChange:e=>r({...n,name:e.target.value})}),(0,W.jsx)(`select`,{className:`field`,style:{width:150},value:n.type,"aria-label":s(`cfType`),onChange:e=>r({...n,type:e.target.value}),children:K.map(e=>(0,W.jsx)(`option`,{value:e,children:s(`cfType_${e}`)},e))}),n.type===`money`&&(0,W.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:n.currency,"aria-label":s(`cfCurrency`),onChange:e=>r({...n,currency:e.target.value.toUpperCase()})}),n.type===`select`&&(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:n.options,placeholder:s(`cfOptionsHint`),"aria-label":s(`cfOptions`),onChange:e=>r({...n,options:e.target.value})}),(0,W.jsx)(`button`,{className:`btn`,disabled:a||!n.name.trim()||n.type===`select`&&!n.options.trim(),children:s(`create`)})]}),(0,W.jsx)(L,{state:i,children:n=>(0,W.jsxs)(`div`,{className:`col`,style:{gap:12},children:[t.filter(e=>n.some(t=>t.space_id===e.id)).map(r=>(0,W.jsxs)(`div`,{className:`card col list-card`,children:[t.length>1&&(0,W.jsx)(`b`,{className:`small`,children:r.name}),n.filter(e=>e.space_id===r.id).map(t=>(0,W.jsx)(Ee,{f:t,edit:e,onSaved:i.reload},t.id+t.name+t.type+t.used+t.options.join()))]},r.id)),n.length===0&&(0,W.jsx)(`p`,{className:`muted`,children:s(`cfEmpty`)})]})})]})}function Oe({r:e,edit:t,onSaved:n}){let r=(R()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[i,a]=(0,U.useState)({id:e.id,name:e.name,prefix:e.prefix,separator:e.separator,digits:e.digits,next_number:e.next_number,space_id:e.space_id??``,box:e.box??``}),[o,c]=_(),l=()=>c(async()=>{await T.saveRange({...i,space_id:i.space_id||null,box:i.box||null}),n()},s(`saved`)),u=`${i.prefix}${i.separator}${String(i.next_number??1).padStart(Number(i.digits)||1,`0`)}`;return(0,W.jsxs)(`fieldset`,{className:`row plain-fieldset asn-range`,disabled:!t,style:{alignItems:`flex-end`},children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`name`),(0,W.jsx)(`input`,{className:`field`,style:{width:130},value:i.name,onChange:e=>a({...i,name:e.target.value})})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperPrefix`),(0,W.jsx)(`input`,{className:`field mono`,style:{width:80},value:i.prefix,disabled:!t||e.papers>0&&!e.default,onChange:e=>a({...i,prefix:e.target.value})})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`asnSeparator`),(0,W.jsx)(`select`,{className:`field`,style:{width:70},value:i.separator,onChange:e=>a({...i,separator:e.target.value}),children:[` `,`-`,`/`,`.`,``].map(e=>(0,W.jsx)(`option`,{value:e,children:e===` `?`␣`:e||`–`},e))})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperDigits`),(0,W.jsx)(`input`,{className:`field`,type:`number`,min:1,max:9,style:{width:64},value:i.digits,onChange:e=>a({...i,digits:Number(e.target.value)})})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`asnNext`),(0,W.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:90},value:i.next_number??``,onChange:e=>a({...i,next_number:Number(e.target.value)})})]}),!e.default&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`spaces`),(0,W.jsxs)(`select`,{className:`field`,style:{width:150},value:i.space_id,onChange:e=>a({...i,space_id:e.target.value}),children:[(0,W.jsx)(`option`,{value:``,children:s(`asnAnySpace`)}),r.map(e=>(0,W.jsx)(`option`,{value:e.id,children:e.name},e.id))]})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`asnBox`),(0,W.jsx)(`input`,{className:`field`,style:{width:150},value:i.box,placeholder:s(`boxExample`),onChange:e=>a({...i,box:e.target.value})})]})]}),(0,W.jsx)(`span`,{className:`small muted mono`,title:s(`asnExample`),children:u}),(0,W.jsx)(`span`,{className:`small muted`,children:e.default?s(`asnDefault`):s(`count`,e.papers)}),t&&(0,W.jsx)(`button`,{type:`button`,className:`btn`,disabled:o||!i.name.trim()||!i.prefix.trim(),onClick:l,children:s(`save`)}),t&&!e.default&&e.papers===0&&(0,W.jsx)(`button`,{type:`button`,className:`btn ghost danger`,"aria-label":`${s(`remove`)}: ${e.name}`,disabled:o,onClick:()=>c(async()=>{await T.deleteRange(e.id),n()}),children:`×`})]})}function ke({edit:e,ranges:t,onSaved:n}){let[r,i]=_(),[a,o]=(0,U.useState)({name:``,prefix:``});return(0,W.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,W.jsx)(`b`,{children:s(`asnRanges`)}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`asnRangesHint`)}),t.map(t=>(0,W.jsx)(Oe,{r:t,edit:e,onSaved:n},t.id+t.next_number+t.prefix+t.papers)),e&&(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i(async()=>{await T.saveRange({name:a.name.trim(),prefix:a.prefix.trim(),separator:`-`,digits:5}),o({name:``,prefix:``}),n()},s(`saved`))},children:[(0,W.jsx)(`input`,{className:`field`,style:{width:160},value:a.name,placeholder:s(`asnNewRange`),"aria-label":s(`name`),onChange:e=>o({...a,name:e.target.value})}),(0,W.jsx)(`input`,{className:`field mono`,style:{width:90},value:a.prefix,placeholder:`F`,"aria-label":s(`paperPrefix`),onChange:e=>o({...a,prefix:e.target.value})}),(0,W.jsxs)(`button`,{className:`btn`,disabled:r||!a.name.trim()||!a.prefix.trim(),children:[`+ `,s(`asnAddRange`)]})]})]})}var Ae=[[`auto`,`mAuto`],[`any`,`mAny`],[`all`,`mAll`],[`exact`,`mExact`],[`regex`,`mRegex`],[`none`,`mNone`]];function je({kind:e,item:t,label:n,others:r,onDone:i}){let a=(e,n)=>b(e,t.id,async()=>{await n(),i(),m(`tags`,`docs`)});return(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`select`,{className:`field`,style:{width:170},value:``,"aria-label":`${s(`mergeInto`)} (${n})`,onChange:i=>{let o=r.find(e=>e.id===i.target.value);o&&a(s(`mergedToast`,n,o.name),()=>T.mergeNamed(e,t.id,o.id))},children:[(0,W.jsx)(`option`,{value:``,children:s(`mergeInto`)}),r.map(e=>(0,W.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,W.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${s(`remove`)}: ${n}`,title:s(`remove`),onClick:()=>a(s(`removedToast`,n),()=>T.deleteNamed(e,t.id)),children:`×`})]})}function Me({tag:e,all:t,value:n,onChange:r,disabled:i,label:a}){let o=ne(e,t);return(0,W.jsxs)(`select`,{className:`field parent-select`,style:{width:170},value:n,disabled:i||e?.kind===`status`,onChange:e=>r(e.target.value),"aria-label":a,title:s(`tagParent`),children:[(0,W.jsx)(`option`,{value:``,children:s(`tagParentNone`)}),o.map(e=>(0,W.jsx)(`option`,{value:e.id,children:D(e,t)},e.id)),n&&!o.some(e=>e.id===n)&&(0,W.jsx)(`option`,{value:n,children:t.find(e=>e.id===n)?.name??n})]})}function Ne({tag:e,onSaved:t,all:n,edit:r,depth:i,kids:a,collapsed:o,onToggle:c}){let[l,u]=(0,U.useState)(e),[d,f]=_(),p=JSON.stringify(l)!==JSON.stringify(e);B(p);let h=me(e),g=e.count_tree??e.count??0;return(0,W.jsxs)(`div`,{className:`row list-row tag-row-tree`,style:{paddingInlineStart:i*20},"data-depth":i,children:[a>0?(0,W.jsx)(`button`,{type:`button`,className:`btn ghost sm tree-toggle`,"aria-expanded":!o,"aria-label":`${s(o?`tagExpand`:`tagCollapse`)}: ${h}`,title:s(o?`tagExpand`:`tagCollapse`),onClick:c,children:(0,W.jsx)(`span`,{"aria-hidden":`true`,children:o?`▸`:`▾`})}):(0,W.jsx)(`span`,{className:`tree-toggle`,"aria-hidden":`true`}),(0,W.jsx)(`input`,{type:`color`,value:l.color,disabled:!r,onChange:e=>u({...l,color:e.target.value}),"aria-label":`${s(`colour`)}: ${h}`,className:`swatch`}),(0,W.jsx)(`input`,{className:`field`,style:{width:160},value:l.kind===`status`?h:l.name,onChange:e=>u({...l,name:e.target.value}),"aria-label":s(`name`),disabled:!r||l.kind===`status`}),l.kind!==`status`&&(0,W.jsx)(Me,{tag:e,all:n,value:l.parent_id??``,disabled:!r,label:`${s(`tagParent`)}: ${h}`,onChange:e=>u({...l,parent_id:e||null})}),(0,W.jsx)(`input`,{className:`field`,style:{width:130},value:l.group??``,placeholder:s(`group`),disabled:!r,onChange:e=>u({...l,group:e.target.value}),"aria-label":`${s(`group`)}: ${h}`}),(0,W.jsx)(`select`,{className:`field`,style:{width:170},value:l.matching??`auto`,disabled:!r,onChange:e=>u({...l,matching:e.target.value}),"aria-label":`${s(`matching`)}: ${h}`,children:Ae.map(([e,t])=>(0,W.jsx)(`option`,{value:e,children:s(t)},e))}),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:l.match??``,placeholder:l.matching===`regex`?s(`regexExample`):s(`wordsExample`),onChange:e=>u({...l,match:e.target.value}),"aria-label":`${s(`matchWords`)}: ${h}`,disabled:!r||l.matching===`auto`||l.matching===`none`}),(0,W.jsx)(`span`,{className:`muted small count-col`,title:g===(e.count??0)?void 0:s(`tagCountDirect`,e.count??0),children:s(`count`,g)}),r&&(0,W.jsx)(`button`,{className:`btn`,disabled:!p||d,onClick:()=>f(async()=>{await T.updateTag(l.id,{name:l.name,color:l.color,group:l.group??``,matching:l.matching,match:l.match??``,...l.parent_id===e.parent_id?{}:{parent_id:l.parent_id??``}}),t(),m(`tags`,`docs`)},s(`saved`)),children:s(`save`)}),r&&e.kind!==`status`&&(0,W.jsx)(je,{kind:`tags`,item:e,label:e.name,others:n.filter(t=>t.id!==e.id&&t.kind!==`status`),onDone:t})]})}function Pe({tags:e,edit:t,onSaved:n,hidden:r}){let[i,a]=(0,U.useState)(k),o=e=>a(t=>{let n=new Set(t);return n.has(e)?n.delete(e):n.add(e),A(n),n}),s=re(N(e,r),i);return(0,W.jsx)(W.Fragment,{children:s.map(({tag:r,depth:a,children:s})=>(0,W.jsx)(Ne,{tag:r,all:e,onSaved:n,edit:t,depth:a,kids:s,collapsed:i.has(r.id),onToggle:()=>o(r.id)},r.id+r.name+r.group+r.matching+r.match+r.color+r.count+r.count_tree+r.parent_id))})}function Fe({kind:e,item:t,all:n,onSaved:r,edit:i}){let[a,o]=(0,U.useState)(t),[c,l]=_(),u=JSON.stringify(a)!==JSON.stringify(t);return B(u),(0,W.jsxs)(`div`,{className:`row list-row`,children:[(0,W.jsx)(`input`,{className:`field`,style:{width:220},value:a.name,disabled:!i,onChange:e=>o({...a,name:e.target.value}),"aria-label":s(`name`)}),e===`doc-types`&&(0,W.jsx)(`span`,{className:`mono small muted`,style:{width:110},title:s(`code`),children:a.code}),(0,W.jsx)(`select`,{className:`field`,style:{width:170},value:a.matching,disabled:!i,onChange:e=>o({...a,matching:e.target.value}),"aria-label":`${s(`matching`)}: ${t.name}`,children:Ae.map(([e,t])=>(0,W.jsx)(`option`,{value:e,children:s(t)},e))}),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:a.match??``,placeholder:a.matching===`regex`?s(`regexExample`):s(`wordsExample`),onChange:e=>o({...a,match:e.target.value}),"aria-label":`${s(`matchWords`)}: ${t.name}`,disabled:!i||a.matching===`auto`||a.matching===`none`}),(0,W.jsx)(`span`,{className:`muted small count-col`,children:s(`count`,t.count??0)}),i&&(0,W.jsx)(`button`,{className:`btn`,disabled:!u||c,onClick:()=>l(async()=>{await T.updateNamed(e,a.id,{name:a.name,matching:a.matching,match:a.match??``}),r(),m(`tags`,`docs`)},s(`saved`)),children:s(`save`)}),i&&(0,W.jsx)(je,{kind:e,item:t,label:t.name,others:n.filter(e=>e.id!==t.id),onDone:r})]})}var Ie=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`space_id`,`spaces`],[`text`,`f_text`]];function Le({edit:e}){let[t,n]=(0,U.useState)(null),[r,i]=(0,U.useState)({start:0,count:27,skip:0,range:``}),a=y(async()=>{let[e,t]=await Promise.all([C.get(`/paper`),C.get(`/paper/boxes`)]);return n(e),i(t=>({...t,start:((e.ranges??[]).find(e=>e.id===t.range)??(e.ranges??[]).find(e=>e.default))?.next_number??e.next_asn})),t.items??[]},[]),[o,l]=_(),u=()=>t&&l(async()=>{await C.post(`/paper`,{prefix:t.prefix,digits:t.digits,per_folder:t.per_folder,location:t.location,layout:t.layout,keep_years:t.keep_years,mode:t.mode,box_year:t.box_year,box_type:t.box_type,rules:t.rules.filter(e=>e.box.trim()),fallback:t.fallback}),a.reload()},s(`saved`));return(0,W.jsx)(L,{state:a,children:l=>t?(()=>{let d=(r,i,a=90)=>(0,W.jsxs)(`label`,{className:`f`,children:[i,(0,W.jsx)(`input`,{className:`field`,type:`number`,disabled:!e,style:{width:a},value:Number(t[r]),onChange:e=>n({...t,[r]:Number(e.target.value)})})]});return(0,W.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`paperHint`)}),(0,W.jsx)(`div`,{className:`small`,children:s(`paperNext`,t.next_asn,t.papers)}),(0,W.jsxs)(`fieldset`,{className:`card row plain-fieldset`,disabled:!e,style:{alignItems:`flex-end`},children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperPrefix`),(0,W.jsx)(`input`,{className:`field`,style:{width:90},value:t.prefix,onChange:e=>n({...t,prefix:e.target.value})})]}),d(`digits`,s(`paperDigits`),70),d(`per_folder`,s(`paperPerFolder`)),(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`paperPattern`),(0,W.jsx)(`input`,{className:`field`,value:t.location,onChange:e=>n({...t,location:e.target.value})})]}),d(`keep_years`,s(`paperKeepYears`),70),e&&(0,W.jsx)(`button`,{className:`btn primary`,disabled:o,onClick:u,children:s(`save`)})]}),(0,W.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!e,style:{gap:10},children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:s(`boxMode`)}),[`single`,`year`,`type`,`rules`].map(e=>(0,W.jsx)(`button`,{type:`button`,"aria-pressed":t.mode===e,className:`btn sm ${t.mode===e?`primary`:`ghost`}`,onClick:()=>n({...t,mode:e}),children:s(`box_${e}`)},e))]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`box_${t.mode}_hint`)}),t.mode===`year`&&(0,W.jsxs)(`label`,{className:`f`,children:[s(`boxName`),(0,W.jsx)(`input`,{className:`field`,value:t.box_year,onChange:e=>n({...t,box_year:e.target.value})})]}),t.mode===`type`&&(0,W.jsxs)(`label`,{className:`f`,children:[s(`boxName`),(0,W.jsx)(`input`,{className:`field`,value:t.box_type,onChange:e=>n({...t,box_type:e.target.value})})]}),t.mode===`rules`&&(0,W.jsxs)(W.Fragment,{children:[t.rules.map((e,r)=>{let i=e.conditions[0]??{field:`tag`,op:`has`,value:``},a=(e,a)=>n({...t,rules:t.rules.map((t,n)=>n===r?{...t,...e,conditions:[{...i,...a}]}:t)});return(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`span`,{className:`small muted`,style:{width:40},children:s(`when`)}),(0,W.jsx)(`select`,{className:`field`,style:{width:160},value:i.field,"aria-label":s(`field`),onChange:e=>a({},{field:e.target.value,op:e.target.value===`tag`?`has`:e.target.value===`text`?`contains`:`is`}),children:Ie.map(([e,t])=>(0,W.jsx)(`option`,{value:e,children:s(t)},e))}),(0,W.jsx)(`span`,{className:`small`,children:s(`op_${i.op}`)}),(0,W.jsx)(`input`,{className:`field`,style:{width:180},value:String(i.value??``),onChange:e=>a({},{value:e.target.value}),"aria-label":s(`value`)}),(0,W.jsx)(`span`,{className:`small`,"aria-hidden":`true`,children:`→`}),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:e.box,placeholder:s(`boxExample`),onChange:e=>a({box:e.target.value}),"aria-label":s(`boxName`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm ghost`,"aria-label":s(`remove`),onClick:()=>n({...t,rules:t.rules.filter((e,t)=>t!==r)}),children:`×`})]},r)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`button`,{type:`button`,className:`btn sm ghost`,onClick:()=>n({...t,rules:[...t.rules,{box:``,conditions:[{field:`tag`,op:`has`,value:``}]}]}),children:[`+ `,s(`boxRule`)]}),(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`boxFallback`),(0,W.jsx)(`input`,{className:`field`,value:t.fallback,onChange:e=>n({...t,fallback:e.target.value})})]})]})]}),e&&(0,W.jsx)(`div`,{className:`row`,children:(0,W.jsx)(`button`,{type:`button`,className:`btn primary`,disabled:o,onClick:u,children:s(`save`)})})]}),l.length>0&&(0,W.jsx)(`div`,{className:`acc-grid`,children:l.map(e=>(0,W.jsxs)(c,{className:`card acc`,to:`/documents?place=${encodeURIComponent(e.place)}`,style:{minHeight:0,textDecoration:`none`},children:[(0,W.jsxs)(`b`,{children:[`📦 `,e.place]}),(0,W.jsxs)(`span`,{className:`small muted`,children:[s(`count`,e.papers),` · `,e.first_label??e.first_asn,`–`,e.last_label??e.last_asn]})]},e.place+(e.range_id??``)))}),(0,W.jsx)(ke,{edit:e,ranges:t.ranges??[],onSaved:a.reload}),(0,W.jsxs)(`div`,{className:`card row`,style:{alignItems:`flex-end`},children:[(t.ranges??[]).length>1&&(0,W.jsxs)(`label`,{className:`f`,children:[s(`asnRange`),(0,W.jsx)(`select`,{className:`field`,value:r.range,onChange:e=>{let n=t.ranges.find(t=>t.id===e.target.value);i({...r,range:e.target.value,start:n?.next_number??t.next_asn})},children:t.ranges.map(e=>(0,W.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`paperSheet`),(0,W.jsx)(`select`,{className:`field`,value:t.layout,onChange:e=>n({...t,layout:e.target.value}),children:Object.entries(t.layouts).map(([e,t])=>(0,W.jsx)(`option`,{value:e,children:t},e))})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperFrom`),(0,W.jsx)(`input`,{className:`field`,type:`number`,style:{width:100},value:r.start,onChange:e=>i({...r,start:Number(e.target.value)})})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperCount`),(0,W.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:r.count,onChange:e=>i({...r,count:Number(e.target.value)})})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperSkip`),(0,W.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:r.skip,onChange:e=>i({...r,skip:Number(e.target.value)})})]}),(0,W.jsxs)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:`/api/v1/paper/labels.pdf?start=${r.start}&count=${r.count}&skip=${r.skip}&layout=${t.layout}${r.range?`&range_id=${r.range}`:``}`,children:[`🏷 `,s(`paperPrint`)]})]}),(0,W.jsx)(Re,{ranges:t.ranges??[],next:t.next_asn}),(0,W.jsx)(ze,{})]})})():null})}function Re({ranges:e,next:t}){let[n,r]=(0,U.useState)(()=>q.includes(g())?g():`en`),[i,a]=(0,U.useState)(``),[c,l]=(0,U.useState)(t),[u,d]=(0,U.useState)(10),f=`/api/v1/paper/asn-sheets.pdf?start=${c}&count=${u}&lang=${n}${i?`&range_id=${i}`:``}`;return(0,W.jsxs)(`div`,{className:`card col`,children:[(0,W.jsxs)(`b`,{children:[`📄 `,s(`asnSheetTitle`)]}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`asnSheetHint`)}),(0,W.jsxs)(`div`,{className:`row`,style:{alignItems:`flex-end`},children:[e.length>1&&(0,W.jsxs)(`label`,{className:`f`,children:[s(`asnRange`),(0,W.jsx)(`select`,{className:`field`,value:i,onChange:n=>{let r=e.find(e=>e.id===n.target.value);a(n.target.value),l(r?.next_number??t)},children:e.map(e=>(0,W.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperFrom`),(0,W.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:100},value:c,onChange:e=>l(Number(e.target.value))})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`paperCount`),(0,W.jsx)(`input`,{className:`field`,type:`number`,min:1,max:200,style:{width:90},value:u,onChange:e=>d(Number(e.target.value))})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`language`),(0,W.jsx)(`select`,{className:`field`,style:{width:160},value:n,onChange:e=>r(e.target.value),children:q.map(e=>(0,W.jsx)(`option`,{value:e,children:o(e)},e))})]}),(0,W.jsx)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:f,"data-testid":`asn-sheets`,onClick:()=>setTimeout(()=>l(e=>e+u),0),children:s(`asnSheetPrint`)})]})]})}function ze(){let[e,t]=(0,U.useState)(()=>q.includes(g())?g():`en`);return(0,W.jsxs)(`div`,{className:`card col`,children:[(0,W.jsxs)(`b`,{children:[`✂ `,s(`sepTitle`)]}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`sepHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`select`,{className:`field`,style:{width:160},value:e,onChange:e=>t(e.target.value),"aria-label":s(`language`),children:q.map(e=>(0,W.jsx)(`option`,{value:e,children:o(e)},e))}),(0,W.jsx)(`a`,{className:`btn`,target:`_blank`,rel:`noreferrer`,href:w(e),children:s(`sepPrint`)})]})]})}var q=[`de`,`en`,`fr`,`es`,`it`,`zh`,`ja`];function Be(){let e=v(),t=R(),n=de(t),[r,i]=(0,U.useState)(`tags`),[a,o]=(0,U.useState)({name:``,group:``,parent:``}),c=y(async()=>{let[e,t,n]=await Promise.all([T.tags(),T.correspondents(),T.docTypes()]);return{tags:e.items,corrs:t.items,types:n.items}},[],[`tags`]),[l,u]=_();(0,U.useEffect)(()=>o({name:``,group:``,parent:``}),[r]);let d=()=>a.name.trim()&&u(async()=>{r===`tags`?await T.createTag({name:a.name.trim(),group:a.group||null,parent_id:a.parent||null}):await T.createNamed(r,{name:a.name.trim()}),o({name:``,group:``,parent:``}),c.reload(),m(`tags`)}),f=c.data,p=[[`tags`,`tags`,f?.tags.length??0],[`correspondents`,`correspondents`,f?.corrs.length??0],[`doc-types`,`docTypes`,f?.types.length??0],[`fields`,`cfTitle`,0],[`paper`,`paper`,0]];return(0,W.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`filingHint`)}),!n&&(0,W.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:s(`sharedAdminOnly`)}),(0,W.jsx)(`div`,{className:`row`,role:`tablist`,children:p.map(([e,t,n])=>(0,W.jsxs)(`button`,{role:`tab`,"aria-selected":r===e,className:`btn ${r===e?`primary`:`ghost`}`,onClick:()=>i(e),children:[s(t),` `,e!==`paper`&&e!==`fields`&&(0,W.jsx)(`span`,{className:`small`,children:n})]},e))}),r===`paper`?(0,W.jsx)(Le,{edit:n}):r===`fields`?(0,W.jsx)(De,{edit:n}):(0,W.jsxs)(W.Fragment,{children:[n&&(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),d()},children:[(0,W.jsx)(`input`,{className:`field`,style:{width:260},value:a.name,onChange:e=>o({...a,name:e.target.value}),placeholder:s(r===`tags`?`addTag`:r===`correspondents`?`newCorrespondent`:`newDocType`),"aria-label":s(`name`)}),r===`tags`&&(0,W.jsx)(`input`,{className:`field`,style:{width:160},value:a.group,placeholder:s(`group`),onChange:e=>o({...a,group:e.target.value}),"aria-label":s(`group`)}),r===`tags`&&f&&(0,W.jsx)(Me,{tag:null,all:f.tags,value:a.parent,label:s(`tagParent`),onChange:e=>o({...a,parent:e})}),(0,W.jsx)(`button`,{className:`btn`,disabled:l||!a.name.trim(),children:s(`create`)})]}),(0,W.jsx)(L,{state:c,children:t=>{let i=r===`correspondents`?t.corrs:t.types;return(0,W.jsxs)(`div`,{className:`card col list-card`,children:[r===`tags`&&(0,W.jsx)(`p`,{className:`small muted tag-tree-hint`,children:s(`tagTreeHint`)}),r===`tags`?(0,W.jsx)(Pe,{tags:t.tags,edit:n,onSaved:c.reload,hidden:e}):i.filter(t=>!e.has(t.id)).map(e=>(0,W.jsx)(Fe,{kind:r,item:e,all:i,onSaved:c.reload,edit:n},e.id+e.name+e.matching+e.match+e.count)),(r===`tags`?t.tags:i).length===0&&(0,W.jsx)(`p`,{className:`muted`,children:s(`empty`)})]})}})]})]})}var Ve={tag:`rv3LearnedKindTag`,correspondent:`rv3LearnedKindCorrespondent`,doc_type:`rv3LearnedKindType`},J=e=>e.kind===`doc_type`?fe(e.name,e.name):e.name;function Y({items:e,onForget:t,hidden:n}){let r=e.filter(e=>!n.has(`lv:${e.id}`));return r.length?(0,W.jsx)(`ul`,{className:`plain-list`,children:r.map(e=>(0,W.jsxs)(`li`,{className:`row small`,children:[(0,W.jsxs)(`span`,{className:`grow break`,children:[`„`,e.variant,`“ → `,(0,W.jsx)(`b`,{children:e.name}),` · `,e.count>0?s(`rv3LearnedAssigned`,e.count):s(`rv3LearnedSentBack`,-e.count),` · `,e.sure?s(`rv3LearnedSure`):s(`rv3LearnedCandidate`)]}),(0,W.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${s(`remove`)}: ${e.variant}`,title:s(`remove`),onClick:()=>t(e),children:`×`})]},e.id))}):(0,W.jsx)(`div`,{className:`small muted`,children:s(`rv3LearnedNone`)})}function He({sp:e,reload:t,hidden:n}){let i=(e,n,r)=>b(e,n,async()=>{await r(),m(`docs`),t()}),a=t=>i(s(`rv3LearnedResetToast`,e.name),`lr:${e.space_id}:${t}`,()=>T.resetLearned(e.space_id,t)),o=t=>n.has(`lr:${e.space_id}:${t}`),c=o(`suggestions`)?[]:e.suggestions.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),l=o(`costs`)?[]:e.costs.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),u=e=>r(`obCat_${e.category}`)??e.name;return(0,W.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,W.jsxs)(`h3`,{style:{margin:0},children:[e.name,` `,(0,W.jsx)(`span`,{className:`small muted`,children:s(e.kind===`personal`?`rv3LearnedPersonal`:`rv3LearnedEntity`)})]}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:s(`rv3LearnedSuggestions`)}),c.length>0&&(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>a(`suggestions`),children:s(`rv3LearnedReset`)})]}),c.length===0?(0,W.jsx)(`div`,{className:`small muted`,children:s(`rv3LearnedNone`)}):(0,W.jsx)(`div`,{className:`table-wrap`,children:(0,W.jsxs)(`table`,{className:`small`,children:[(0,W.jsx)(`thead`,{children:(0,W.jsxs)(`tr`,{children:[(0,W.jsx)(`th`,{children:s(`rv3LearnedEntry`)}),(0,W.jsx)(`th`,{children:s(`rv3LearnedWords`)}),(0,W.jsx)(`th`,{children:s(`rv3LearnedCounts`)}),(0,W.jsx)(`th`,{})]})}),(0,W.jsx)(`tbody`,{children:c.map(t=>(0,W.jsxs)(`tr`,{id:t.key,children:[(0,W.jsxs)(`td`,{children:[(0,W.jsx)(`b`,{children:J(t)}),(0,W.jsx)(`div`,{className:`muted`,children:s(Ve[t.kind])})]}),(0,W.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,W.jsxs)(`td`,{children:[s(`rv3LearnedFrom`,t.documents),(0,W.jsx)(`br`,{}),s(`rv3LearnedUsed`,t.used),t.last_used?` · ${pe(t.last_used)}`:``,(0,W.jsx)(`br`,{}),s(`rv3LearnedCorrected`,t.corrected)]}),(0,W.jsx)(`td`,{children:(0,W.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${s(`remove`)}: ${J(t)}`,title:s(`remove`),onClick:()=>i(s(`rv3LearnedForgotToast`,J(t)),`le:${e.space_id}:${t.key}`,()=>T.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:s(`rv3LearnedVariants`)}),e.variants.length>0&&!o(`variants`)&&(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>a(`variants`),children:s(`rv3LearnedReset`)})]}),(0,W.jsx)(Y,{items:o(`variants`)?[]:e.variants,hidden:n,onForget:e=>i(s(`rv3LearnedForgotToast`,e.variant),`lv:${e.id}`,()=>T.forgetVariant(e.id))}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:s(`obLearned`)}),l.length>0&&(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>a(`costs`),children:s(`rv3LearnedReset`)})]}),l.length===0?(0,W.jsx)(`div`,{className:`small muted`,children:s(`rv3LearnedNone`)}):(0,W.jsx)(`div`,{className:`table-wrap`,children:(0,W.jsxs)(`table`,{className:`small`,children:[(0,W.jsx)(`thead`,{children:(0,W.jsxs)(`tr`,{children:[(0,W.jsx)(`th`,{children:s(`obCategory`)}),(0,W.jsx)(`th`,{children:s(`rv3LearnedWords`)}),(0,W.jsx)(`th`,{children:s(`rv3LearnedCounts`)}),(0,W.jsx)(`th`,{})]})}),(0,W.jsx)(`tbody`,{children:l.map(t=>(0,W.jsxs)(`tr`,{id:t.key,children:[(0,W.jsxs)(`td`,{children:[(0,W.jsx)(`b`,{children:u(t)}),(0,W.jsx)(`div`,{className:`muted`,children:he(t.kind,t.kind_name)})]}),(0,W.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,W.jsxs)(`td`,{children:[s(`obLearnedFrom`,t.documents),(0,W.jsx)(`br`,{}),s(`rv3LearnedCorrected`,t.corrected)]}),(0,W.jsx)(`td`,{children:(0,W.jsx)(`button`,{className:`btn sm ghost danger`,"aria-label":`${s(`remove`)}: ${u(t)}`,title:s(`remove`),onClick:()=>i(s(`rv3LearnedForgotToast`,u(t)),`le:${e.space_id}:${t.key}`,()=>T.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})})]})}function Ue(){let e=y(()=>T.learned(),[],[`docs`]),t=v(),{hash:n}=d();return(0,U.useEffect)(()=>{n&&e.data&&document.getElementById(decodeURIComponent(n.slice(1)))?.scrollIntoView({block:`center`})},[n,e.data]),(0,W.jsxs)(`section`,{className:`col`,style:{gap:14,maxWidth:980},children:[(0,W.jsx)(`div`,{className:`small muted`,children:s(`rv3LearnedHint`)}),(0,W.jsx)(L,{state:e,children:n=>(0,W.jsxs)(W.Fragment,{children:[n.spaces.map(n=>(0,W.jsx)(He,{sp:n,reload:e.reload,hidden:t},n.space_id)),n.all_variants&&(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,W.jsx)(`b`,{children:s(`rv3LearnedAllVariants`)}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`rv3LearnedAllVariantsHint`)}),(0,W.jsx)(Y,{items:n.all_variants,hidden:t,onForget:t=>b(s(`rv3LearnedForgotToast`,t.variant),`lv:${t.id}`,async()=>{await T.forgetVariant(t.id),e.reload()})})]}),(0,W.jsxs)(`div`,{className:`card col small`,style:{gap:4},children:[(0,W.jsx)(`b`,{children:s(`rv3LearnedRules`)}),(0,W.jsxs)(`span`,{className:`muted`,children:[s(`rv3LearnedRulesHint`),` `,(0,W.jsx)(c,{to:`/settings/filing`,children:s(`filing`)})]})]})]})})]})}function We(){let e=y(()=>M.connection(),[]);return(0,W.jsx)(L,{state:e,children:t=>(0,W.jsx)(Ge,{c:t,onSaved:t=>{e.setData(t),O()}},`${t.base_url??``}${t.hook}`)})}function Ge({c:e,onSaved:t}){let[i,a]=(0,U.useState)({base_url:e.base_url??``,token:``,project:e.default_project_id??``,docs_url:e.docs_url_fixed?``:e.docs_url??location.origin,done_tag:!!e.done_tag,hook_secret:``}),[o,c]=(0,U.useState)(null),[l,u]=_();(0,U.useEffect)(()=>{e.connected&&M.check().then(c).catch(()=>void 0)},[e.connected]);let d=t=>o?.projects.find(e=>e.id===t)?.name??(t===e.default_project_id?e.default_project_name:null)??null,f=()=>u(async()=>{t(await M.connect({base_url:e.base_url_fixed?``:i.base_url.trim(),token:i.token.trim()||void 0,default_project_id:i.project||null,default_project_name:i.project?d(i.project):null,docs_url:e.docs_url_fixed?void 0:i.docs_url.trim()||null,done_tag:i.done_tag,hook_secret:i.hook_secret.trim()||void 0}))},s(`saved`)),p=()=>u(async()=>c(await M.check())),m=async()=>{await P(s(`otDisconnectAsk`),{text:s(`otDisconnectHint`),ok:s(`otDisconnect`),danger:!0})&&await u(async()=>{await M.disconnect(),t({connected:!1,hook:`off`})},s(`otDisconnected`))},h=e=>{navigator.clipboard?.writeText(e).then(()=>S(s(`copied`))).catch(()=>void 0)},g=o?.projects??(e.default_project_id?[{id:e.default_project_id,name:e.default_project_name}]:[]);return(0,W.jsxs)(`section`,{className:`col`,style:{gap:14,maxWidth:820},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`otIntro`)}),(0,W.jsxs)(`form`,{className:`card col`,style:{gap:10},onSubmit:e=>{e.preventDefault(),f()},children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`otAddress`),e.base_url_fixed?(0,W.jsx)(`input`,{className:`field`,value:e.base_url??``,readOnly:!0,"aria-describedby":`ot-address-fixed`}):(0,W.jsx)(`input`,{className:`field`,type:`url`,required:!0,placeholder:`https://todo.example.com`,value:i.base_url,onChange:e=>a({...i,base_url:e.target.value}),autoComplete:`off`})]}),e.base_url_fixed&&(0,W.jsx)(`div`,{id:`ot-address-fixed`,className:`small muted`,children:s(`otAddressFixed`)}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`otToken`),(0,W.jsx)(`input`,{className:`field mono`,type:`password`,autoComplete:`new-password`,value:i.token,required:!e.connected,placeholder:e.connected?s(`otTokenKeep`):`ot_…`,onChange:e=>a({...i,token:e.target.value})})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`otTokenHint`)}),e.connected&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`otDefaultProject`),(0,W.jsxs)(`select`,{className:`field`,value:i.project,onChange:e=>a({...i,project:e.target.value}),children:[(0,W.jsx)(`option`,{value:``,children:s(`otInbox`)}),g.map(e=>(0,W.jsx)(`option`,{value:e.id,children:e.name??`${s(`otEncryptedTitle`)} ${e.id.slice(0,8)}`},e.id))]})]}),(0,W.jsxs)(`label`,{className:`row small`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:i.done_tag,onChange:e=>a({...i,done_tag:e.target.checked})}),s(`otDoneTag`)]})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`otDocsUrl`),e.docs_url_fixed?(0,W.jsx)(`input`,{className:`field`,value:e.docs_url??``,readOnly:!0,"aria-describedby":`ot-docs-fixed`}):(0,W.jsx)(`input`,{className:`field`,type:`url`,value:i.docs_url,onChange:e=>a({...i,docs_url:e.target.value})})]}),e.docs_url_fixed&&(0,W.jsx)(`div`,{id:`ot-docs-fixed`,className:`small muted`,children:s(`otDocsUrlFixed`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`button`,{className:`btn primary`,disabled:l,children:e.connected?s(`save`):s(`otConnect`)}),e.connected&&(0,W.jsx)(`button`,{type:`button`,className:`btn`,disabled:l,onClick:()=>void p(),children:s(`otCheck`)}),(0,W.jsx)(`div`,{className:`grow`}),e.connected&&(0,W.jsx)(`button`,{type:`button`,className:`btn danger`,disabled:l,onClick:()=>void m(),children:s(`otDisconnect`)})]}),e.connected&&(0,W.jsxs)(`div`,{className:`small`,role:`status`,children:[s(`otCheckOk`,(o?.account??e.account)||`–`,(o?.server_version??e.server_version)||`–`),e.checked_at&&(0,W.jsxs)(`span`,{className:`muted`,children:[` · `,n(e.checked_at)]})]}),(o?.encrypted??e.encrypted)&&(0,W.jsx)(`div`,{className:`small warn-text`,role:`note`,children:s(`otEncrypted`)}),e.last_error&&(0,W.jsx)(`div`,{className:`small warn-text`,role:`alert`,children:e.last_error})]}),e.connected&&(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,W.jsx)(`b`,{children:s(`otHook`)}),(0,W.jsxs)(`div`,{className:`small`,children:[s(e.hook===`auto`?`otHookAuto`:e.hook===`manual`?`otHookManual`:`otHookOff`),e.hook_seen_at&&(0,W.jsxs)(`span`,{className:`muted`,children:[` · `,s(`otHookSeen`,n(e.hook_seen_at))]})]}),e.hook_note&&(0,W.jsx)(`div`,{className:`small warn-text`,role:`note`,children:r(`otHookNote_${e.hook_note}`)??r(`errCode_${e.hook_note}`)??e.hook_note}),e.hook!==`auto`&&e.hook_url&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsx)(`div`,{className:`small muted`,children:s(`otHookManualHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`input`,{className:`field mono grow`,readOnly:!0,value:e.hook_url,"aria-label":s(`otHookUrl`),onFocus:e=>e.target.select()}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>h(e.hook_url),children:s(`copy`)})]}),(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),f()},children:[(0,W.jsx)(`input`,{className:`field mono grow`,type:`password`,autoComplete:`off`,placeholder:`whsec_…`,"aria-label":s(`otHookSecret`),value:i.hook_secret,onChange:e=>a({...i,hook_secret:e.target.value})}),(0,W.jsx)(`button`,{className:`btn sm`,disabled:l||!i.hook_secret.trim(),children:s(`save`)})]})]})]})]})}var Ke=[[`mail`,`address`,`address`],[`telegram`,`chat_id`,`chatId`],[`whatsapp`,`phone`,`phone`],[`ntfy`,`url`,`url`],[`webhook`,`url`,`url`]],qe=[`telegram`,`whatsapp`,`ntfy`,`webhook`];function Je(e){let t=atob(e.replace(/-/g,`+`).replace(/_/g,`/`)+`=`.repeat((4-e.length%4)%4));return Uint8Array.from(t,e=>e.charCodeAt(0))}async function Ye(e){if(!(`serviceWorker`in navigator)||!(`PushManager`in window))throw Error(s(`pushNeedsHttps`));if(await Notification.requestPermission()!==`granted`)throw Error(s(`pushDenied`));let t=await navigator.serviceWorker.ready,n=await t.pushManager.getSubscription()??await t.pushManager.subscribe({userVisibleOnly:!0,applicationServerKey:Je(e).slice().buffer});await T.saveChannel({kind:`push`,name:navigator.userAgent.includes(`Mobile`)?s(`devicePhone`):s(`deviceBrowser`),config:{subscription:n.toJSON()}})}function Xe(){let e=y(()=>T.channels(),[]),[t]=(0,U.useState)(()=>Date.now()),r=v(),[i,a]=(0,U.useState)({kind:`mail`,value:``}),[o,c]=_(),l=Ke.find(e=>e[0]===i.kind),u=(t,n=s(`saved`))=>c(async()=>{await t(),e.reload()},n);return(0,W.jsx)(L,{state:e,children:({items:d,calendar_url:f,calendar_expires:p,vapid_public_key:m,available:h})=>{let g=f.replace(/^https?:/,`webcal:`),_=d.filter(e=>!r.has(e.id));return(0,W.jsxs)(`div`,{className:`col`,style:{gap:18},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`channelsHint`)}),(0,W.jsxs)(`div`,{className:`card col`,children:[_.length===0&&(0,W.jsx)(`p`,{className:`muted`,style:{margin:0},children:s(`empty`)}),_.map(t=>(0,W.jsxs)(`div`,{className:`row list-row`,children:[(0,W.jsx)(`b`,{style:{width:150},children:s(`ch_${t.kind}`)}),(0,W.jsxs)(`span`,{className:`grow small muted mono ellipsis`,children:[t.name,` `,String(t.config.address??t.config.chat_id??t.config.phone??t.config.url??t.config.endpoint_host??``)]}),!h.includes(t.kind)&&(0,W.jsx)(`span`,{className:`chip warn small`,children:s(`notAvailable`)}),t.external&&(0,W.jsxs)(`label`,{className:`row small`,title:s(`externalHint`),children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:t.minimal,disabled:o,onChange:()=>u(()=>T.saveChannel({...t,config:{},minimal:!t.minimal}))}),s(`minimal`)]}),(0,W.jsxs)(`label`,{className:`row small`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:t.enabled,disabled:o,onChange:()=>u(()=>T.saveChannel({...t,config:{},enabled:!t.enabled}))}),s(`on`)]}),(0,W.jsx)(`button`,{className:`btn`,disabled:o,onClick:()=>c(async()=>{let e=await T.testChannel(t.id);S(e.notes.join(`; `)||s(`test`))}),children:s(`test`)}),(0,W.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${s(`remove`)}: ${t.name}`,title:s(`remove`),onClick:()=>b(s(`removedToast`,t.name),t.id,async()=>{await T.deleteChannel(t.id),e.reload()}),children:`×`})]},t.id)),(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i.value.trim()&&u(async()=>{await T.saveChannel({kind:i.kind,name:i.value.trim(),config:{[l[1]]:i.value.trim()}}),a({...i,value:``})})},children:[(0,W.jsx)(`select`,{className:`field`,style:{width:150},value:i.kind,onChange:e=>a({kind:e.target.value,value:``}),"aria-label":s(`channelKind`),children:Ke.map(([e])=>(0,W.jsxs)(`option`,{value:e,children:[s(`ch_${e}`),h.includes(e)?``:` (${s(`notAvailable`)})`]},e))}),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:200},value:i.value,onChange:e=>a({...i,value:e.target.value}),placeholder:s(l[2]),"aria-label":s(l[2]),type:i.kind===`mail`?`email`:i.kind===`whatsapp`?`tel`:`text`}),(0,W.jsx)(`button`,{className:`btn`,disabled:o||!i.value.trim(),children:s(`addChannel`)})]}),qe.includes(i.kind)&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`externalHint`)}),(0,W.jsx)(`div`,{className:`row`,children:(0,W.jsxs)(`button`,{className:`btn primary`,disabled:o,onClick:()=>u(()=>Ye(m)),children:[`🔔 `,s(`enablePush`)]})})]}),(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsx)(`h2`,{children:s(`calendar`)}),(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`calendarHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:f,"aria-label":s(`calendar`),onFocus:e=>e.target.select()}),(0,W.jsx)(`button`,{className:`btn`,onClick:async()=>{try{await navigator.clipboard.writeText(f),S(s(`copied`))}catch{}},children:s(`copy`)}),(0,W.jsxs)(`a`,{className:`btn primary`,href:g,children:[`📅 `,s(`calendar`)]})]}),(0,W.jsxs)(`div`,{className:`row small`,children:[p&&(new Date(`${p}T12:00:00`).getTime()-t<24192e5?(0,W.jsx)(`span`,{className:`warn-text grow`,role:`note`,children:s(`rvCalendarSoon`,n(p))}):(0,W.jsx)(`span`,{className:`muted grow`,children:s(`calendarExpires`,n(p))})),(0,W.jsx)(`button`,{className:`btn sm ghost`,disabled:o,onClick:async()=>{await P(s(`calendarRenew`),{text:s(`calendarRenewHint`),ok:s(`calendarRenew`)})&&u(()=>T.renewCalendar())},children:s(`calendarRenew`)})]})]})]})}})}var Ze={ssl:993,starttls:143,none:143},Qe=e=>e instanceof f&&e.code===`password_required`,$e={name:``,host:``,port:``,security:`ssl`,username:``,password:``,folder:`INBOX`,only_keyword:``,interval_min:15,read_only:!0,sync_tags:!0,store_mail:!1,mark_filed:!0,filed_keyword:`DocsFiled`,enabled:!1},et={name:``,kind:`folder`,path:`/consume`,username:``,password:``,recursive:!0,subfolder_tags:!0,tags:``,after:`move`,interval_min:5,enabled:!1,shared_inbox:!1,separator_sheets:!1,drop_blank_pages:!1,client_id:``,tenant:``},tt={folder:`/consume`,webdav:`https://cloud.example.org/remote.php/dav/files/me/Scans/`,m365:``};function nt({init:e,onSaved:t,onCancel:n}){let[r,i]=(0,U.useState)(e?{...e,password:``,only_keyword:e.only_keyword??``,port:e.port??``,security:e.security||`ssl`}:{...$e}),[a]=(0,U.useState)(r);B(V(r,a));let[o,c]=_(),[l,u]=(0,U.useState)(!1),d=String(r.security||`ssl`),f=(e,t,n=`text`,a)=>(0,W.jsxs)(`label`,{className:`f`,children:[t,(0,W.jsx)(`input`,{className:`field`,type:n,value:String(r[e]??``),placeholder:a,onChange:t=>i({...r,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),p=(e,t)=>(0,W.jsxs)(`label`,{className:`check`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:!!r[e],onChange:t=>i({...r,[e]:t.target.checked})}),t]});return(0,W.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),c(async()=>{try{await T.saveMailbox({...r,port:r.port?Number(r.port):null,security:d,password:r.password||null,only_keyword:r.only_keyword||null})}catch(e){throw Qe(e)?(u(!0),Error(s(`passwordRequired`))):e}t()},s(`saved`))},children:[(0,W.jsxs)(`div`,{className:`kv`,children:[f(`name`,s(`name`)),f(`host`,s(`host`),`text`,s(`hostExample`)),(0,W.jsxs)(`label`,{className:`f`,children:[s(`security`),(0,W.jsxs)(`select`,{className:`field`,value:d,onChange:e=>i({...r,security:e.target.value}),children:[(0,W.jsx)(`option`,{value:`ssl`,children:s(`secSsl`)}),(0,W.jsx)(`option`,{value:`starttls`,children:s(`secStarttls`)}),(0,W.jsx)(`option`,{value:`none`,children:s(`secNone`)})]})]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`port`),(0,W.jsx)(`input`,{className:`field`,type:`number`,min:1,max:65535,value:String(r.port??``),placeholder:String(Ze[d]),onChange:e=>i({...r,port:e.target.value})})]}),f(`username`,s(`user`)),f(`password`,s(`password`),`password`,e?s(`passwordKeep`):``),f(`folder`,s(`folder`),`text`,s(`folderExample`)),f(`only_keyword`,s(`onlyKeyword`),`text`,`Docs`),f(`interval_min`,s(`interval`),`number`),f(`filed_keyword`,s(`filedKeyword`))]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`folderHint`)}),d===`none`&&(0,W.jsx)(`div`,{className:`small warnbox`,children:s(`secNoneHint`)}),l&&!r.password&&(0,W.jsx)(`div`,{className:`small warn`,role:`alert`,children:s(`passwordRequired`)}),(0,W.jsxs)(`div`,{className:`row`,children:[p(`read_only`,s(`readOnly`)),p(`mark_filed`,s(`markFiled`)),p(`sync_tags`,s(`syncTags`)),p(`store_mail`,s(`storeMail`)),p(`enabled`,s(`enabled`))]}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`button`,{className:`btn primary`,disabled:o,children:s(`save`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:n,children:s(`cancel`)})]})]})}function rt({init:e,defaults:t,onSaved:n,onCancel:r}){let[i,a]=(0,U.useState)(e?{...e,password:``,tags:e.tags.join(`, `),client_id:e.m365?.client_id??``,tenant:e.m365?.tenant??``}:{...et,client_id:t?.client_id??``,tenant:t?.tenant??`common`}),o=i.kind===`m365`,[c]=(0,U.useState)(i);B(V(i,c));let[l,u]=_(),[d,f]=(0,U.useState)(!1),p=(e,t,n=`text`,r)=>(0,W.jsxs)(`label`,{className:`f`,children:[t,(0,W.jsx)(`input`,{className:`field`,type:n,value:String(i[e]??``),placeholder:r,onChange:t=>a({...i,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),m=(e,t)=>(0,W.jsxs)(`label`,{className:`check`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:!!i[e],onChange:t=>a({...i,[e]:t.target.checked})}),t]});return(0,W.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),u(async()=>{let e={...i};delete e.m365;try{await T.saveSource({...e,password:i.password||null,tags:String(i.tags??``).split(`,`).map(e=>e.trim()).filter(Boolean),client_id:o?i.client_id:null,tenant:o?i.tenant:null})}catch(e){throw Qe(e)?(f(!0),Error(s(`passwordRequired`))):e}n()},s(`saved`))},children:[(0,W.jsxs)(`div`,{className:`kv`,children:[p(`name`,s(`name`)),(0,W.jsxs)(`label`,{className:`f`,children:[s(`kind`),(0,W.jsxs)(`select`,{className:`field`,value:String(i.kind),disabled:!!e,onChange:e=>a({...i,kind:e.target.value,path:tt[e.target.value]??``}),children:[(0,W.jsx)(`option`,{value:`folder`,children:s(`kindFolder`)}),(0,W.jsx)(`option`,{value:`webdav`,children:s(`kindWebdav`)}),(0,W.jsx)(`option`,{value:`m365`,children:s(`m365KindLong`)})]})]}),!o&&p(`path`,i.kind===`webdav`?s(`url`):s(`path`)),o&&p(`client_id`,s(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),o&&p(`tenant`,s(`m365Tenant`),`text`,`common`),p(`tags`,s(`tags`),`text`,s(`sourceTagsExample`)),i.kind===`webdav`&&p(`username`,s(`user`)),i.kind===`webdav`&&p(`password`,s(`password`),`password`,e?s(`passwordKeep`):``),(0,W.jsxs)(`label`,{className:`f`,children:[s(`afterImport`),(0,W.jsxs)(`select`,{className:`field`,value:String(i.after),onChange:e=>a({...i,after:e.target.value}),children:[(0,W.jsx)(`option`,{value:`move`,children:s(`afterMove`)}),(0,W.jsx)(`option`,{value:`delete`,children:s(`afterDelete`)}),(0,W.jsx)(`option`,{value:`keep`,children:s(`afterKeep`)})]})]}),p(`interval_min`,s(`interval`),`number`)]}),d&&!i.password&&(0,W.jsx)(`div`,{className:`small warn`,role:`alert`,children:s(`passwordRequired`)}),o&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`m365FormHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[m(`recursive`,s(`recursive`)),m(`subfolder_tags`,s(`subfolderTags`)),m(`shared_inbox`,s(`grpSourceShared`)),m(`separator_sheets`,s(`sepSource`)),m(`drop_blank_pages`,s(`blankSource`)),m(`enabled`,s(`enabled`))]}),!!i.shared_inbox&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`grpSourceSharedHint`)}),!!i.drop_blank_pages&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`blankSourceHint`)}),!!i.separator_sheets&&(0,W.jsxs)(`div`,{className:`small muted`,children:[s(`sepSourceHint`),` `,(0,W.jsx)(`a`,{href:w(g()),target:`_blank`,rel:`noreferrer`,children:s(`sepPrint`)})]}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`button`,{className:`btn primary`,disabled:l,children:s(`save`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:r,children:s(`cancel`)})]})]})}function it({src:e,onChange:t}){let[n,r]=(0,U.useState)(null),[i,a]=_(),o=e.m365;return o?(0,W.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,W.jsxs)(`div`,{className:`row small`,children:[(0,W.jsxs)(`span`,{className:`grow`,children:[o.signed_in?s(`m365SignedInAs`,o.account||`?`):s(`m365NotSignedIn`),o.signed_in&&!o.writes&&e.after!==`keep`?` · ${s(`m365NeedsWrite`)}`:``]}),!o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm primary`,onClick:()=>r(`signin`),children:s(`m365SignIn`)}),o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm`,onClick:()=>r(n===`pick`?null:`pick`),children:s(`m365ChooseFolder`)}),o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>a(async()=>{await T.m365SignOut(e.id),t()},s(`m365SignedOut`)),children:s(`m365SignOut`)})]}),n===`signin`&&(0,W.jsx)(at,{base:`sources`,id:e.id,onDone:()=>{r(null),t()},onCancel:()=>r(null)}),n===`pick`&&(0,W.jsx)(ot,{src:e,onDone:()=>{r(null),t()}})]}):null}function at({base:e,id:t,onDone:n,onCancel:r}){let[i,a]=(0,U.useState)(null),[o,c]=(0,U.useState)(`start`),[l,u]=(0,U.useState)(null),d=(0,U.useRef)(void 0),f=(0,U.useRef)(n);return(0,U.useEffect)(()=>{f.current=n}),(0,U.useEffect)(()=>{let n=!0,r=i=>{d.current=window.setTimeout(async()=>{try{let a=await C.post(`/${e}/${t}/m365/poll`);if(!n)return;a.status===`pending`?r(i):a.status===`done`?(S(s(`m365SignedInAs`,(a.source??a.mailbox)?.m365?.account||``)),f.current()):c(a.status)}catch(e){n&&u(e)}},i*1e3)};return C.post(`/${e}/${t}/m365/signin`).then(e=>{n&&(a(e),c(`waiting`),r(Math.max(2,e.interval)))}).catch(e=>{n&&u(e)}),()=>{n=!1,window.clearTimeout(d.current)}},[e,t]),l?(0,W.jsx)(I,{error:l}):(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},role:`status`,children:[!i&&(0,W.jsx)(`span`,{className:`muted`,children:s(`loading`)}),i&&o===`waiting`&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsx)(`span`,{children:s(`m365SignInSteps`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`a`,{className:`btn sm`,href:i.verification_uri,target:`_blank`,rel:`noreferrer`,children:i.verification_uri}),(0,W.jsx)(`code`,{className:`mono`,style:{fontSize:`1.3em`,letterSpacing:`0.1em`},children:i.user_code}),(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:async()=>{try{await navigator.clipboard.writeText(i.user_code),S(s(`copied`))}catch{}},children:s(`copy`)})]}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`m365SignInWaiting`)})]}),o===`declined`&&(0,W.jsx)(`span`,{className:`warn-text`,children:s(`m365SignInDeclined`)}),o===`expired`&&(0,W.jsx)(`span`,{className:`warn-text`,children:s(`m365SignInExpired`)}),(0,W.jsx)(`div`,{className:`row`,children:(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:r,children:s(`cancel`)})})]})}function ot({src:e,onDone:t}){let[n,r]=(0,U.useState)(null),[i,a]=(0,U.useState)(``),[o,c]=_(),l=t=>c(async()=>r(await T.m365Browse(e.id,t)));(0,U.useEffect)(()=>{l(e.m365?.drive_id?{drive_id:e.m365.drive_id,item_id:e.m365.item_id}:{})},[e.id]);let u=n?.drive_id&&n.item_id;return(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i.trim()&&l({url:i.trim()})},children:[(0,W.jsx)(`input`,{className:`field grow`,value:i,placeholder:`https://contoso.sharepoint.com/sites/Office/Shared Documents/Scans`,"aria-label":s(`m365Address`),onChange:e=>a(e.target.value)}),(0,W.jsx)(`button`,{className:`btn sm`,disabled:o||!i.trim(),children:s(`m365Open`)})]}),n&&!n.drive_id&&(0,W.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,W.jsx)(`b`,{className:`small`,children:s(`m365Drives`)}),n.drives.map(e=>(0,W.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:o,onClick:()=>l({drive_id:e.id}),children:[e.name,e.owner?` · ${e.owner}`:``,` `,(0,W.jsx)(`span`,{className:`muted small`,children:e.kind})]},e.id)),n.drives.length===0&&(0,W.jsx)(`span`,{className:`muted small`,children:s(`m365NoDrives`)})]}),u&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`div`,{className:`row small`,children:[(0,W.jsx)(`b`,{className:`grow break`,children:n.path}),(0,W.jsxs)(`button`,{className:`btn sm ghost`,disabled:o,onClick:()=>l(n.parent_id?{drive_id:n.drive_id,item_id:n.parent_id}:{}),children:[`↑ `,s(`m365Up`)]}),(0,W.jsx)(`button`,{className:`btn sm primary`,disabled:o,onClick:()=>c(async()=>{await T.m365Folder(e.id,n.drive_id,n.item_id),t()},s(`saved`)),children:s(`m365UseFolder`)})]}),(0,W.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n.folders.map(e=>(0,W.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:o,onClick:()=>l({drive_id:n.drive_id,item_id:e.id}),children:[`📁 `,e.name]},e.id)),n.folders.length===0&&(0,W.jsx)(`span`,{className:`muted small`,children:s(`m365NoFolders`)})]})]})]})}var st=e=>Object.entries(e).map(([e,t])=>`${e} = ${t}`).join(`
`),ct=e=>Object.fromEntries(e.split(`
`).map(e=>e.split(`=`)).filter(e=>e[0]?.trim()).map(e=>[e[0].trim(),(e[1]??``).trim()]));function lt({init:e,defaults:t,onSaved:n,onCancel:r}){let i=e?.m365,[a,o]=(0,U.useState)({name:e?.name??`Outlook`,client_id:i?.client_id??t?.client_id??``,tenant:i?.tenant??t?.tenant??`common`,after:i?.after??`keep`,move_to:i?.move_to??`Docs-abgelegt`,category:i?.category??`Docs`,only_category:i?.only_category??``,categories:st(i?.categories??{}),sync_tags:e?.sync_tags??!0,store_mail:e?.store_mail??!1,interval_min:e?.interval_min??15,enabled:e?.enabled??!1}),[c]=(0,U.useState)(a);B(V(a,c));let[l,u]=_(),d=(e,t,n=`text`,r)=>(0,W.jsxs)(`label`,{className:`f`,children:[t,(0,W.jsx)(`input`,{className:`field`,type:n,value:String(a[e]??``),placeholder:r,onChange:t=>o({...a,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),f=(e,t)=>(0,W.jsxs)(`label`,{className:`check`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:!!a[e],onChange:t=>o({...a,[e]:t.target.checked})}),t]});return(0,W.jsxs)(`form`,{className:`card col`,onSubmit:t=>{t.preventDefault(),u(async()=>{await T.saveM365Mailbox({...a,id:e?.id??null,only_category:String(a.only_category||``)||null,categories:ct(String(a.categories??``))}),n()},s(`saved`))},children:[(0,W.jsxs)(`div`,{className:`kv`,children:[d(`name`,s(`name`)),d(`client_id`,s(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),d(`tenant`,s(`m365Tenant`),`text`,`common`),(0,W.jsxs)(`label`,{className:`f`,children:[s(`m365MailAfter`),(0,W.jsxs)(`select`,{className:`field`,value:String(a.after),onChange:e=>o({...a,after:e.target.value}),children:[(0,W.jsx)(`option`,{value:`keep`,children:s(`m365MailAfterKeep`)}),(0,W.jsx)(`option`,{value:`move`,children:s(`m365MailAfterMove`)}),(0,W.jsx)(`option`,{value:`read`,children:s(`m365MailAfterRead`)}),(0,W.jsx)(`option`,{value:`category`,children:s(`m365MailAfterCategory`)})]})]}),a.after===`move`&&d(`move_to`,s(`m365MailMoveTo`)),a.after===`category`&&d(`category`,s(`m365MailCategory`)),d(`only_category`,s(`m365MailOnlyCategory`),`text`,`Docs`),d(`interval_min`,s(`interval`),`number`)]}),(0,W.jsxs)(`label`,{className:`f`,children:[s(`m365MailCategories`),(0,W.jsx)(`textarea`,{className:`field`,rows:3,value:String(a.categories??``),placeholder:`Rechnung = Rechnung
Privat =`,onChange:e=>o({...a,categories:e.target.value})})]}),!!i?.seen_categories?.length&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`m365MailSeen`,i.seen_categories.join(`, `))}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`m365MailFormHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[f(`sync_tags`,s(`m365MailSyncTags`)),f(`store_mail`,s(`storeMail`)),f(`enabled`,s(`enabled`))]}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`button`,{className:`btn primary`,disabled:l,children:s(`save`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:r,children:s(`cancel`)})]})]})}function ut({box:e,onChange:t}){let[n,r]=(0,U.useState)(null),[i,a]=_(),o=e.m365;return o?(0,W.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,W.jsxs)(`div`,{className:`row small`,children:[(0,W.jsx)(`span`,{className:`grow`,children:o.signed_in?s(`m365SignedInAs`,o.account||`?`):s(`m365NotSignedIn`)}),!o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm primary`,onClick:()=>r(`signin`),children:s(`m365SignIn`)}),o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm`,onClick:()=>r(n===`pick`?null:`pick`),children:s(`m365ChooseFolder`)}),o.signed_in&&(0,W.jsx)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>a(async()=>{await T.m365MailSignOut(e.id),t()},s(`m365SignedOut`)),children:s(`m365SignOut`)})]}),n===`signin`&&(0,W.jsx)(at,{base:`mailboxes`,id:e.id,onDone:()=>{r(null),t()},onCancel:()=>r(null)}),n===`pick`&&(0,W.jsx)(dt,{box:e,onDone:()=>{r(null),t()}})]}):null}function dt({box:e,onDone:t}){let[n,r]=(0,U.useState)(null),[i,a]=_(),o=t=>a(async()=>r(await T.m365MailFolders(e.id,t)));return(0,U.useEffect)(()=>{o(e.m365?.folder_id)},[e.id]),(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[n?.folder_id&&(0,W.jsxs)(`div`,{className:`row small`,children:[(0,W.jsx)(`b`,{className:`grow break`,children:n.path}),(0,W.jsxs)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>o(n.parent_id),children:[`↑ `,s(`m365Up`)]}),(0,W.jsx)(`button`,{className:`btn sm primary`,disabled:i,onClick:()=>a(async()=>{await T.m365MailFolder(e.id,n.folder_id),t()},s(`saved`)),children:s(`m365UseFolder`)})]}),n&&!n.folder_id&&(0,W.jsx)(`b`,{className:`small`,children:s(`m365MailFolders`)}),(0,W.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n?.folders.map(e=>(0,W.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:i,onClick:()=>o(e.id),children:[`✉ `,e.name,e.total==null?null:(0,W.jsxs)(`span`,{className:`muted small`,children:[` · `,e.total]})]},e.id)),n&&n.folders.length===0&&(0,W.jsx)(`span`,{className:`muted small`,children:s(`m365NoFolders`)})]})]})}var ft=`@echo off\r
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
`,pt=`#!/bin/sh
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
`,mt={bat:`docs-send.bat`,sh:`docs-send.sh`};function ht(e,t,n=e===`bat`?ft:pt){if(!/^https?:\/\/[^\s"'`\\]+$/.test(t))throw Error(`Not a link for the folder script: ${t}`);let r=n.replace(/\r\n/g,`
`),[i,a]=e===`bat`?[/^set "DOCS_URL="$/m,()=>`set "DOCS_URL=${t.replace(/%/g,`%%`)}"`]:[/^DOCS_URL=""$/m,()=>`DOCS_URL='${t}'`];if(!i.test(r))throw Error(`The folder script has no DOCS_URL line.`);let o=r.replace(i,a);return e===`bat`?o.replace(/\n/g,`\r
`):o}function gt(e,t){let n=e===`bat`?`application/x-bat`:`application/x-sh`;l(new Blob([ht(e,t)],{type:n}),mt[e])}var X=e=>e.split(/[,;\s]+/).map(e=>e.trim()).filter(Boolean);function _t({link:e}){let t=t=>{try{gt(t,e)}catch(e){p(e)}};return(0,W.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`small grow`,children:s(`sendScript`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`bat`),children:s(`sendScriptWindows`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`sh`),children:s(`sendScriptUnix`)})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`sendScriptHint`)})]})}function vt(){let[e,t]=(0,U.useState)(null),[n,r]=(0,U.useState)(``),[i,a]=(0,U.useState)(null),[o,c]=(0,U.useState)(``),l=!!R()?.is_admin,u=y(async()=>{let[e,n,r,i]=await Promise.all([C.get(`/intake-link`),C.get(`/inbox`),C.get(`/me`),l?T.users().then(e=>e.items):Promise.resolve([])]);return t(n),c((n.shared_addresses??[]).join(`, `)),{link:e,me:r,users:i}},[l]),[d,f]=(0,U.useState)(``),[m,h]=(0,U.useState)(null),[g,v]=_(),[x,te]=ee(),w=x.get(`confirm`);(0,U.useEffect)(()=>{w&&(te(e=>(e.delete(`confirm`),e),{replace:!0}),T.confirmOwn(w).then(()=>{S(s(`rv3OwnConfirmed`)),u.reload()}).catch(p))},[w]);let E=n||u.data?.me.id||``;if(u.error)return(0,W.jsx)(I,{error:u.error,onRetry:u.reload});if(!u.data||!e)return null;let D=e.pending?.[E]??[],{link:O,me:k,users:A}=u.data,j=i&&i.person===E?i:{person:E,own:[...e.own[E]??[],...e.pending?.[E]??[]].join(`, `),allowed:(e.allowed[E]??[]).join(`, `)},M=e=>a({...e,person:E}),ne=()=>v(async()=>{let e=await T.saveSenders({user_id:E,own:X(j.own),allowed:X(j.allowed)});a(null),u.reload(),e.pending.length&&S(s(e.confirm_by===`mail`?`rv3OwnPendingMail`:`rv3OwnPendingAdmin`,e.pending.join(`, `)))},s(`saved`)),re=()=>v(async()=>{await C.post(`/inbox`,{domain:e.domain,require_sender:e.require_sender,shared_addresses:X(o)}),u.reload()},s(`saved`)),N=`versicherung+auto+${k.login}@${e.domain||`docs.example.com`}`;return(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsx)(`h2`,{children:s(`mailInTitle`)}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`mailInHint`)}),(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,W.jsx)(`b`,{children:s(`intakeLink`)}),O.link?(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:O.link,onFocus:e=>e.target.select(),"aria-label":s(`intakeLink`)}),(0,W.jsx)(`button`,{className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(O.link),S(s(`copied`))}catch{}},children:s(`copy`)}),(0,W.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>b(s(`intakeRotateToast`),`intake-link`,async()=>{await C.post(`/intake-link`),u.reload()}),children:s(`intakeRotate`)})]}):(0,W.jsx)(`div`,{className:`small muted`,children:s(`intakeNoUrl`)}),O.link&&(0,W.jsx)(_t,{link:O.link})]}),(0,W.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,W.jsx)(`b`,{children:s(`mailInAddress`)}),l&&(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`label`,{className:`f`,children:[s(`mailInDomain`),(0,W.jsx)(`input`,{className:`field`,style:{width:240,maxWidth:`100%`},value:e.domain,placeholder:`docs.example.com`,onChange:n=>t({...e,domain:n.target.value})})]}),(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`grpSharedAddresses`),(0,W.jsx)(`input`,{className:`field`,value:o,placeholder:`eingang, inbox`,onChange:e=>c(e.target.value)})]}),(0,W.jsx)(`button`,{className:`btn`,disabled:g,onClick:re,children:s(`save`)})]}),(0,W.jsxs)(`form`,{className:`col`,style:{gap:8},onSubmit:e=>{e.preventDefault(),ne()},children:[l&&A.length>1&&(0,W.jsxs)(`label`,{className:`f`,style:{maxWidth:280},children:[s(`grpListsOf`),(0,W.jsx)(`select`,{className:`field`,value:E,onChange:e=>r(e.target.value),children:A.map(e=>(0,W.jsx)(`option`,{value:e.id,children:e.name},e.id))})]}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`grpOwnAddresses`),(0,W.jsx)(`input`,{className:`field`,value:j.own,placeholder:`ich@example.org, ich@example.net`,onChange:e=>M({...j,own:e.target.value})})]}),(0,W.jsxs)(`label`,{className:`f grow`,children:[s(`mailInSenders`),(0,W.jsx)(`input`,{className:`field`,value:j.allowed,placeholder:s(`sendersExample`),onChange:e=>M({...j,allowed:e.target.value})})]}),(0,W.jsx)(`button`,{className:`btn primary`,disabled:g,children:s(`save`)})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`grpOwnAddressesHint`)}),D.length>0&&(0,W.jsx)(`div`,{className:`col small`,style:{gap:4},role:`note`,children:D.map(e=>(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`span`,{className:`chip warn`,children:e}),(0,W.jsx)(`span`,{className:`muted grow`,children:s(`rv3OwnPending`)}),l&&(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:g,onClick:()=>v(async()=>{await T.approveOwn(E,e,!0),u.reload()},s(`saved`)),children:s(`rv3OwnApprove`)}),l&&(0,W.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:g,onClick:()=>v(async()=>{await T.approveOwn(E,e,!1),u.reload()},s(`saved`)),children:s(`rv3OwnDrop`)})]},e))})]}),(!n||n===k.id)&&(0,W.jsx)(yt,{domain:e.domain}),(0,W.jsxs)(`div`,{className:`small muted`,children:[s(`mailInExample`),` `,(0,W.jsx)(`code`,{className:`break`,children:N})]}),e.shared_addresses.length>0&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`grpSharedAddressHint`,`${e.shared_addresses[0]}@${e.domain||`docs.example.com`}`)}),(0,W.jsxs)(`div`,{className:`small muted`,children:[s(`grpMarkersHint`),` `,(0,W.jsxs)(`code`,{className:`break`,children:[`Fwd: Stromrechnung @`,k.login,` #steuer`]})]}),(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),v(async()=>h(await C.post(`/inbox/try`,{address:d||N})))},children:[(0,W.jsx)(`input`,{className:`field grow mono`,value:d,placeholder:N,onChange:e=>f(e.target.value),"aria-label":s(`mailInTry`)}),(0,W.jsx)(`button`,{className:`btn sm`,children:s(`mailInTry`)})]}),m&&(0,W.jsxs)(`div`,{className:`row small`,style:{gap:6},children:[(0,W.jsxs)(`span`,{className:m.user?``:`warn-text`,children:[`→ `,m.user??s(`mailNoPerson`),m.space?` · ${m.space}`:``]}),m.tags.map(e=>(0,W.jsx)(`span`,{className:`chip small`,children:e},e)),Object.entries(m.corrected).map(([e,t])=>(0,W.jsxs)(`span`,{className:`muted`,children:[e,` → `,t]},e)),m.unknown.map(e=>(0,W.jsxs)(`span`,{className:`chip small warn`,children:[e,`? (`,s(`mailInSuggested`),`)`]},e))]})]})]})}function yt({domain:e}){let t=y(()=>T.secret(),[]),[n,r]=_();if(!t.data)return null;let i=t.data,a=e=>r(async()=>{await T.saveSecret(e),t.reload()},s(`saved`));return(0,W.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,W.jsx)(`b`,{className:`small`,children:s(`rv3SecretTitle`)}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`rv3SecretHint`)}),i.local?(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:i.address??`${i.local}@${e||`…`}`,"aria-label":s(`rv3SecretTitle`),onFocus:e=>e.target.select()}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>b(s(`rv3SecretRotateToast`),`secret-rotate`,async()=>{await T.saveSecret({enabled:!0,only:i.only,rotate:!0}),t.reload()}),children:s(`rv4SecretRotate`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>a({enabled:!1,only:!1}),children:s(`rv3SecretOff`)})]}),(0,W.jsxs)(`label`,{className:`check small`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:i.only,disabled:n,onChange:e=>a({enabled:!0,only:e.target.checked})}),s(`rv3SecretOnly`)]})]}):(0,W.jsx)(`div`,{children:(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:n,onClick:()=>a({enabled:!0,only:!1}),children:s(`rv3SecretMake`)})})]})}function bt(){let e=y(()=>T.scanSettings(),[]),[t,n]=_();if(!e.data)return null;let r=e.data,i=t=>n(async()=>{await T.saveScanSettings({inbox_visibility:r.inbox_visibility,personal_folders:r.personal_folders,...t}),e.reload(),z().catch(()=>void 0)},s(`saved`));return(0,W.jsxs)(`div`,{className:`card col`,children:[(0,W.jsx)(`b`,{children:s(`grpSharedInbox`)}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`grpSharedInboxHint`)}),(0,W.jsxs)(`label`,{className:`f`,style:{maxWidth:360},children:[s(`grpVisibility`),(0,W.jsxs)(`select`,{className:`field`,value:r.inbox_visibility,disabled:t,onChange:e=>i({inbox_visibility:e.target.value}),children:[(0,W.jsx)(`option`,{value:`admins`,children:s(`grpVisibilityAdmins`)}),(0,W.jsx)(`option`,{value:`all`,children:s(`grpVisibilityAll`)})]})]}),r.inbox_visibility===`all`&&(0,W.jsx)(`span`,{className:`small warnbox`,role:`note`,children:s(`rv3InboxAllHint`)}),(0,W.jsx)(`b`,{children:s(`grpDropFolders`)}),(0,W.jsxs)(`label`,{className:`check`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:r.personal_folders,disabled:t,onChange:e=>i({personal_folders:e.target.checked})}),s(`grpDropFoldersOn`)]}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`grpDropFoldersHint`,(e=>e.includes(`\\`)?`${e}\\<login>\\`:`${e}/<login>/`)(r.personal_root??`/consume/personal`))})]})}function xt(){let e=y(()=>C.get(`/network`),[]),[t,n]=(0,U.useState)(null),[r,i]=_();if(!e.data)return null;let a=(e.data.allow_internal??[]).join(`, `),o=t??a,c=e.data.from_env??[];return(0,W.jsxs)(`form`,{className:`card col`,onSubmit:t=>{t.preventDefault();let r=o.split(/[\s,;]+/).map(e=>e.trim()).filter(Boolean);i(async()=>{await C.post(`/network`,{allow_internal:r}),n(null),e.reload()},s(`saved`))},children:[(0,W.jsx)(`b`,{children:s(`networkInternal`)}),(0,W.jsx)(`span`,{className:`small muted`,children:s(`networkInternalHint`)}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`input`,{className:`field grow`,value:o,placeholder:`nas.home.arpa, 192.168.178.20, 192.168.178.0/24`,"aria-label":s(`networkInternal`),onChange:e=>n(e.target.value)}),(0,W.jsx)(`button`,{className:`btn`,disabled:r||o===a,children:s(`save`)})]}),c.length>0&&(0,W.jsx)(`span`,{className:`small muted`,children:s(`networkInternalEnv`,c.join(`, `))})]})}var St=e=>[s(`fetchResult`,e.found??e.new??0,e.documents,e.failed),...e.errors.slice(0,3)].join(` · `);function Ct({mailAllowed:e}){let t=!!R()?.is_admin,n=y(async()=>{let[e,n]=await Promise.all([T.mailboxes(),t?T.sources():Promise.resolve({items:[],m365_defaults:void 0})]);return{boxes:e.items,srcs:n.items,defaults:n.m365_defaults,mailDefaults:e.m365_defaults}},[t]),[r,i]=(0,U.useState)(null),[a,o]=_(),c=()=>{i(null),n.reload()},l=e=>o(async()=>{let t=await e();S(t),m(`docs`,`counts`),n.reload()});return(0,W.jsxs)(`section`,{className:`col`,style:{gap:22,maxWidth:980},children:[(0,W.jsx)(vt,{}),t&&(0,W.jsx)(xt,{}),t&&(0,W.jsx)(bt,{}),(0,W.jsx)(L,{state:n,children:({boxes:o,srcs:u,defaults:d,mailDefaults:f})=>(0,W.jsxs)(W.Fragment,{children:[t&&(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`folderSources`)}),(0,W.jsxs)(`button`,{className:`btn`,onClick:()=>i(`src-new`),children:[`+ `,s(`newSource`)]})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`folderSourcesHint`)}),r===`src-new`&&(0,W.jsx)(rt,{defaults:d,onSaved:c,onCancel:()=>i(null)}),u.map(e=>r===e.id?(0,W.jsx)(rt,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,W.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,W.jsx)(`b`,{children:e.name}),e.shared_inbox&&(0,W.jsx)(`span`,{className:`chip`,children:s(`grpSharedInbox`)}),(0,W.jsxs)(`span`,{className:`muted small grow break`,children:[e.kind===`m365`?s(`kindM365`):e.kind,` · `,e.path||(e.kind===`m365`?s(`m365NoFolder`):``),` · `,e.enabled?s(`on`):s(`off`),e.last_run_at?` · ${s(`lastRun`)} ${pe(e.last_run_at)}`:``]}),e.last_error&&(0,W.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,W.jsx)(`button`,{className:`btn`,disabled:a||e.kind===`m365`&&!(e.m365?.signed_in&&e.m365.item_id),onClick:()=>l(async()=>St(await T.runSource(e.id))),children:s(`fetch`)}),(0,W.jsx)(`button`,{className:`btn ghost`,onClick:()=>i(e.id),children:s(`edit`)}),e.kind===`m365`&&(0,W.jsx)(it,{src:e,onChange:n.reload})]},e.id))]}),(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`mailboxes`)}),e&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`button`,{className:`btn`,onClick:()=>i(`box-new`),children:[`+ `,s(`newMailbox`)]}),(0,W.jsxs)(`button`,{className:`btn`,onClick:()=>i(`m365-new`),children:[`+ `,s(`m365MailNew`)]})]})]}),!e&&(0,W.jsx)(`div`,{className:`muted`,children:s(`erpMail`)}),r===`box-new`&&(0,W.jsx)(nt,{onSaved:c,onCancel:()=>i(null)}),r===`m365-new`&&(0,W.jsx)(lt,{defaults:f,onSaved:c,onCancel:()=>i(null)}),o.map(e=>r===e.id?e.kind===`m365-mail`?(0,W.jsx)(lt,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,W.jsx)(nt,{init:e,onSaved:c,onCancel:()=>i(null)},e.id):(0,W.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,W.jsx)(`b`,{children:e.name}),e.kind===`m365-mail`?(0,W.jsxs)(`span`,{className:`muted small grow break`,children:[s(`m365MailKind`),` · `,e.folder||s(`m365NoFolder`),e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.enabled?s(`on`):s(`off`)]}):(0,W.jsxs)(`span`,{className:`muted small grow break`,children:[e.host,`:`,e.port??Ze[e.security||`ssl`],` · `,s(e.security===`starttls`?`secStarttls`:e.security===`none`?`secNone`:`secSsl`),` · `,e.folder,e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.read_only?s(`readOnly`):``,` `,e.enabled?s(`on`):s(`off`)]}),e.last_error&&(0,W.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,W.jsx)(`button`,{className:`btn`,disabled:a,onClick:()=>l(async()=>{let t=await T.testMailbox(e.id);return s(`mailboxTestResult`,t.messages,t.matching)}),children:s(`test`)}),(0,W.jsx)(`button`,{className:`btn`,disabled:a,onClick:()=>l(async()=>St(await T.fetchMailbox(e.id))),children:s(`fetch`)}),(0,W.jsx)(`button`,{className:`btn ghost`,onClick:()=>i(e.id),children:s(`edit`)}),e.kind===`m365-mail`&&(0,W.jsx)(ut,{box:e,onChange:n.reload})]},e.id))]})]})})]})}var wt=[`added`,`filed`,`tagged`,`changed`,`date`,`schedule`,`button`],Tt=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`doc_date`,`date`],[`title`,`title`],[`status`,`f_status`],[`note`,`note`]],Et=[`is`,`is_not`,`has`,`has_not`,`contains`,`gt`,`lt`,`set`,`unset`],Dt=[[`doc_type`,`type`],[`tag`,`tags`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`status`,`f_status`],[`source`,`f_source`],[`text`,`f_text`]],Ot=[`add_tags`,`remove_tags`,`set_field`,`notify`,`log`,`todo`],kt=[`mail`,`push`,`telegram`,`whatsapp`,`ntfy`,`webhook`],At=[`due_date`,`doc_date`,`amount`,`title`,`note`,`fields.paid_on`],jt=null;function Z(){let[e,t]=(0,U.useState)([]);return(0,U.useEffect)(()=>{jt??=T.fields().then(e=>[...new Set(e.items.map(e=>e.name))]).catch(()=>[]);let e=!0;return jt.then(n=>{e&&t(n)}).catch(()=>void 0),()=>{e=!1}},[]),e}var Mt=e=>new Date(2026,0,4+e).toLocaleDateString(g(),{weekday:`long`}),Q=(e,t,n,r,i=170)=>(0,W.jsx)(`select`,{className:`field`,style:{width:i},value:e,onChange:e=>n(e.target.value),"aria-label":r,children:t.map(([e,t])=>(0,W.jsx)(`option`,{value:e,children:t},e))}),$=(e,t,n,r=0,i=99)=>(0,W.jsx)(`input`,{className:`field`,type:`number`,min:r,max:i,style:{width:72},value:Number(e??0),onChange:e=>t(Number(e.target.value)),"aria-label":n});function Nt({tr:e,set:t}){let n=String(e.type??`filed`);return(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{style:{width:60},children:s(`when`)}),Q(n,wt.map(e=>[e,s(`tr_${e}`)]),e=>t({type:e,...e===`date`?{field:`due_date`,days:3,hour:8}:e===`schedule`?{every:`weekly`,weekday:1,hour:8}:e===`changed`?{fields:[`tag`]}:{}}),s(`when`),220),n===`tagged`&&(0,W.jsx)(`input`,{className:`field`,style:{width:160},value:String(e.tag??``),placeholder:s(`tags`),onChange:n=>t({...e,tag:n.target.value}),"aria-label":s(`tags`)}),n===`changed`&&(0,W.jsx)(Pt,{tr:e,set:t}),n===`date`&&(0,W.jsxs)(W.Fragment,{children:[Q(String(e.field??`due_date`),[[`due_date`,s(`due`)],[`doc_date`,s(`date`)]],n=>t({...e,field:n}),s(`field`),130),$(e.days,n=>t({...e,days:n}),s(`daysBefore`)),(0,W.jsxs)(`span`,{className:`small`,children:[s(`daysBefore`),`, `,s(`atHour`)]}),$(e.hour??8,n=>t({...e,hour:n}),s(`hourSuffix`),0,23),(0,W.jsx)(`span`,{className:`small`,children:s(`hourSuffix`)})]}),n===`schedule`&&(0,W.jsxs)(W.Fragment,{children:[Q(String(e.every??`daily`),[`daily`,`weekly`,`monthly`].map(e=>[e,s(`every_${e}`)]),n=>t({...e,every:n}),s(`tr_schedule`),140),e.every===`weekly`&&Q(String(e.weekday??1),[1,2,3,4,5,6,7].map(e=>[String(e),Mt(e)]),n=>t({...e,weekday:Number(n)}),s(`weekdayLabel`),140),e.every===`monthly`&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsx)(`span`,{className:`small`,children:s(`onDay`)}),$(e.day??1,n=>t({...e,day:n}),s(`onDay`),1,28)]}),(0,W.jsx)(`span`,{className:`small`,children:s(`atHour`)}),$(e.hour??8,n=>t({...e,hour:n}),s(`hourSuffix`),0,23),(0,W.jsx)(`span`,{className:`small`,children:s(`hourSuffix`)})]})]})}function Pt({tr:e,set:t}){let n=Array.isArray(e.fields)?e.fields:[],r=n.filter(e=>e.startsWith(`fields.`)).map(e=>e.slice(7)),[i,a]=(0,U.useState)(r.join(`, `)),o=(r,i)=>t({...e,fields:i?[...n,r]:n.filter(e=>e!==r)}),c=Z();return(0,W.jsxs)(`span`,{className:`row small`,style:{gap:4},role:`group`,"aria-label":s(`wfWatch`),children:[(0,W.jsx)(`span`,{children:s(`wfWatch`)}),Tt.map(([e,t])=>(0,W.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:n.includes(e),onChange:t=>o(e,t.target.checked)}),s(t)]},e)),c.map(e=>(0,W.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:n.includes(`custom.${e}`),onChange:t=>o(`custom.${e}`,t.target.checked)}),`✎ `,e]},`custom.${e}`)),(0,W.jsx)(`input`,{className:`field`,style:{width:170},value:i,placeholder:s(`wfWatchOwn`),"aria-label":s(`wfWatchOwn`),onChange:e=>a(e.target.value),onBlur:()=>t({...e,fields:[...n.filter(e=>!e.startsWith(`fields.`)),...i.split(`,`).map(e=>e.trim()).filter(Boolean).map(e=>`fields.${e}`)]})})]})}function Ft({a:e,set:t,remove:n,targets:r,made:i}){let a=t=>Array.isArray(e[t])?e[t]:[];return(0,W.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[Q(e.type,Ot.map(e=>[e,s(`act_${e}`)]),e=>t({type:e,...e===`notify`&&r?{to:[{type:`person`,id:r.me}]}:{}}),s(`then`),190),(e.type===`add_tags`||e.type===`remove_tags`)&&(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:a(`tags`).join(`, `),placeholder:s(`wfTagsExample`),onChange:n=>t({...e,tags:n.target.value.split(`,`).map(e=>e.trim()).filter(Boolean)}),"aria-label":s(`tags`)}),e.type===`set_field`&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsx)(`input`,{className:`field`,list:`wf-fields`,style:{width:150},value:String(e.field??``),onChange:n=>t({...e,field:n.target.value}),"aria-label":s(`field`),placeholder:s(`field`)}),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.value??``),placeholder:s(`valueHint`),onChange:n=>t({...e,value:n.target.value}),"aria-label":s(`value`)})]}),e.type===`notify`&&(0,W.jsxs)(W.Fragment,{children:[(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:String(e.message??``),placeholder:s(`message`),onChange:n=>t({...e,message:n.target.value}),"aria-label":s(`message`)}),(0,W.jsxs)(`span`,{className:`row small`,style:{gap:4},children:[kt.map(n=>(0,W.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:a(`channels`).includes(n),onChange:r=>t({...e,channels:r.target.checked?[...a(`channels`),n]:a(`channels`).filter(e=>e!==n)})}),s(`ch_${n}`)]},n)),a(`channels`).length===0&&(0,W.jsxs)(`span`,{className:`muted`,children:[`(`,s(`allChannels`),`)`]})]}),(0,W.jsx)(`div`,{style:{flexBasis:`100%`,order:1},children:(0,W.jsx)(_e,{value:e.to??[],onChange:n=>t({...e,to:n}),targets:r,docSpace:!0,emptyLabel:s(i?`rmCreator`:`rmDocSpaceWrite`)})})]}),e.type===`log`&&(0,W.jsx)(`input`,{className:`field grow`,value:String(e.text??``),onChange:n=>t({...e,text:n.target.value}),"aria-label":s(`note`)}),e.type===`todo`&&(0,W.jsxs)(W.Fragment,{children:[Q(String(e.kind??`task`),[[`task`,s(`otKind_task`)],[`note`,s(`otKind_note`)]],n=>t({...e,kind:n}),s(`kind`),110),(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.title??``),placeholder:s(`otWfTitle`),"aria-label":s(`title`),onChange:n=>t({...e,title:n.target.value})}),(0,W.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:e.days==null?``:String(e.days),placeholder:s(`otWfDays`),"aria-label":s(`otWfDays`),onChange:n=>t({...e,days:n.target.value===``?void 0:Number(n.target.value)})})]}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,"aria-label":`${s(`remove`)}: ${s(`act_${e.type}`)}`,onClick:n,children:`×`})]})}function It({wf:e,onSaved:t,edit:n,onDiscard:r,targets:i}){let[a,o]=(0,U.useState)(e),[c,l]=_(),[u,d]=(0,U.useState)(!1),f=Z(),p=[...Dt.map(([e,t])=>[e,s(t)]),...f.map(e=>[`custom.${e}`,`✎ ${e}`]),...a.conditions.filter(e=>!Dt.some(([t])=>t===e.field)&&!f.some(t=>`custom.${t}`===e.field)).map(e=>[e.field,e.field])],m=JSON.stringify(a)!==JSON.stringify(e)||!e.id;B(V(a,e));let h=(e,t)=>o({...a,conditions:t?a.conditions.map((n,r)=>r===e?t:n):a.conditions.filter((t,n)=>n!==e)}),g=(e,t)=>o({...a,actions:t?a.actions.map((n,r)=>r===e?t:n):a.actions.filter((t,n)=>n!==e)}),v=e=>l(async()=>t(await T.saveWorkflow(e)),s(`saved`));return(0,W.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!n,style:{gap:8,opacity:a.enabled?1:.7},children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`label`,{className:`row small`,children:[(0,W.jsx)(`input`,{type:`checkbox`,checked:a.enabled,onChange:()=>{let e={...a,enabled:!a.enabled};o(e),a.id&&v(e)}}),a.enabled?s(`on`):s(`off`)]}),(0,W.jsx)(`input`,{className:`field grow`,style:{fontWeight:600},value:H(a.name),onChange:e=>o({...a,name:e.target.value}),"aria-label":s(`name`)}),a.trigger.type===`button`&&(0,W.jsx)(`span`,{className:`chip`,children:s(`buttonLabel`)}),n&&(0,W.jsx)(`button`,{className:`btn primary`,disabled:!m||c,onClick:()=>v(a),children:s(`save`)}),n&&a.id&&(0,W.jsx)(`button`,{className:`btn ghost danger`,"aria-label":`${s(`remove`)}: ${H(a.name)}`,onClick:()=>b(s(`removedToast`,H(a.name)),a.id,async()=>{await T.deleteWorkflow(a.id),t(a)}),children:`×`}),!a.id&&r&&(0,W.jsx)(`button`,{className:`btn ghost`,onClick:r,children:s(`cancel`)})]}),(0,W.jsx)(Nt,{tr:a.trigger,set:e=>o({...a,trigger:e})}),a.conditions.map((e,t)=>(0,W.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[(0,W.jsx)(`span`,{className:`small muted`,style:{width:30},children:s(`andIf`)}),Q(e.field,p,n=>h(t,{...e,field:n}),s(`field`),150),Q(e.op,Et.map(e=>[e,s(`op_${e}`)]),n=>h(t,{...e,op:n}),s(`operator`),140),e.op!==`set`&&e.op!==`unset`&&(0,W.jsx)(`input`,{className:`field grow`,style:{minWidth:120},value:String(e.value??``),onChange:n=>h(t,{...e,value:n.target.value}),"aria-label":s(`value`),placeholder:e.field===`doc_type`?`invoice`:e.field===`status`?`inbox`:``}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,"aria-label":`${s(`remove`)}: ${s(`andIf`)} ${t+1}`,onClick:()=>h(t,null),children:`×`})]},t)),a.actions.map((e,t)=>(0,W.jsx)(Ft,{a:e,set:e=>g(t,e),remove:()=>g(t,null),targets:i,made:!a.id||!!a.created_by},t)),n&&(0,W.jsxs)(`div`,{className:`row`,style:{paddingLeft:68},children:[(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>o({...a,conditions:[...a.conditions,{field:`tag`,op:`has`,value:``}]}),children:s(`addCondition`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>o({...a,actions:[...a.actions,{type:`add_tags`,tags:[]}]}),children:s(`addAction`)}),(0,W.jsx)(`div`,{className:`grow`}),e.id&&(0,W.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:m,title:m?s(`btSaveFirst`):void 0,onClick:()=>d(!0),children:s(`btApplyExisting`)})]}),u&&e.id&&(0,W.jsx)(j,{id:e.id,name:H(e.name),onClose:()=>d(!1)})]})}function Lt(){let e=v(),t=R(),n=de(t),r=y(async()=>(await T.workflows()).items,[]),i=ge(),[a,o]=(0,U.useState)([]),c=e=>n||!!e.space_id,l=Z();return(0,W.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,W.jsx)(`p`,{className:`small muted`,style:{margin:0},children:s(`workflowsHint`)}),!n&&(0,W.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:s(`sharedAdminOnly`)}),(0,W.jsx)(`datalist`,{id:`wf-fields`,children:[...At,...l.map(e=>`custom.${e}`)].map(e=>(0,W.jsx)(`option`,{value:e},e))}),(0,W.jsx)(L,{state:r,children:t=>t.filter(t=>!t.id||!e.has(t.id)).map(e=>(0,W.jsx)(It,{wf:e,edit:c(e),onSaved:r.reload,targets:i.data},e.id+JSON.stringify(e)))}),a.map(e=>(0,W.jsx)(It,{wf:e.wf,edit:!0,targets:i.data,onSaved:()=>{o(t=>t.filter(t=>t.key!==e.key)),r.reload()},onDiscard:()=>o(t=>t.filter(t=>t.key!==e.key))},e.key)),n&&(0,W.jsx)(`div`,{className:`row`,children:(0,W.jsxs)(`button`,{className:`btn`,onClick:()=>o([...a,{key:crypto.randomUUID(),wf:{name:s(`newWorkflow`),enabled:!0,position:(r.data?.length??0)+a.length,trigger:{type:`filed`},conditions:[],actions:[]}}]),children:[`+ `,s(`newWorkflow`)]})})]})}var Rt=[[``,`general`],[`sources`,`sourcesNav`],[`filing`,`filing`],[`workflows`,`workflows`],[`reminders`,`reminders`],[`opentodo`,`otNav`],[`learned`,`rv3Learned`]],zt={learned:`learned`,sources:`mail`,filing:`filing`,workflows:`workflows`,reminders:`reminders`,opentodo:`opentodo`};function Bt(){let{tab:e=``}=a(),n=d(),r=R();(0,U.useEffect)(()=>{r||z().catch(()=>void 0)},[r]);let i=Rt.find(([t])=>t===e)?.[1];if(h(i?`${s(i)} · ${s(`settings`)}`:s(`settings`)),ye(e))return(0,W.jsx)(t,{to:`/admin/${e}${n.search}${n.hash}`,replace:!0});if(!i)return(0,W.jsx)(oe,{});let o=e===`filing`?(0,W.jsx)(Be,{}):e===`workflows`?(0,W.jsx)(Lt,{}):e===`reminders`?(0,W.jsx)(Xe,{}):e===`sources`?(0,W.jsx)(Ct,{mailAllowed:!0}):e===`opentodo`?(0,W.jsx)(We,{}):e===`learned`?(0,W.jsx)(Ue,{}):(0,W.jsx)(Wt,{});return(0,W.jsxs)(`section`,{className:`col`,style:{gap:18,maxWidth:1100},children:[(0,W.jsxs)(`div`,{className:`page-head`,children:[(0,W.jsx)(`h1`,{children:s(`settings`)}),zt[e]&&(0,W.jsx)(F,{topic:zt[e]})]}),(0,W.jsx)(Vt,{label:s(`settings`),base:`/settings`,tabs:Rt}),(0,W.jsx)(U.Suspense,{fallback:(0,W.jsx)(`p`,{className:`muted loading`,role:`status`,children:s(`loading`)}),children:o})]})}function Vt({label:e,base:t,tabs:n}){return(0,W.jsx)(`nav`,{className:`settings-tabs`,"aria-label":e,children:(0,W.jsx)(`div`,{className:`settings-tab-group`,children:n.map(([e,n])=>(0,W.jsx)(te,{end:!0,to:`${t}${e?`/`+e:``}`,className:({isActive:e})=>`settings-tab${e?` active`:``}`,children:s(n)},e))})})}var Ht=`AT.AU.BE.BG.CA.CH.CN.CY.CZ.DE.DK.EE.ES.FI.FR.GB.GR.HK.HR.HU.IE.IN.IS.IT.JP.KR.LI.LT.LU.LV.MC.MT.NL.NO.NZ.PH.PL.PT.RO.SE.SI.SK.TW.US.ZA`.split(`.`);function Ut(){let e=y(()=>C.get(`/settings/region`),[]),[t,r]=_(),i=(()=>{try{return new Intl.DisplayNames([g()],{type:`region`})}catch{return null}})(),a=e=>i?.of(e)??e,o=t=>r(async()=>{await C.post(`/settings/region`,{country:t||null}),e.reload()},s(`saved`));return(0,W.jsx)(L,{state:e,children:e=>(0,W.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`label`,{className:`row small grow`,children:[s(`country`),(0,W.jsxs)(`select`,{className:`field`,style:{width:240},disabled:t,value:e.stored?e.country??``:``,onChange:e=>o(e.target.value),children:[(0,W.jsx)(`option`,{value:``,children:s(`countryFromLocale`,e.country?a(e.country):`—`)}),[...Ht].sort((e,t)=>a(e).localeCompare(a(t))).map(e=>(0,W.jsx)(`option`,{value:e,children:a(e)},e))]})]}),(0,W.jsx)(F,{topic:`pay`})]}),(0,W.jsxs)(`div`,{className:`small muted`,children:[s(`countryHint`),` `,s(`taxYear`,n(e.current[0]),n(e.current[1]))]})]})})}function Wt(){let e=R(),t=y(async()=>e?.is_admin?(await T.users()).items:[],[e?.is_admin]),n=y(async()=>(await T.groups()).items,[]),[i,a]=(0,U.useState)(``),[c,l]=(0,U.useState)(!1),[d,f]=_(),m=v();if(!e)return(0,W.jsx)(`p`,{className:`muted loading`,role:`status`,children:s(`loading`)});let h=()=>{z().catch(p)};return(0,W.jsxs)(`section`,{className:`col`,style:{gap:22,maxWidth:980},children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsxs)(`span`,{className:`muted small grow`,children:[e.name,` · `,e.auth===`none`?s(`singleUser`):e.login]}),(0,W.jsxs)(`label`,{className:`row small`,children:[s(`language`),(0,W.jsx)(`select`,{className:`field`,style:{width:160},value:g(),onChange:e=>void ue(e.target.value),children:u.map(e=>(0,W.jsx)(`option`,{value:e,children:o(e)},e))})]}),(0,W.jsx)(F,{topic:`languages`})]}),(0,W.jsx)(Ut,{}),le(e)&&(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`signInSection`)}),(0,W.jsx)(F,{topic:`security`})]}),se(e)&&(c?(0,W.jsxs)(`div`,{className:`card col`,children:[(0,W.jsx)(`b`,{children:s(`changePassword`)}),(0,W.jsx)(ie,{onDone:()=>{l(!1),S(s(`passwordChanged`))}})]}):null),(0,W.jsxs)(`div`,{className:`row`,children:[se(e)&&!c&&(0,W.jsx)(`button`,{className:`btn`,onClick:()=>l(!0),children:s(`changePassword`)}),e.auth_portal_url&&(0,W.jsxs)(`a`,{className:`btn`,href:e.auth_portal_url,target:`_blank`,rel:`noreferrer`,children:[s(`secondFactorSetup`),` ↗`]}),(0,W.jsx)(`button`,{className:`btn`,onClick:()=>E().catch(p),children:s(`signOut`)}),ce(e)&&(0,W.jsx)(`button`,{className:`btn ghost`,onClick:async()=>{await P(s(`signOutAll`),{text:s(`signOutAllHint`),ok:s(`signOutAll`)})&&E(!0).catch(p)},children:s(`signOutAll`)})]}),e.auth_portal_url&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`secondFactorHint`)})]}),(0,W.jsx)(Se,{}),e.drop_folder&&(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`grpDropFolder`)}),(0,W.jsx)(F,{topic:`scan`})]}),(0,W.jsxs)(`div`,{className:`card row`,children:[(0,W.jsx)(`code`,{className:`mono break grow`,children:e.drop_folder}),(0,W.jsx)(`button`,{className:`btn sm`,onClick:()=>navigator.clipboard?.writeText(e.drop_folder).then(()=>S(s(`copied`))).catch(()=>void 0),children:s(`copy`)})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`grpDropFolderHint`)})]}),(0,W.jsxs)(`div`,{className:`col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`h2`,{className:`grow`,children:s(`spaces`)}),(0,W.jsx)(F,{topic:`people`})]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`spacesHint`)}),t.error?(0,W.jsx)(I,{error:t.error,onRetry:t.reload}):null,e.spaces.map(i=>(0,W.jsxs)(`div`,{className:`card col`,children:[(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`b`,{className:`grow`,children:i.kind===`inbox`?s(`grpSharedInbox`):i.name}),(0,W.jsx)(`span`,{className:`chip`,children:i.kind===`personal`?s(`personal`):i.kind===`inbox`?s(`grpSharedInbox`):s(`entity`)}),(0,W.jsx)(`span`,{className:`chip`,children:r(`acc_${i.access}`)??i.access})]}),i.kind===`inbox`?(0,W.jsx)(`div`,{className:`small muted`,children:s(`grpSharedInboxSpaceHint`)}):(0,W.jsxs)(W.Fragment,{children:[(0,W.jsxs)(`div`,{className:`row small`,children:[i.members.filter(e=>!m.has(`${i.id}:${e.user_id}`)).map(t=>(0,W.jsxs)(`span`,{className:`chip`,children:[t.name,`: `,r(`acc_${t.access}`)??t.access,(i.kind===`personal`?i.access===`owner`:i.access===`write`||e.is_admin)&&(0,W.jsx)(`button`,{className:`x`,"aria-label":s(`removeMember`,t.name,i.name),title:s(`remove`),onClick:()=>f(async()=>{await C.post(`/spaces/${i.id}/members`,{user_id:t.user_id,access:`none`}),h(),S(s(`memberRemovedToast`,t.name,i.name),()=>{C.post(`/spaces/${i.id}/members`,{user_id:t.user_id,access:t.access}).then(h).catch(p)})}),children:`×`})]},t.user_id)),(i.access===`owner`||i.access===`write`||e.is_admin)&&i.kind!==`inbox`&&(t.data??[]).length>0&&(0,W.jsxs)(`select`,{className:`field`,style:{width:220},value:``,disabled:d,"aria-label":s(`shareSpace`,i.name),onChange:e=>{let[t,n]=e.target.value.split(`|`);t&&f(async()=>{await C.post(`/spaces/${i.id}/members`,{user_id:t,access:n}),h()},s(`saved`))},children:[(0,W.jsxs)(`option`,{value:``,children:[s(`share`),`…`]}),(t.data??[]).filter(t=>t.id!==e.id&&!i.members.some(e=>e.user_id===t.id)).flatMap(e=>[(0,W.jsxs)(`option`,{value:`${e.id}|read`,children:[e.name,`: `,s(`acc_read`)]},e.id+`r`),(0,W.jsxs)(`option`,{value:`${e.id}|write`,children:[e.name,`: `,s(`acc_write`)]},e.id+`w`)])]})]}),(0,W.jsx)(Jt,{space:i,groups:n.data??[],mayShare:i.kind===`personal`?i.access===`owner`:i.access===`write`||e.is_admin,onChange:h}),(i.kind===`personal`?i.access===`owner`:i.access===`write`)&&(0,W.jsx)(Kt,{space:i})]}),(i.access===`owner`||i.access===`write`||e.is_admin)&&(0,W.jsx)(qt,{space:i})]},i.id)),(0,W.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),i.trim()&&f(async()=>{await C.post(`/entities`,{name:i.trim()}),a(``),h()},s(`saved`))},children:[(0,W.jsx)(`input`,{className:`field`,style:{width:260},value:i,placeholder:s(`newEntity`),onChange:e=>a(e.target.value),"aria-label":s(`newEntity`)}),(0,W.jsx)(`button`,{className:`btn`,disabled:d||!i.trim(),children:s(`create`)})]})]})]})}var Gt=[[`name`,`name`,`organization`],[`street`,`rpStreet`,`street-address`],[`postal_code`,`rpPostal`,`postal-code`],[`city`,`rpCity`,`address-level2`],[`country`,`country`,`country-name`],[`email`,`email`,`email`],[`phone`,`phone`,`tel`],[`signature`,`rpSignature`,`name`]];function Kt({space:e}){let[t,n]=(0,U.useState)(null),[r,i]=(0,U.useState)(null),[a,o]=_();return B(!!t&&!!r&&JSON.stringify(t)!==JSON.stringify(r)),t?(0,W.jsxs)(`form`,{className:`col`,style:{gap:6},onSubmit:e=>{e.preventDefault(),o(async()=>{let{stored:e,may_edit:r,...a}=t,o=await T.saveLetterhead(a);n(null),i(o)},s(`saved`))},children:[(0,W.jsxs)(`b`,{className:`small`,children:[`✉ `,s(`rpAddress`)]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`rpAddressHint`)}),(0,W.jsx)(`div`,{className:`kv`,children:Gt.map(([r,i,a])=>(0,W.jsxs)(`label`,{className:`f`,children:[s(i),(0,W.jsx)(`input`,{className:`field`,autoComplete:a,value:String(t[r]??``),placeholder:r===`name`?e.name:r===`signature`?s(`rpSignatureHint`):``,onChange:e=>n({...t,[r]:e.target.value})})]},r))}),(0,W.jsxs)(`div`,{className:`row`,children:[(0,W.jsx)(`button`,{className:`btn primary sm`,disabled:a||!t.may_edit,children:s(`save`)}),(0,W.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>n(null),children:s(`cancel`)})]})]}):(0,W.jsx)(`div`,{className:`row small`,children:(0,W.jsxs)(`button`,{className:`btn sm ghost`,onClick:()=>o(async()=>{let t=await T.letterhead(e.id);n(t),i(t)}),children:[`✉ `,s(`rpAddress`)]})})}function qt({space:e}){let[t,r]=(0,U.useState)(null),[i,a]=_(),o=()=>a(async()=>r(await T.pdfPasswords(e.id)));return t?(0,W.jsxs)(`div`,{className:`col pdf-passwords`,style:{gap:6},children:[(0,W.jsxs)(`b`,{className:`small`,children:[`🔑 `,s(`pdfPwList`)]}),(0,W.jsx)(`div`,{className:`small muted`,children:s(`pdfPwListHint`)}),t.length===0&&(0,W.jsx)(`div`,{className:`small muted`,children:s(`pdfPwNone`)}),t.map(t=>(0,W.jsxs)(`div`,{className:`row small`,style:{flexWrap:`wrap`},children:[(0,W.jsx)(`b`,{children:t.label}),(0,W.jsx)(`span`,{className:`chip`,children:t.scope===`space`?s(`pdfPwScopeSpace`):t.document_id?(0,W.jsx)(c,{to:`/documents/${t.document_id}`,children:t.document_title??s(`pdfPwScopeDoc`)}):s(`pdfPwScopeDoc`)}),!t.usable&&(0,W.jsx)(`span`,{className:`chip`,style:{color:`var(--bad)`,borderColor:`var(--bad)`},children:s(`pdfPwUnusable`)}),(0,W.jsxs)(`span`,{className:`muted grow`,children:[s(`pdfPwCreated`,n(t.created_at),t.created_by),t.last_used_at?` · ${s(`pdfPwUsed`,n(t.last_used_at))}`:``,` · `,s(`pdfPwOpened`,t.opened_count),t.scope===`space`&&(t.stored_opened||t.stored_pending)?` · ${s(t.stored_pending?`pdfStoredPending`:`pdfStoredOpened`,t.stored_opened??0)}`:``]}),(0,W.jsx)(`button`,{className:`btn ghost sm`,disabled:i,onClick:async()=>{await P(s(`pdfPwForget`),{text:`${t.label}: ${s(`pdfPwForgetHint`)}`,ok:s(`pdfPwForget`),danger:!0})&&a(async()=>{await T.forgetPdfPassword(t.id),r(await T.pdfPasswords(e.id))},s(`pdfPwForgotten`))},children:s(`pdfPwForget`)})]},t.id)),(0,W.jsx)(`div`,{className:`row`,children:(0,W.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>r(null),children:s(`close`)})})]}):(0,W.jsx)(`div`,{className:`row small`,children:(0,W.jsxs)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>void o(),children:[`🔑 `,s(`pdfPwList`)]})})}function Jt({space:e,groups:t,mayShare:n,onChange:i}){let a=v(),[o,c]=_(),l=(e.groups??[]).filter(t=>!a.has(`sg:${e.id}:${t.group_id}`));return!l.length&&(!n||!t.length)?null:(0,W.jsxs)(`div`,{className:`row small`,children:[l.map(t=>(0,W.jsxs)(`span`,{className:`chip`,children:[s(`grpChip`,t.name),`: `,r(`acc_${t.access}`)??t.access,n&&(0,W.jsx)(`button`,{className:`x`,"aria-label":s(`grpRemoveSpace`,e.name,t.name),title:s(`remove`),onClick:()=>c(async()=>{await T.spaceGroup(e.id,t.group_id,`none`),i(),S(s(`grpSpaceRemovedToast`,e.name,t.name),()=>{T.spaceGroup(e.id,t.group_id,t.access).then(i).catch(p)})}),children:`×`})]},t.group_id)),n&&t.length>0&&(0,W.jsxs)(`select`,{className:`field`,style:{width:220},value:``,disabled:o,"aria-label":s(`grpShareSpace`,e.name),onChange:t=>{let[n,r]=t.target.value.split(`|`);n&&c(async()=>{await T.spaceGroup(e.id,n,r),i()},s(`saved`))},children:[(0,W.jsxs)(`option`,{value:``,children:[s(`grpShareSpace`,e.name),`…`]}),t.flatMap(t=>[`read`,`write`].filter(n=>(e.groups??[]).find(e=>e.group_id===t.id)?.access!==n).map(e=>(0,W.jsxs)(`option`,{value:`${t.id}|${e}`,children:[s(`grpChip`,t.name),`: `,s(e===`read`?`acc_read`:`acc_write`)]},t.id+e)))]})]})}export{Vt as n,ve as r,Bt as t};