import{n as e}from"./rolldown-runtime-Dl_DZoUm.js";import{C as t,D as n,I as r,L as i,P as a,_ as o,a as s,c,f as l,h as u,i as d,j as f,k as p,n as m,p as h,r as g,t as _,w as v,y,z as b}from"./jsx-runtime-D-bLb2pS.js";import{c as x,d as ee,i as S,n as C,r as w,u as T}from"./chunk-Z7SQORRT-BQeZ_3Y1.js";import{o as E,t as D}from"./api-CC6QxSHu.js";import{C as O,D as k,E as A,F as j,I as M,L as N,S as te,T as ne,a as P,d as re,g as F,h as ie,j as ae,n as oe,o as se,r as ce,s as le,t as ue,v as de,x as fe}from"./themes-BchTrv6f.js";import{a as I,t as pe}from"./Dialog-DHaI9mZW.js";import{t as L}from"./HelpLink-DqW5hCvR.js";import{i as me,n as R,r as z}from"./Load-nU3WG5Qf.js";import{g as he,l as ge,n as _e,p as B,r as ve,s as V,t as H}from"./session-B7_sSrPX.js";import{a as U,t as W}from"./unsaved-5J16gQUU.js";import{_ as G,h as ye,i as be,m as xe}from"./docs-C7F654Pa.js";import{r as Se}from"./objects-rRjMf1_s.js";import{r as Ce,t as we}from"./Recipients-BW7pMygl.js";var K=e(b(),1),Te=[[`people`,`people`],[`ai`,`ai`],[`backup`,`backups`],[`import`,`importNav`],[`quarantine`,`quarantine`],[`apps`,`appsNav`],[`bank-codes`,`bankCodes`],[`ocr-languages`,`ocrLangNav`]],Ee=e=>Te.some(([t])=>t===e);function De(e,t){let n=new URLSearchParams(e.replace(/^#/,``)),r=n.has(`device_key`)?n:t.has(`device_key`)?t:null;return r?{key:(r.get(`device_key`)??``).toLowerCase(),name:(r.get(`device_name`)??``).slice(0,80)||`Desktop`}:null}function Oe(e){let t=new URLSearchParams(e.replace(/^#/,``)).get(`device_read`)??``;return/^[0-9a-f-]{36}$/i.test(t)?t.toLowerCase():null}var q=_(),ke=/^[0-9a-f]{64}$/;function Ae(e){return e.connected?[r(`dskConnectedOn`,p(e.created_at)),e.last_used_at?r(`dskLastUsed`,p(e.last_used_at,!0)):``,e.expires_at?r(`rv4DskExpires`,p(e.expires_at)):``].filter(Boolean).join(` · `):r(`dskWaiting`,e.code??``)}function je(){let e=g(async()=>(await D.devices()).items,[]),[t,n]=ee(),[i,a]=m(),[o,s]=(0,K.useState)(location.hash);(0,K.useEffect)(()=>{let e=()=>s(location.hash);return window.addEventListener(`hashchange`,e),()=>window.removeEventListener(`hashchange`,e)},[]);let c=De(o,t),l=c?.key??``,u=c?.name??`Desktop`,d=!!c,f=Oe(o),p=()=>{if(location.hash&&(history.replaceState(history.state,``,location.pathname+location.search),s(``)),t.has(`device_key`)){let e=new URLSearchParams(t);e.delete(`device_key`),e.delete(`device_name`),n(e,{replace:!0})}},h=async t=>{await I(r(`dskRemoveAsk`,t.name),{text:r(`dskRemoveHint`),ok:r(`dskRemove`),danger:!0})&&await a(async()=>{await D.removeDevice(t.id),e.reload()},r(`dskRemovedToast`,t.name))},_=(t,n)=>a(async()=>{await D.allowDeviceRead(t.id,n),e.reload()},r(n?`dskReadOnToast`:`dskReadOffToast`,t.name)),v=()=>{history.replaceState(history.state,``,location.pathname+location.search),s(``)},y=f&&e.data?e.data.find(e=>e.id===f&&e.connected)??null:void 0;return(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`dskTitle`)}),(0,q.jsx)(L,{topic:`desktop`})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`dskHint`)}),(0,q.jsx)(z,{state:e,empty:r(`dskNone`),children:e=>e.map(e=>(0,q.jsxs)(`div`,{className:`card col`,style:{gap:4},children:[(0,q.jsxs)(`div`,{className:`row card-line`,children:[(0,q.jsx)(`b`,{className:`grow`,children:e.name}),(0,q.jsx)(`span`,{className:`small muted`,children:Ae(e)}),(0,q.jsx)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>{h(e).catch(()=>void 0)},children:r(`dskRemove`)})]}),e.connected&&(0,q.jsxs)(`label`,{className:`check small`,title:r(`dskReadHint`),children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:!!e.read,disabled:i,onChange:t=>{_(e,t.target.checked).catch(()=>void 0)}}),(0,q.jsxs)(`span`,{children:[r(`dskReadLabel`),` `,(0,q.jsxs)(`span`,{className:`muted`,children:[`· `,r(`dskReadHint`)]})]})]})]},e.id))}),(0,q.jsx)(Me,{}),f&&y!==void 0&&!d&&(0,q.jsx)(pe,{labelledBy:`dsk-read-title`,onClose:v,className:`ask`,children:y?(0,q.jsxs)(`form`,{className:`col`,onSubmit:e=>{e.preventDefault(),_(y,!0).then(v).catch(()=>void 0)},children:[(0,q.jsx)(`h2`,{id:`dsk-read-title`,children:r(`dskReadAskTitle`,y.name)}),(0,q.jsx)(`p`,{className:`small`,style:{margin:0},children:r(`dskReadAskText`)}),(0,q.jsxs)(`div`,{className:`row dlg-actions`,children:[(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:v,children:r(`cancel`)}),(0,q.jsx)(`button`,{className:`btn primary`,disabled:i||!!y.read,autoFocus:!0,children:r(`dskReadAllow`)})]})]}):(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsx)(`h2`,{id:`dsk-read-title`,children:r(`dskReadLabel`)}),(0,q.jsx)(`div`,{className:`warn`,role:`alert`,children:r(`dskReadUnknown`)}),(0,q.jsx)(`div`,{className:`row dlg-actions`,children:(0,q.jsx)(`button`,{className:`btn primary`,onClick:v,children:r(`done`)})})]})}),d&&(0,q.jsx)(pe,{labelledBy:`dsk-title`,onClose:p,className:`ask`,children:ke.test(l)?(0,q.jsxs)(`form`,{className:`col`,onSubmit:t=>{t.preventDefault(),a(async()=>{await D.approveDevice(l,u),e.reload(),p()},r(`dskApprovedToast`,u))},children:[(0,q.jsx)(`h2`,{id:`dsk-title`,children:r(`dskApproveTitle`,u)}),(0,q.jsx)(`p`,{className:`small`,style:{margin:0},children:r(`dskApproveText`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`span`,{className:`small muted`,children:r(`dskApproveCode`)}),(0,q.jsx)(`code`,{className:`mono otp`,children:`${l.slice(0,4)}-${l.slice(4,8)}`.toUpperCase()})]}),(0,q.jsx)(`p`,{className:`small warn-text`,style:{margin:0},children:r(`dskApproveWarn`)}),(0,q.jsxs)(`div`,{className:`row dlg-actions`,children:[(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:p,children:r(`cancel`)}),(0,q.jsx)(`button`,{className:`btn primary`,disabled:i,autoFocus:!0,children:r(`dskApprove`)})]})]}):(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsx)(`h2`,{id:`dsk-title`,children:r(`dskTitle`)}),(0,q.jsx)(`div`,{className:`warn`,role:`alert`,children:r(`dskBadLink`)}),(0,q.jsx)(`div`,{className:`row dlg-actions`,children:(0,q.jsx)(`button`,{className:`btn primary`,onClick:p,children:r(`done`)})})]})})]})}function Me(){let e=B();return!e?.is_admin||e.auth===`none`?null:(0,q.jsx)(Ne,{})}function Ne(){let e=g(async()=>(await D.allDevices()).items,[]),[t,n]=m(),i=B(),a=async t=>{await I(r(`rv4DskAdminRemoveAsk`,t.name,t.person??t.login??``),{text:r(`dskRemoveHint`),ok:r(`dskRemove`),danger:!0})&&await n(async()=>{await D.removeAnyDevice(t.id),e.reload()},r(`dskRemovedToast`,t.name))};return(0,q.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,q.jsx)(`h3`,{children:r(`rv4DskAllTitle`)}),(0,q.jsx)(z,{state:e,empty:r(`dskNone`),children:e=>e.filter(e=>e.login!==i?.login).map(e=>(0,q.jsxs)(`div`,{className:`card row`,children:[(0,q.jsxs)(`b`,{className:`grow`,children:[e.name,` `,(0,q.jsxs)(`span`,{className:`muted small`,children:[`· `,e.person??e.login]})]}),(0,q.jsx)(`span`,{className:`small muted`,children:Ae(e)}),(0,q.jsx)(`button`,{className:`btn sm ghost`,disabled:t,onClick:()=>{a(e).catch(()=>void 0)},children:r(`dskRemove`)})]},e.id))})]})}function J({open:e,label:t,onClick:n}){return(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost fold-btn`,"aria-expanded":e,"aria-label":`${r(`edit`)}: ${t}`,title:r(`edit`),onClick:n,children:(0,q.jsx)(`span`,{"aria-hidden":`true`,children:e?`▴`:`✎`})})}var Pe=[`text`,`number`,`money`,`date`,`boolean`,`select`,`url`,`document`],Fe=e=>({name:``,type:`text`,currency:`EUR`,options:``,space_id:e});function Ie({f:e,edit:t,onSaved:n}){let[i,a]=(0,K.useState)({id:e.id,name:e.name,type:e.type,currency:e.currency??``,options:e.options.join(`, `),space_id:e.space_id,ai:!!e.ai_suggest,hint:e.ai_hint??``}),[s,c]=(0,K.useState)(!1),[l,u]=m(),d=i.name!==e.name||i.type!==e.type||(i.currency||``)!==(e.currency||``)||i.options!==e.options.join(`, `)||!!i.ai!=!!e.ai_suggest||(i.hint??``)!==(e.ai_hint??``);return(0,q.jsxs)(`div`,{className:`row list-row cf-row fold-row ${s||d?`open`:``}`,children:[(0,q.jsx)(`input`,{className:`field fold-name`,style:{width:200},value:i.name,disabled:!t,"aria-label":r(`name`),onChange:e=>a({...i,name:e.target.value})}),(0,q.jsx)(`select`,{className:`field`,style:{width:150},value:i.type,disabled:!t||e.used>0,"aria-label":r(`cfType`),onChange:e=>a({...i,type:e.target.value}),children:Pe.map(e=>(0,q.jsx)(`option`,{value:e,children:r(`cfType_${e}`)},e))}),i.type===`money`&&(0,q.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:i.currency,disabled:!t,"aria-label":r(`cfCurrency`),onChange:e=>a({...i,currency:e.target.value.toUpperCase()})}),i.type===`select`&&(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:i.options,disabled:!t,placeholder:r(`cfOptionsHint`),"aria-label":r(`cfOptions`),onChange:e=>a({...i,options:e.target.value})}),(0,q.jsxs)(`label`,{className:`row small cf-ai`,title:r(`cfAiHint`),children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:!!i.ai&&i.type!==`document`,disabled:!t||i.type===`document`,onChange:e=>a({...i,ai:e.target.checked})}),`✦ `,r(`cfAi`)]}),i.ai&&i.type!==`document`&&(0,q.jsx)(`input`,{className:`field small`,style:{width:200},value:i.hint??``,maxLength:300,disabled:!t,placeholder:r(`cfAiHintPlaceholder`),"aria-label":`${e.name}: ${r(`cfAiHintLabel`)}`,onChange:e=>a({...i,hint:e.target.value})}),(0,q.jsx)(`span`,{className:`muted small count-col`,children:r(`count`,e.used)}),(0,q.jsx)(J,{open:s||d,label:e.name,onClick:()=>c(!s)}),t&&(0,q.jsx)(`button`,{className:`btn`,disabled:!d||l||!i.name.trim(),onClick:()=>u(async()=>{await D.saveField({id:e.id,name:i.name,type:i.type,currency:i.type===`money`?i.currency:null,options:i.type===`select`?i.options.split(`,`).map(e=>e.trim()).filter(Boolean):[],ai_suggest:!!i.ai&&i.type!==`document`,ai_hint:i.hint??``}),n(),o(`docs`)},r(`saved`)),children:r(`save`)}),t&&(0,q.jsx)(`button`,{className:`btn icon ghost danger`,disabled:l,"aria-label":`${r(`remove`)}: ${e.name}`,onClick:()=>u(async()=>{(!e.used||await I(r(`cfDeleteUsed`,e.name,e.used),{danger:!0,ok:r(`remove`)}))&&(await D.deleteField(e.id),n(),o(`docs`))},r(`saved`)),children:`×`})]})}function Le({edit:e}){let t=(B()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[n,i]=(0,K.useState)(()=>Fe(t[0]?.id??``)),a=g(()=>D.fields().then(e=>e.items),[]),[o,s]=m(),c=n.space_id||t[0]?.id||``,l=()=>s(async()=>{await D.saveField({name:n.name.trim(),type:n.type,space_id:c,currency:n.type===`money`?n.currency:null,options:n.type===`select`?n.options.split(`,`).map(e=>e.trim()).filter(Boolean):[]}),i(Fe(c)),a.reload()},r(`saved`));return(0,q.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`cfHint`)}),e&&(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),n.name.trim()&&l()},children:[t.length>1&&(0,q.jsx)(`select`,{className:`field`,style:{width:180},value:c,"aria-label":r(`spaces`),onChange:e=>i({...n,space_id:e.target.value}),children:t.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))}),(0,q.jsx)(`input`,{className:`field`,style:{width:220},value:n.name,placeholder:r(`cfNewField`),"aria-label":r(`name`),onChange:e=>i({...n,name:e.target.value})}),(0,q.jsx)(`select`,{className:`field`,style:{width:150},value:n.type,"aria-label":r(`cfType`),onChange:e=>i({...n,type:e.target.value}),children:Pe.map(e=>(0,q.jsx)(`option`,{value:e,children:r(`cfType_${e}`)},e))}),n.type===`money`&&(0,q.jsx)(`input`,{className:`field mono`,style:{width:70},maxLength:3,value:n.currency,"aria-label":r(`cfCurrency`),onChange:e=>i({...n,currency:e.target.value.toUpperCase()})}),n.type===`select`&&(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:n.options,placeholder:r(`cfOptionsHint`),"aria-label":r(`cfOptions`),onChange:e=>i({...n,options:e.target.value})}),(0,q.jsx)(`button`,{className:`btn`,disabled:o||!n.name.trim()||n.type===`select`&&!n.options.trim(),children:r(`create`)})]}),(0,q.jsx)(z,{state:a,children:n=>(0,q.jsxs)(`div`,{className:`col`,style:{gap:12},children:[t.filter(e=>n.some(t=>t.space_id===e.id)).map(r=>(0,q.jsxs)(`div`,{className:`card col list-card`,children:[t.length>1&&(0,q.jsx)(`b`,{className:`small`,children:r.name}),n.filter(e=>e.space_id===r.id).map(t=>(0,q.jsx)(Ie,{f:t,edit:e,onSaved:a.reload},t.id+t.name+t.type+t.used+t.options.join()+String(t.ai_suggest)+(t.ai_hint??``)))]},r.id)),n.length===0&&(0,q.jsx)(`p`,{className:`muted`,children:r(`cfEmpty`)})]})})]})}function Re({r:e,edit:t,onSaved:n}){let i=(B()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),[a,o]=(0,K.useState)({id:e.id,name:e.name,prefix:e.prefix,separator:e.separator,digits:e.digits,next_number:e.next_number,space_id:e.space_id??``,box:e.box??``}),[s,c]=m(),l=()=>c(async()=>{await D.saveRange({...a,space_id:a.space_id||null,box:a.box||null}),n()},r(`saved`)),u=`${a.prefix}${a.separator}${String(a.next_number??1).padStart(Number(a.digits)||1,`0`)}`;return(0,q.jsxs)(`fieldset`,{className:`row plain-fieldset asn-range`,disabled:!t,style:{alignItems:`flex-end`},children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`name`),(0,q.jsx)(`input`,{className:`field`,style:{width:130},value:a.name,onChange:e=>o({...a,name:e.target.value})})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperPrefix`),(0,q.jsx)(`input`,{className:`field mono`,style:{width:80},value:a.prefix,disabled:!t||e.papers>0&&!e.default,onChange:e=>o({...a,prefix:e.target.value})})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`asnSeparator`),(0,q.jsx)(`select`,{className:`field`,style:{width:70},value:a.separator,onChange:e=>o({...a,separator:e.target.value}),children:[` `,`-`,`/`,`.`,``].map(e=>(0,q.jsx)(`option`,{value:e,children:e===` `?`␣`:e||`–`},e))})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperDigits`),(0,q.jsx)(`input`,{className:`field`,type:`number`,min:1,max:9,style:{width:64},value:a.digits,onChange:e=>o({...a,digits:Number(e.target.value)})})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`asnNext`),(0,q.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:90},value:a.next_number??``,onChange:e=>o({...a,next_number:Number(e.target.value)})})]}),!e.default&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`spaces`),(0,q.jsxs)(`select`,{className:`field`,style:{width:150},value:a.space_id,onChange:e=>o({...a,space_id:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`asnAnySpace`)}),i.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))]})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`asnBox`),(0,q.jsx)(`input`,{className:`field`,style:{width:150},value:a.box,placeholder:r(`boxExample`),onChange:e=>o({...a,box:e.target.value})})]})]}),(0,q.jsx)(`span`,{className:`small muted mono`,title:r(`asnExample`),children:u}),(0,q.jsx)(`span`,{className:`small muted`,children:e.default?r(`asnDefault`):r(`count`,e.papers)}),t&&(0,q.jsx)(`button`,{type:`button`,className:`btn`,disabled:s||!a.name.trim()||!a.prefix.trim(),onClick:l,children:r(`save`)}),t&&!e.default&&e.papers===0&&(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost danger`,"aria-label":`${r(`remove`)}: ${e.name}`,disabled:s,onClick:()=>c(async()=>{await D.deleteRange(e.id),n()}),children:`×`})]})}function ze({edit:e,ranges:t,onSaved:n}){let[i,a]=m(),[o,s]=(0,K.useState)({name:``,prefix:``});return(0,q.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,q.jsx)(`b`,{children:r(`asnRanges`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`asnRangesHint`)}),t.map(t=>(0,q.jsx)(Re,{r:t,edit:e,onSaved:n},t.id+t.next_number+t.prefix+t.papers)),e&&(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),a(async()=>{await D.saveRange({name:o.name.trim(),prefix:o.prefix.trim(),separator:`-`,digits:5}),s({name:``,prefix:``}),n()},r(`saved`))},children:[(0,q.jsx)(`input`,{className:`field`,style:{width:160},value:o.name,placeholder:r(`asnNewRange`),"aria-label":r(`name`),onChange:e=>s({...o,name:e.target.value})}),(0,q.jsx)(`input`,{className:`field mono`,style:{width:90},value:o.prefix,placeholder:`F`,"aria-label":r(`paperPrefix`),onChange:e=>s({...o,prefix:e.target.value})}),(0,q.jsxs)(`button`,{className:`btn`,disabled:i||!o.name.trim()||!o.prefix.trim(),children:[`+ `,r(`asnAddRange`)]})]})]})}function Be({h:e,edit:t,spaces:n,types:i,onSaved:a}){let[o,s]=(0,K.useState)({space_id:e.space_id??``,doc_type:e.doc_type??``,text:e.text}),[l,u]=m(),d=o.text!==e.text||o.space_id!==(e.space_id??``)||o.doc_type!==(e.doc_type??``);return(0,q.jsxs)(`div`,{className:`col ai-hint`,style:{gap:6},"data-testid":`ai-hint`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsxs)(`select`,{className:`field`,style:{width:180},value:o.space_id,disabled:!t,"aria-label":r(`spaces`),onChange:e=>s({...o,space_id:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`ahAllSpaces`)}),n.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,q.jsxs)(`select`,{className:`field`,style:{width:180},value:o.doc_type,disabled:!t,"aria-label":r(`type`),onChange:e=>s({...o,doc_type:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`ahAllTypes`)}),i.map(e=>(0,q.jsx)(`option`,{value:e.code??``,children:ye(e.code,e.name)},e.id))]}),(0,q.jsx)(`span`,{className:`grow small muted`,children:e.updated_by??``}),t&&(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost danger`,"aria-label":`${r(`remove`)}: ${e.text.slice(0,40)}`,title:r(`remove`),onClick:()=>c(r(`removedToast`,e.text.slice(0,40)),e.id,async()=>{await D.deleteAiHint(e.id),a()}),children:`×`})]}),(0,q.jsx)(`textarea`,{className:`field`,rows:2,maxLength:1e3,value:o.text,disabled:!t,"aria-label":r(`ahText`),onChange:e=>s({...o,text:e.target.value})}),t&&d&&(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{type:`button`,className:`btn primary sm`,disabled:l||!o.text.trim(),onClick:()=>u(async()=>{await D.saveAiHint({id:e.id,space_id:o.space_id||null,doc_type:o.doc_type||null,text:o.text.trim()}),a()},r(`saved`)),children:r(`save`)})})]})}function Ve({edit:e}){let t=(B()?.spaces??[]).filter(e=>e.kind===`personal`||e.kind===`entity`),n=g(async()=>{let[e,t]=await Promise.all([D.aiHints(),D.docTypes()]);return{hints:e.items,types:t.items}},[]),i=u(),[a,o]=(0,K.useState)({space_id:``,doc_type:``,text:``}),[s,c]=m();return(0,q.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`ahHint`)}),(0,q.jsx)(z,{state:n,children:({hints:l,types:u})=>(0,q.jsxs)(`div`,{className:`col`,style:{gap:12},children:[e&&(0,q.jsxs)(`form`,{className:`card col`,style:{gap:6},onSubmit:e=>{e.preventDefault(),a.text.trim()&&c(async()=>{await D.saveAiHint({space_id:a.space_id||null,doc_type:a.doc_type||null,text:a.text.trim()}),o({space_id:``,doc_type:``,text:``}),n.reload()},r(`saved`))},children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsxs)(`select`,{className:`field`,style:{width:180},value:a.space_id,"aria-label":r(`spaces`),onChange:e=>o({...a,space_id:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`ahAllSpaces`)}),t.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,q.jsxs)(`select`,{className:`field`,style:{width:180},value:a.doc_type,"aria-label":r(`type`),onChange:e=>o({...a,doc_type:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`ahAllTypes`)}),u.map(e=>(0,q.jsx)(`option`,{value:e.code??``,children:ye(e.code,e.name)},e.id))]})]}),(0,q.jsx)(`textarea`,{className:`field`,rows:2,maxLength:1e3,value:a.text,placeholder:r(`ahExample`),"aria-label":r(`ahText`),onChange:e=>o({...a,text:e.target.value})}),(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{className:`btn`,disabled:s||!a.text.trim(),children:r(`ahAdd`)})})]}),(0,q.jsxs)(`div`,{className:`card col list-card`,style:{gap:14},children:[l.filter(e=>!i.has(e.id)).map(r=>(0,q.jsx)(Be,{h:r,edit:e,spaces:t,types:u,onSaved:n.reload},r.id+(r.updated_at??``))),l.length===0&&(0,q.jsx)(`p`,{className:`muted`,style:{margin:0},children:r(`ahEmpty`)})]})]})})]})}var He=[[`auto`,`mAuto`],[`any`,`mAny`],[`all`,`mAll`],[`exact`,`mExact`],[`regex`,`mRegex`],[`none`,`mNone`]];function Ue({kind:e,item:t,label:n,others:i,onDone:a}){let s=(e,n)=>c(e,t.id,async()=>{await n(),a(),o(`tags`,`docs`)});return(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`select`,{className:`field`,style:{width:170},value:``,"aria-label":`${r(`mergeInto`)} (${n})`,onChange:a=>{let o=i.find(e=>e.id===a.target.value);o&&s(r(`mergedToast`,n,o.name),()=>D.mergeNamed(e,t.id,o.id))},children:[(0,q.jsx)(`option`,{value:``,children:r(`mergeInto`)}),i.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))]}),(0,q.jsx)(`button`,{className:`btn icon ghost danger`,"aria-label":`${r(`remove`)}: ${n}`,title:r(`remove`),onClick:()=>s(r(`removedToast`,n),()=>D.deleteNamed(e,t.id)),children:`×`})]})}function We({tag:e,all:t,value:n,onChange:i,disabled:a,label:o}){let s=O(e,t);return(0,q.jsxs)(`select`,{className:`field parent-select`,style:{width:170},value:n,disabled:a||e?.kind===`status`,onChange:e=>i(e.target.value),"aria-label":o,title:r(`tagParent`),children:[(0,q.jsx)(`option`,{value:``,children:r(`tagParentNone`)}),s.map(e=>(0,q.jsx)(`option`,{value:e.id,children:A(e,t)},e.id)),n&&!s.some(e=>e.id===n)&&(0,q.jsx)(`option`,{value:n,children:t.find(e=>e.id===n)?.name??n})]})}function Ge({tag:e,onSaved:t,all:n,edit:i,depth:a,kids:s,collapsed:c,onToggle:l}){let[u,d]=(0,K.useState)(e),[f,p]=(0,K.useState)(!1),[h,g]=m(),_=JSON.stringify(u)!==JSON.stringify(e);U(_);let v=xe(e),y=e.count_tree??e.count??0;return(0,q.jsxs)(`div`,{className:`row list-row tag-row-tree fold-row ${f||_?`open`:``}`,style:{paddingInlineStart:a*20},"data-depth":a,children:[s>0?(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost sm tree-toggle`,"aria-expanded":!c,"aria-label":`${r(c?`tagExpand`:`tagCollapse`)}: ${v}`,title:r(c?`tagExpand`:`tagCollapse`),onClick:l,children:(0,q.jsx)(`span`,{"aria-hidden":`true`,children:c?`▸`:`▾`})}):(0,q.jsx)(`span`,{className:`tree-toggle`,"aria-hidden":`true`}),(0,q.jsx)(`input`,{type:`color`,value:u.color,disabled:!i,onChange:e=>d({...u,color:e.target.value}),"aria-label":`${r(`colour`)}: ${v}`,className:`swatch`}),(0,q.jsx)(`input`,{className:`field fold-name`,style:{width:160},value:u.kind===`status`?v:u.name,onChange:e=>d({...u,name:e.target.value}),"aria-label":r(`name`),disabled:!i||u.kind===`status`}),u.kind!==`status`&&(0,q.jsx)(We,{tag:e,all:n,value:u.parent_id??``,disabled:!i,label:`${r(`tagParent`)}: ${v}`,onChange:e=>d({...u,parent_id:e||null})}),(0,q.jsx)(`input`,{className:`field`,style:{width:130},value:u.group??``,placeholder:r(`group`),disabled:!i,onChange:e=>d({...u,group:e.target.value}),"aria-label":`${r(`group`)}: ${v}`}),(0,q.jsx)(`select`,{className:`field`,style:{width:170},value:u.matching??`auto`,disabled:!i,onChange:e=>d({...u,matching:e.target.value}),"aria-label":`${r(`matching`)}: ${v}`,children:He.map(([e,t])=>(0,q.jsx)(`option`,{value:e,children:r(t)},e))}),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:u.match??``,placeholder:u.matching===`regex`?r(`regexExample`):r(`wordsExample`),onChange:e=>d({...u,match:e.target.value}),"aria-label":`${r(`matchWords`)}: ${v}`,disabled:!i||u.matching===`auto`||u.matching===`none`}),(0,q.jsx)(`span`,{className:`muted small count-col`,title:y===(e.count??0)?void 0:r(`tagCountDirect`,e.count??0),children:r(`count`,y)}),(0,q.jsx)(J,{open:f||_,label:v,onClick:()=>p(!f)}),i&&(0,q.jsx)(`button`,{className:`btn`,disabled:!_||h,onClick:()=>g(async()=>{await D.updateTag(u.id,{name:u.name,color:u.color,group:u.group??``,matching:u.matching,match:u.match??``,...u.parent_id===e.parent_id?{}:{parent_id:u.parent_id??``}}),t(),o(`tags`,`docs`)},r(`saved`)),children:r(`save`)}),i&&e.kind!==`status`&&(0,q.jsx)(Ue,{kind:`tags`,item:e,label:e.name,others:n.filter(t=>t.id!==e.id&&t.kind!==`status`),onDone:t})]})}function Ke({tags:e,edit:t,onSaved:n,hidden:r}){let[i,a]=(0,K.useState)(fe),o=e=>a(t=>{let n=new Set(t);return n.has(e)?n.delete(e):n.add(e),ne(n),n}),s=te(k(e,r),i);return(0,q.jsx)(q.Fragment,{children:s.map(({tag:r,depth:a,children:s})=>(0,q.jsx)(Ge,{tag:r,all:e,onSaved:n,edit:t,depth:a,kids:s,collapsed:i.has(r.id),onToggle:()=>o(r.id)},r.id+r.name+r.group+r.matching+r.match+r.color+r.count+r.count_tree+r.parent_id))})}function qe({kind:e,item:t,all:n,onSaved:i,edit:a}){let[s,c]=(0,K.useState)(t),[l,u]=(0,K.useState)(!1),[d,f]=m(),p=JSON.stringify(s)!==JSON.stringify(t);return U(p),(0,q.jsxs)(`div`,{className:`row list-row fold-row ${l||p?`open`:``}`,children:[(0,q.jsx)(`input`,{className:`field fold-name`,style:{width:220},value:s.name,disabled:!a,onChange:e=>c({...s,name:e.target.value}),"aria-label":r(`name`)}),e===`doc-types`&&(0,q.jsx)(`span`,{className:`mono small muted`,style:{width:110},title:r(`code`),children:s.code}),(0,q.jsx)(`select`,{className:`field`,style:{width:170},value:s.matching,disabled:!a,onChange:e=>c({...s,matching:e.target.value}),"aria-label":`${r(`matching`)}: ${t.name}`,children:He.map(([e,t])=>(0,q.jsx)(`option`,{value:e,children:r(t)},e))}),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:s.match??``,placeholder:s.matching===`regex`?r(`regexExample`):r(`wordsExample`),onChange:e=>c({...s,match:e.target.value}),"aria-label":`${r(`matchWords`)}: ${t.name}`,disabled:!a||s.matching===`auto`||s.matching===`none`}),(0,q.jsx)(`span`,{className:`muted small count-col`,children:r(`count`,t.count??0)}),(0,q.jsx)(J,{open:l||p,label:t.name,onClick:()=>u(!l)}),a&&(0,q.jsx)(`button`,{className:`btn`,disabled:!p||d,onClick:()=>f(async()=>{await D.updateNamed(e,s.id,{name:s.name,matching:s.matching,match:s.match??``}),i(),o(`tags`,`docs`)},r(`saved`)),children:r(`save`)}),a&&(0,q.jsx)(Ue,{kind:e,item:t,label:t.name,others:n.filter(e=>e.id!==t.id),onDone:i})]})}var Je=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`space_id`,`spaces`],[`text`,`f_text`]];function Ye({edit:e}){let[n,i]=(0,K.useState)(null),[a,o]=(0,K.useState)({start:0,count:27,skip:0,range:``}),s=g(async()=>{let[e,n]=await Promise.all([t.get(`/paper`),t.get(`/paper/boxes`)]);return i(e),o(t=>({...t,start:((e.ranges??[]).find(e=>e.id===t.range)??(e.ranges??[]).find(e=>e.default))?.next_number??e.next_asn})),n.items??[]},[]),[c,l]=m(),u=()=>n&&l(async()=>{await t.post(`/paper`,{prefix:n.prefix,digits:n.digits,per_folder:n.per_folder,location:n.location,layout:n.layout,keep_years:n.keep_years,mode:n.mode,box_year:n.box_year,box_type:n.box_type,rules:n.rules.filter(e=>e.box.trim()),fallback:n.fallback}),s.reload()},r(`saved`));return(0,q.jsx)(z,{state:s,children:t=>n?(()=>{let l=(t,r,a=90)=>(0,q.jsxs)(`label`,{className:`f`,children:[r,(0,q.jsx)(`input`,{className:`field`,type:`number`,disabled:!e,style:{width:a},value:Number(n[t]),onChange:e=>i({...n,[t]:Number(e.target.value)})})]});return(0,q.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`paperHint`)}),(0,q.jsx)(`div`,{className:`small`,children:r(`paperNext`,n.next_asn,n.papers)}),(0,q.jsxs)(`fieldset`,{className:`card row plain-fieldset`,disabled:!e,style:{alignItems:`flex-end`},children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperPrefix`),(0,q.jsx)(`input`,{className:`field`,style:{width:90},value:n.prefix,onChange:e=>i({...n,prefix:e.target.value})})]}),l(`digits`,r(`paperDigits`),70),l(`per_folder`,r(`paperPerFolder`)),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`paperPattern`),(0,q.jsx)(`input`,{className:`field`,value:n.location,onChange:e=>i({...n,location:e.target.value})})]}),l(`keep_years`,r(`paperKeepYears`),70),e&&(0,q.jsx)(`button`,{className:`btn primary`,disabled:c,onClick:u,children:r(`save`)})]}),(0,q.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!e,style:{gap:10},children:[(0,q.jsx)(`b`,{children:r(`boxMode`)}),(0,q.jsx)(`div`,{className:`row`,children:[`single`,`year`,`type`,`rules`].map(e=>(0,q.jsx)(`button`,{type:`button`,"aria-pressed":n.mode===e,className:`btn sm ${n.mode===e?`primary`:`ghost`}`,onClick:()=>i({...n,mode:e}),children:r(`box_${e}`)},e))}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`box_${n.mode}_hint`)}),n.mode===`year`&&(0,q.jsxs)(`label`,{className:`f`,children:[r(`boxName`),(0,q.jsx)(`input`,{className:`field`,value:n.box_year,onChange:e=>i({...n,box_year:e.target.value})})]}),n.mode===`type`&&(0,q.jsxs)(`label`,{className:`f`,children:[r(`boxName`),(0,q.jsx)(`input`,{className:`field`,value:n.box_type,onChange:e=>i({...n,box_type:e.target.value})})]}),n.mode===`rules`&&(0,q.jsxs)(q.Fragment,{children:[n.rules.map((e,t)=>{let a=e.conditions[0]??{field:`tag`,op:`has`,value:``},o=(e,r)=>i({...n,rules:n.rules.map((n,i)=>i===t?{...n,...e,conditions:[{...a,...r}]}:n)});return(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`span`,{className:`small muted`,style:{width:40},children:r(`when`)}),(0,q.jsx)(`select`,{className:`field`,style:{width:160},value:a.field,"aria-label":r(`field`),onChange:e=>o({},{field:e.target.value,op:e.target.value===`tag`?`has`:e.target.value===`text`?`contains`:`is`}),children:Je.map(([e,t])=>(0,q.jsx)(`option`,{value:e,children:r(t)},e))}),(0,q.jsx)(`span`,{className:`small`,children:r(`op_${a.op}`)}),(0,q.jsx)(`input`,{className:`field`,style:{width:180},value:String(a.value??``),onChange:e=>o({},{value:e.target.value}),"aria-label":r(`value`)}),(0,q.jsx)(`span`,{className:`small`,"aria-hidden":`true`,children:`→`}),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:e.box,placeholder:r(`boxExample`),onChange:e=>o({box:e.target.value}),"aria-label":r(`boxName`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn icon sm ghost`,"aria-label":r(`remove`),onClick:()=>i({...n,rules:n.rules.filter((e,n)=>n!==t)}),children:`×`})]},t)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsxs)(`button`,{type:`button`,className:`btn sm ghost`,onClick:()=>i({...n,rules:[...n.rules,{box:``,conditions:[{field:`tag`,op:`has`,value:``}]}]}),children:[`+ `,r(`boxRule`)]}),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`boxFallback`),(0,q.jsx)(`input`,{className:`field`,value:n.fallback,onChange:e=>i({...n,fallback:e.target.value})})]})]})]}),e&&(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{type:`button`,className:`btn primary`,disabled:c,onClick:u,children:r(`save`)})})]}),t.length>0&&(0,q.jsx)(`div`,{className:`acc-grid`,children:t.map(e=>(0,q.jsxs)(C,{className:`card acc`,to:`/documents?place=${encodeURIComponent(e.place)}`,style:{minHeight:0,textDecoration:`none`},children:[(0,q.jsxs)(`b`,{children:[`📦 `,e.place]}),(0,q.jsxs)(`span`,{className:`small muted`,children:[r(`count`,e.papers),` · `,e.first_label??e.first_asn,`–`,e.last_label??e.last_asn]})]},e.place+(e.range_id??``)))}),(0,q.jsx)(ze,{edit:e,ranges:n.ranges??[],onSaved:s.reload}),(0,q.jsxs)(`div`,{className:`card row`,style:{alignItems:`flex-end`},children:[(n.ranges??[]).length>1&&(0,q.jsxs)(`label`,{className:`f`,children:[r(`asnRange`),(0,q.jsx)(`select`,{className:`field`,value:a.range,onChange:e=>{let t=n.ranges.find(t=>t.id===e.target.value);o({...a,range:e.target.value,start:t?.next_number??n.next_asn})},children:n.ranges.map(e=>(0,q.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`paperSheet`),(0,q.jsx)(`select`,{className:`field`,value:n.layout,onChange:e=>i({...n,layout:e.target.value}),children:Object.entries(n.layouts).map(([e,t])=>(0,q.jsx)(`option`,{value:e,children:t},e))})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperFrom`),(0,q.jsx)(`input`,{className:`field`,type:`number`,style:{width:100},value:a.start,onChange:e=>o({...a,start:Number(e.target.value)})})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperCount`),(0,q.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:a.count,onChange:e=>o({...a,count:Number(e.target.value)})})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperSkip`),(0,q.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:a.skip,onChange:e=>o({...a,skip:Number(e.target.value)})})]}),(0,q.jsxs)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:`/api/v1/paper/labels.pdf?start=${a.start}&count=${a.count}&skip=${a.skip}&layout=${n.layout}${a.range?`&range_id=${a.range}`:``}`,children:[`🏷 `,r(`paperPrint`)]})]}),(0,q.jsx)(Xe,{ranges:n.ranges??[],next:n.next_asn}),(0,q.jsx)(Ze,{})]})})():null})}function Xe({ranges:e,next:t}){let[n,i]=(0,K.useState)(()=>Y.includes(f())?f():`en`),[o,s]=(0,K.useState)(``),[c,l]=(0,K.useState)(t),[u,d]=(0,K.useState)(10),p=`/api/v1/paper/asn-sheets.pdf?start=${c}&count=${u}&lang=${n}${o?`&range_id=${o}`:``}`;return(0,q.jsxs)(`div`,{className:`card col`,children:[(0,q.jsxs)(`b`,{children:[`📄 `,r(`asnSheetTitle`)]}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`asnSheetHint`)}),(0,q.jsxs)(`div`,{className:`row`,style:{alignItems:`flex-end`},children:[e.length>1&&(0,q.jsxs)(`label`,{className:`f`,children:[r(`asnRange`),(0,q.jsx)(`select`,{className:`field`,value:o,onChange:n=>{let r=e.find(e=>e.id===n.target.value);s(n.target.value),l(r?.next_number??t)},children:e.map(e=>(0,q.jsxs)(`option`,{value:e.default?``:e.id,children:[e.name,` (`,e.example,`)`]},e.id))})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperFrom`),(0,q.jsx)(`input`,{className:`field`,type:`number`,min:1,style:{width:100},value:c,onChange:e=>l(Number(e.target.value))})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`paperCount`),(0,q.jsx)(`input`,{className:`field`,type:`number`,min:1,max:200,style:{width:90},value:u,onChange:e=>d(Number(e.target.value))})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`language`),(0,q.jsx)(`select`,{className:`field`,style:{width:160},value:n,onChange:e=>i(e.target.value),children:Y.map(e=>(0,q.jsx)(`option`,{value:e,children:a(e)},e))})]}),(0,q.jsx)(`a`,{className:`btn primary`,target:`_blank`,rel:`noreferrer`,href:p,"data-testid":`asn-sheets`,onClick:()=>setTimeout(()=>l(e=>e+u),0),children:r(`asnSheetPrint`)})]})]})}function Ze(){let[e,t]=(0,K.useState)(()=>Y.includes(f())?f():`en`);return(0,q.jsxs)(`div`,{className:`card col`,children:[(0,q.jsxs)(`b`,{children:[`✂ `,r(`sepTitle`)]}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`sepHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`select`,{className:`field`,style:{width:160},value:e,onChange:e=>t(e.target.value),"aria-label":r(`language`),children:Y.map(e=>(0,q.jsx)(`option`,{value:e,children:a(e)},e))}),(0,q.jsx)(`a`,{className:`btn`,target:`_blank`,rel:`noreferrer`,href:E(e),children:r(`sepPrint`)})]})]})}var Y=[`de`,`en`,`fr`,`es`,`it`,`zh`,`ja`];function Qe(){let e=u(),t=B(),n=H(t),[i,a]=(0,K.useState)(`tags`),[s,c]=(0,K.useState)({name:``,group:``,parent:``}),l=g(async()=>{let[e,t,n]=await Promise.all([D.tags(),D.correspondents(),D.docTypes()]);return{tags:e.items,corrs:t.items,types:n.items}},[],[`tags`]),[d,f]=m();(0,K.useEffect)(()=>c({name:``,group:``,parent:``}),[i]);let p=()=>s.name.trim()&&f(async()=>{i===`tags`?await D.createTag({name:s.name.trim(),group:s.group||null,parent_id:s.parent||null}):await D.createNamed(i,{name:s.name.trim()}),c({name:``,group:``,parent:``}),l.reload(),o(`tags`)}),h=l.data,_=[[`tags`,`tags`,h?.tags.length??0],[`correspondents`,`correspondents`,h?.corrs.length??0],[`doc-types`,`docTypes`,h?.types.length??0],[`fields`,`cfTitle`,0],[`ai-hints`,`ahTitle`,0],[`paper`,`paper`,0]];return(0,q.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`filingHint`)}),!n&&(0,q.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:r(`sharedAdminOnly`)}),(0,q.jsx)(`div`,{className:`row filing-tabs`,role:`tablist`,children:_.map(([e,t,n])=>(0,q.jsxs)(`button`,{role:`tab`,"aria-selected":i===e,className:`btn ${i===e?`primary`:`ghost`}`,onClick:()=>a(e),children:[r(t),` `,e!==`paper`&&e!==`fields`&&e!==`ai-hints`&&(0,q.jsx)(`span`,{className:`small`,children:n})]},e))}),i===`paper`?(0,q.jsx)(Ye,{edit:n}):i===`fields`?(0,q.jsx)(Le,{edit:n}):i===`ai-hints`?(0,q.jsx)(Ve,{edit:n}):(0,q.jsxs)(q.Fragment,{children:[n&&(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),p()},children:[(0,q.jsx)(`input`,{className:`field grow`,value:s.name,onChange:e=>c({...s,name:e.target.value}),placeholder:r(i===`tags`?`addTag`:i===`correspondents`?`newCorrespondent`:`newDocType`),"aria-label":r(`name`)}),i===`tags`&&(0,q.jsx)(`input`,{className:`field`,style:{width:160},value:s.group,placeholder:r(`group`),onChange:e=>c({...s,group:e.target.value}),"aria-label":r(`group`)}),i===`tags`&&h&&(0,q.jsx)(We,{tag:null,all:h.tags,value:s.parent,label:r(`tagParent`),onChange:e=>c({...s,parent:e})}),(0,q.jsx)(`button`,{className:`btn`,disabled:d||!s.name.trim(),children:r(`create`)})]}),(0,q.jsx)(z,{state:l,children:t=>{let a=i===`correspondents`?t.corrs:t.types;return(0,q.jsxs)(`div`,{className:`card col list-card`,children:[i===`tags`&&(0,q.jsx)(`p`,{className:`small muted tag-tree-hint`,children:r(`tagTreeHint`)}),i===`tags`?(0,q.jsx)(Ke,{tags:t.tags,edit:n,onSaved:l.reload,hidden:e}):a.filter(t=>!e.has(t.id)).map(e=>(0,q.jsx)(qe,{kind:i,item:e,all:a,onSaved:l.reload,edit:n},e.id+e.name+e.matching+e.match+e.count)),(i===`tags`?t.tags:a).length===0&&(0,q.jsx)(`p`,{className:`muted`,children:r(`empty`)})]})}})]})]})}var $e={tag:`rv3LearnedKindTag`,correspondent:`rv3LearnedKindCorrespondent`,doc_type:`rv3LearnedKindType`},X=e=>e.kind===`doc_type`?ye(e.name,e.name):e.name;function et({items:e,onForget:t,hidden:n}){let i=e.filter(e=>!n.has(`lv:${e.id}`));return i.length?(0,q.jsx)(`ul`,{className:`plain-list`,children:i.map(e=>(0,q.jsxs)(`li`,{className:`row small nowrap`,children:[(0,q.jsxs)(`span`,{className:`grow break`,children:[`„`,e.variant,`“ → `,(0,q.jsx)(`b`,{children:e.name}),` · `,e.count>0?r(`rv3LearnedAssigned`,e.count):r(`rv3LearnedSentBack`,-e.count),` · `,e.sure?r(`rv3LearnedSure`):r(`rv3LearnedCandidate`)]}),(0,q.jsx)(`button`,{className:`btn icon sm ghost danger`,"aria-label":`${r(`remove`)}: ${e.variant}`,title:r(`remove`),onClick:()=>t(e),children:`×`})]},e.id))}):(0,q.jsx)(`div`,{className:`small muted`,children:r(`rv3LearnedNone`)})}function tt({sp:e,reload:t,hidden:n}){let a=(e,n,r)=>c(e,n,async()=>{await r(),o(`docs`),t()}),s=t=>a(r(`rv3LearnedResetToast`,e.name),`lr:${e.space_id}:${t}`,()=>D.resetLearned(e.space_id,t)),l=t=>n.has(`lr:${e.space_id}:${t}`),u=l(`suggestions`)?[]:e.suggestions.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),d=l(`costs`)?[]:e.costs.filter(t=>!n.has(`le:${e.space_id}:${t.key}`)),f=e=>i(`obCat_${e.category}`)??e.name;return(0,q.jsxs)(`div`,{className:`card col`,style:{gap:10},children:[(0,q.jsxs)(`h3`,{style:{margin:0},children:[e.name,` `,(0,q.jsx)(`span`,{className:`small muted`,children:r(e.kind===`personal`?`rv3LearnedPersonal`:`rv3LearnedEntity`)})]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`b`,{className:`grow`,children:r(`rv3LearnedSuggestions`)}),u.length>0&&(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>s(`suggestions`),children:r(`rv3LearnedReset`)})]}),u.length===0?(0,q.jsx)(`div`,{className:`small muted`,children:r(`rv3LearnedNone`)}):(0,q.jsx)(`div`,{className:`table-wrap`,children:(0,q.jsxs)(`table`,{className:`data-table small card-table`,children:[(0,q.jsx)(`thead`,{children:(0,q.jsxs)(`tr`,{children:[(0,q.jsx)(`th`,{children:r(`rv3LearnedEntry`)}),(0,q.jsx)(`th`,{children:r(`rv3LearnedWords`)}),(0,q.jsx)(`th`,{children:r(`rv3LearnedCounts`)}),(0,q.jsx)(`th`,{})]})}),(0,q.jsx)(`tbody`,{children:u.map(t=>(0,q.jsxs)(`tr`,{id:t.key,children:[(0,q.jsxs)(`td`,{children:[(0,q.jsx)(`b`,{children:X(t)}),(0,q.jsx)(`div`,{className:`muted`,children:r($e[t.kind])})]}),(0,q.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,q.jsxs)(`td`,{children:[r(`rv3LearnedFrom`,t.documents),(0,q.jsx)(`br`,{}),r(`rv3LearnedUsed`,t.used),t.last_used?` · ${be(t.last_used)}`:``,(0,q.jsx)(`br`,{}),r(`rv3LearnedCorrected`,t.corrected)]}),(0,q.jsx)(`td`,{children:(0,q.jsx)(`button`,{className:`btn icon sm ghost danger`,"aria-label":`${r(`remove`)}: ${X(t)}`,title:r(`remove`),onClick:()=>a(r(`rv3LearnedForgotToast`,X(t)),`le:${e.space_id}:${t.key}`,()=>D.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`b`,{className:`grow`,children:r(`rv3LearnedVariants`)}),e.variants.length>0&&!l(`variants`)&&(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>s(`variants`),children:r(`rv3LearnedReset`)})]}),(0,q.jsx)(et,{items:l(`variants`)?[]:e.variants,hidden:n,onForget:e=>a(r(`rv3LearnedForgotToast`,e.variant),`lv:${e.id}`,()=>D.forgetVariant(e.id))}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`b`,{className:`grow`,children:r(`obLearned`)}),d.length>0&&(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>s(`costs`),children:r(`rv3LearnedReset`)})]}),d.length===0?(0,q.jsx)(`div`,{className:`small muted`,children:r(`rv3LearnedNone`)}):(0,q.jsx)(`div`,{className:`table-wrap`,children:(0,q.jsxs)(`table`,{className:`data-table small card-table`,children:[(0,q.jsx)(`thead`,{children:(0,q.jsxs)(`tr`,{children:[(0,q.jsx)(`th`,{children:r(`obCategory`)}),(0,q.jsx)(`th`,{children:r(`rv3LearnedWords`)}),(0,q.jsx)(`th`,{children:r(`rv3LearnedCounts`)}),(0,q.jsx)(`th`,{})]})}),(0,q.jsx)(`tbody`,{children:d.map(t=>(0,q.jsxs)(`tr`,{id:t.key,children:[(0,q.jsxs)(`td`,{children:[(0,q.jsx)(`b`,{children:f(t)}),(0,q.jsx)(`div`,{className:`muted`,children:Se(t.kind,t.kind_name)})]}),(0,q.jsx)(`td`,{className:`break`,children:t.words.join(`, `)}),(0,q.jsxs)(`td`,{children:[r(`obLearnedFrom`,t.documents),(0,q.jsx)(`br`,{}),r(`rv3LearnedCorrected`,t.corrected)]}),(0,q.jsx)(`td`,{children:(0,q.jsx)(`button`,{className:`btn icon sm ghost danger`,"aria-label":`${r(`remove`)}: ${f(t)}`,title:r(`remove`),onClick:()=>a(r(`rv3LearnedForgotToast`,f(t)),`le:${e.space_id}:${t.key}`,()=>D.forgetLearned(e.space_id,t.key)),children:`×`})})]},t.key))})]})})]})}function nt(){let e=g(()=>D.learned(),[],[`docs`]),t=u(),{hash:n}=x();return(0,K.useEffect)(()=>{n&&e.data&&document.getElementById(decodeURIComponent(n.slice(1)))?.scrollIntoView({block:`center`})},[n,e.data]),(0,q.jsxs)(`section`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`div`,{className:`small muted`,children:r(`rv3LearnedHint`)}),(0,q.jsx)(z,{state:e,children:n=>(0,q.jsxs)(q.Fragment,{children:[n.spaces.map(n=>(0,q.jsx)(tt,{sp:n,reload:e.reload,hidden:t},n.space_id)),n.all_variants&&(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,q.jsx)(`b`,{children:r(`rv3LearnedAllVariants`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`rv3LearnedAllVariantsHint`)}),(0,q.jsx)(et,{items:n.all_variants,hidden:t,onForget:t=>c(r(`rv3LearnedForgotToast`,t.variant),`lv:${t.id}`,async()=>{await D.forgetVariant(t.id),e.reload()})})]}),(0,q.jsxs)(`div`,{className:`card col small`,style:{gap:4},children:[(0,q.jsx)(`b`,{children:r(`rv3LearnedRules`)}),(0,q.jsxs)(`span`,{className:`muted`,children:[r(`rv3LearnedRulesHint`),` `,(0,q.jsx)(C,{to:`/settings/filing`,children:r(`filing`)})]})]})]})})]})}function rt(){let e=g(()=>F.connection(),[]);return(0,q.jsx)(z,{state:e,children:t=>(0,q.jsx)(it,{c:t,onSaved:t=>{e.setData(t),ie()}},`${t.base_url??``}${t.hook}`)})}function it({c:e,onSaved:t}){let[n,a]=(0,K.useState)({base_url:e.base_url??``,token:``,project:e.default_project_id??``,docs_url:e.docs_url_fixed?``:e.docs_url??location.origin,done_tag:!!e.done_tag,hook_secret:``}),[o,s]=(0,K.useState)(null),[c,u]=m();(0,K.useEffect)(()=>{e.connected&&F.check().then(s).catch(()=>void 0)},[e.connected]);let d=t=>o?.projects.find(e=>e.id===t)?.name??(t===e.default_project_id?e.default_project_name:null)??null,f=()=>u(async()=>{t(await F.connect({base_url:e.base_url_fixed?``:n.base_url.trim(),token:n.token.trim()||void 0,default_project_id:n.project||null,default_project_name:n.project?d(n.project):null,docs_url:e.docs_url_fixed?void 0:n.docs_url.trim()||null,done_tag:n.done_tag,hook_secret:n.hook_secret.trim()||void 0}))},r(`saved`)),h=()=>u(async()=>s(await F.check())),g=async()=>{await I(r(`otDisconnectAsk`),{text:r(`otDisconnectHint`),ok:r(`otDisconnect`),danger:!0})&&await u(async()=>{await F.disconnect(),t({connected:!1,hook:`off`})},r(`otDisconnected`))},_=e=>{navigator.clipboard?.writeText(e).then(()=>l(r(`copied`))).catch(()=>void 0)},v=o?.projects??(e.default_project_id?[{id:e.default_project_id,name:e.default_project_name}]:[]);return(0,q.jsxs)(`section`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`otIntro`)}),(0,q.jsxs)(`form`,{className:`card col`,style:{gap:10},onSubmit:e=>{e.preventDefault(),f()},children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`otAddress`),e.base_url_fixed?(0,q.jsx)(`input`,{className:`field`,value:e.base_url??``,readOnly:!0,"aria-describedby":`ot-address-fixed`}):(0,q.jsx)(`input`,{className:`field`,type:`url`,required:!0,placeholder:`https://todo.example.com`,value:n.base_url,onChange:e=>a({...n,base_url:e.target.value}),autoComplete:`off`})]}),e.base_url_fixed&&(0,q.jsx)(`div`,{id:`ot-address-fixed`,className:`small muted`,children:r(`otAddressFixed`)}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`otToken`),(0,q.jsx)(`input`,{className:`field mono`,type:`password`,autoComplete:`new-password`,value:n.token,required:!e.connected,placeholder:e.connected?r(`otTokenKeep`):`ot_…`,onChange:e=>a({...n,token:e.target.value})})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`otTokenHint`)}),e.connected&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`otDefaultProject`),(0,q.jsxs)(`select`,{className:`field`,value:n.project,onChange:e=>a({...n,project:e.target.value}),children:[(0,q.jsx)(`option`,{value:``,children:r(`otInbox`)}),v.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name??`${r(`otEncryptedTitle`)} ${e.id.slice(0,8)}`},e.id))]})]}),(0,q.jsxs)(`label`,{className:`row small`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:n.done_tag,onChange:e=>a({...n,done_tag:e.target.checked})}),r(`otDoneTag`)]})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`otDocsUrl`),e.docs_url_fixed?(0,q.jsx)(`input`,{className:`field`,value:e.docs_url??``,readOnly:!0,"aria-describedby":`ot-docs-fixed`}):(0,q.jsx)(`input`,{className:`field`,type:`url`,value:n.docs_url,onChange:e=>a({...n,docs_url:e.target.value})})]}),e.docs_url_fixed&&(0,q.jsx)(`div`,{id:`ot-docs-fixed`,className:`small muted`,children:r(`otDocsUrlFixed`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn primary`,disabled:c,children:e.connected?r(`save`):r(`otConnect`)}),e.connected&&(0,q.jsx)(`button`,{type:`button`,className:`btn`,disabled:c,onClick:()=>void h(),children:r(`otCheck`)}),(0,q.jsx)(`div`,{className:`grow`}),e.connected&&(0,q.jsx)(`button`,{type:`button`,className:`btn danger`,disabled:c,onClick:()=>void g(),children:r(`otDisconnect`)})]}),e.connected&&(0,q.jsxs)(`div`,{className:`small`,role:`status`,children:[r(`otCheckOk`,(o?.account??e.account)||`–`,(o?.server_version??e.server_version)||`–`),e.checked_at&&(0,q.jsxs)(`span`,{className:`muted`,children:[` · `,p(e.checked_at)]})]}),(o?.encrypted??e.encrypted)&&(0,q.jsx)(`div`,{className:`small warn-text`,role:`note`,children:r(`otEncrypted`)}),e.last_error&&(0,q.jsx)(`div`,{className:`small warn-text`,role:`alert`,children:e.last_error})]}),e.connected&&(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,q.jsx)(`b`,{children:r(`otHook`)}),(0,q.jsxs)(`div`,{className:`small`,children:[r(e.hook===`auto`?`otHookAuto`:e.hook===`manual`?`otHookManual`:`otHookOff`),e.hook_seen_at&&(0,q.jsxs)(`span`,{className:`muted`,children:[` · `,r(`otHookSeen`,p(e.hook_seen_at))]})]}),e.hook_note&&(0,q.jsx)(`div`,{className:`small warn-text`,role:`note`,children:i(`otHookNote_${e.hook_note}`)??i(`errCode_${e.hook_note}`)??e.hook_note}),e.hook!==`auto`&&e.hook_url&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`div`,{className:`small muted`,children:r(`otHookManualHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field mono grow`,readOnly:!0,value:e.hook_url,"aria-label":r(`otHookUrl`),onFocus:e=>e.target.select()}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>_(e.hook_url),children:r(`copy`)})]}),(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),f()},children:[(0,q.jsx)(`input`,{className:`field mono grow`,type:`password`,autoComplete:`off`,placeholder:`whsec_…`,"aria-label":r(`otHookSecret`),value:n.hook_secret,onChange:e=>a({...n,hook_secret:e.target.value})}),(0,q.jsx)(`button`,{className:`btn sm`,disabled:c||!n.hook_secret.trim(),children:r(`save`)})]})]})]})]})}var at=[[`mail`,`address`,`address`],[`telegram`,`chat_id`,`chatId`],[`whatsapp`,`phone`,`phone`],[`ntfy`,`url`,`url`],[`webhook`,`url`,`url`]],ot=[`telegram`,`whatsapp`,`ntfy`,`webhook`];function st(e){let t=atob(e.replace(/-/g,`+`).replace(/_/g,`/`)+`=`.repeat((4-e.length%4)%4));return Uint8Array.from(t,e=>e.charCodeAt(0))}async function ct(e){if(!(`serviceWorker`in navigator)||!(`PushManager`in window))throw Error(r(`pushNeedsHttps`));if(await Notification.requestPermission()!==`granted`)throw Error(r(`pushDenied`));let t=await navigator.serviceWorker.ready,n=await t.pushManager.getSubscription()??await t.pushManager.subscribe({userVisibleOnly:!0,applicationServerKey:st(e).slice().buffer});await D.saveChannel({kind:`push`,name:navigator.userAgent.includes(`Mobile`)?r(`devicePhone`):r(`deviceBrowser`),config:{subscription:n.toJSON()}})}function lt(){let e=g(()=>D.channels(),[]),t=H(B()),[n]=(0,K.useState)(()=>Date.now()),i=u(),[a,o]=(0,K.useState)({kind:`mail`,value:``}),[s,d]=m(),f=at.find(e=>e[0]===a.kind),h=(t,n=r(`saved`))=>d(async()=>{await t(),e.reload()},n);return(0,q.jsx)(z,{state:e,children:({items:u,calendar_url:m,calendar_expires:g,vapid_public_key:_,available:v})=>{let y=m.replace(/^https?:/,`webcal:`),b=u.filter(e=>!i.has(e.id));return(0,q.jsxs)(`div`,{className:`col`,style:{gap:18},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`channelsHint`)}),(0,q.jsxs)(`div`,{className:`card col`,children:[b.length===0&&(0,q.jsx)(`p`,{className:`muted`,style:{margin:0},children:r(`empty`)}),b.map(t=>(0,q.jsxs)(`div`,{className:`row list-row chan-row`,children:[(0,q.jsx)(`b`,{children:r(`ch_${t.kind}`)}),(0,q.jsxs)(`span`,{className:`grow small muted mono break`,children:[t.name,` `,String(t.config.address??t.config.chat_id??t.config.phone??t.config.url??t.config.endpoint_host??``)]}),!v.includes(t.kind)&&(0,q.jsx)(`span`,{className:`chip warn small`,children:r(`notAvailable`)}),t.external&&(0,q.jsxs)(`label`,{className:`row small`,title:r(`externalHint`),children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:t.minimal,disabled:s,onChange:()=>h(()=>D.saveChannel({...t,config:{},minimal:!t.minimal}))}),r(`minimal`)]}),(0,q.jsxs)(`label`,{className:`row small`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:t.enabled,disabled:s,onChange:()=>h(()=>D.saveChannel({...t,config:{},enabled:!t.enabled}))}),r(`on`)]}),(0,q.jsx)(`button`,{className:`btn`,disabled:s,onClick:()=>d(async()=>{let e=await D.testChannel(t.id);l(e.notes.join(`; `)||r(`test`))}),children:r(`test`)}),(0,q.jsx)(`button`,{className:`btn icon ghost danger`,"aria-label":`${r(`remove`)}: ${t.name}`,title:r(`remove`),onClick:()=>c(r(`removedToast`,t.name),t.id,async()=>{await D.deleteChannel(t.id),e.reload()}),children:`×`})]},t.id)),(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),a.value.trim()&&h(async()=>{await D.saveChannel({kind:a.kind,name:a.value.trim(),config:{[f[1]]:a.value.trim()}}),o({...a,value:``})})},children:[(0,q.jsx)(`select`,{className:`field`,style:{width:150},value:a.kind,onChange:e=>o({kind:e.target.value,value:``}),"aria-label":r(`channelKind`),children:at.map(([e])=>(0,q.jsxs)(`option`,{value:e,children:[r(`ch_${e}`),v.includes(e)?``:` (${r(`notAvailable`)})`]},e))}),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:200},value:a.value,onChange:e=>o({...a,value:e.target.value}),placeholder:r(f[2]),"aria-label":r(f[2]),type:a.kind===`mail`?`email`:a.kind===`whatsapp`?`tel`:`text`}),(0,q.jsx)(`button`,{className:`btn`,disabled:s||!a.value.trim(),children:r(`addChannel`)})]}),ot.includes(a.kind)&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`externalHint`)}),(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsxs)(`button`,{className:`btn primary`,disabled:s,onClick:()=>h(()=>ct(_)),children:[`🔔 `,r(`enablePush`)]})})]}),(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsx)(`h2`,{children:r(`calendar`)}),(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`calendarHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:m,"aria-label":r(`calendar`),onFocus:e=>e.target.select()}),(0,q.jsx)(`button`,{className:`btn`,onClick:async()=>{try{await navigator.clipboard.writeText(m),l(r(`copied`))}catch{}},children:r(`copy`)}),(0,q.jsxs)(`a`,{className:`btn primary`,href:y,children:[`📅 `,r(`calendar`)]})]}),(0,q.jsxs)(`div`,{className:`row small`,children:[g&&(new Date(`${g}T12:00:00`).getTime()-n<24192e5?(0,q.jsx)(`span`,{className:`warn-text grow`,role:`note`,children:r(`rvCalendarSoon`,p(g))}):(0,q.jsx)(`span`,{className:`muted grow`,children:r(`calendarExpires`,p(g))})),(0,q.jsx)(`button`,{className:`btn sm ghost`,disabled:s,onClick:async()=>{await I(r(`calendarRenew`),{text:r(`calendarRenewHint`),ok:r(`calendarRenew`)})&&h(()=>D.renewCalendar())},children:r(`calendarRenew`)})]})]}),t&&(0,q.jsx)(de,{})]})}})}var ut={ssl:993,starttls:143,none:143},dt=e=>e instanceof y&&e.code===`password_required`,ft={name:``,host:``,port:``,security:`ssl`,username:``,password:``,folder:`INBOX`,only_keyword:``,interval_min:15,read_only:!0,sync_tags:!0,store_mail:!1,mark_filed:!0,filed_keyword:`DocsFiled`,enabled:!1,tags:``},pt={name:``,kind:`folder`,path:`/consume`,username:``,password:``,recursive:!0,subfolder_tags:!0,tags:``,after:`move`,interval_min:5,enabled:!1,shared_inbox:!1,separator_sheets:!1,drop_blank_pages:!1,client_id:``,tenant:``},mt={folder:`/consume`,webdav:`https://cloud.example.org/remote.php/dav/files/me/Scans/`,m365:``},ht=e=>String(e??``).split(`,`).map(e=>e.trim()).filter(Boolean);function gt({init:e,onSaved:t,onCancel:n}){let[i,a]=(0,K.useState)(e?{...e,password:``,only_keyword:e.only_keyword??``,port:e.port??``,security:e.security||`ssl`,tags:(e.tags??[]).join(`, `)}:{...ft}),[o]=(0,K.useState)(i);U(W(i,o));let[s,c]=m(),[l,u]=(0,K.useState)(!1),d=String(i.security||`ssl`),f=(e,t,n=`text`,r)=>(0,q.jsxs)(`label`,{className:`f`,children:[t,(0,q.jsx)(`input`,{className:`field`,type:n,value:String(i[e]??``),placeholder:r,onChange:t=>a({...i,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),p=(e,t)=>(0,q.jsxs)(`label`,{className:`check`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:!!i[e],onChange:t=>a({...i,[e]:t.target.checked})}),t]});return(0,q.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),c(async()=>{try{await D.saveMailbox({...i,port:i.port?Number(i.port):null,security:d,password:i.password||null,only_keyword:i.only_keyword||null,tags:ht(i.tags)})}catch(e){throw dt(e)?(u(!0),Error(r(`passwordRequired`))):e}t()},r(`saved`))},children:[(0,q.jsxs)(`div`,{className:`kv`,children:[f(`name`,r(`name`)),f(`host`,r(`host`),`text`,r(`hostExample`)),(0,q.jsxs)(`label`,{className:`f`,children:[r(`security`),(0,q.jsxs)(`select`,{className:`field`,value:d,onChange:e=>a({...i,security:e.target.value}),children:[(0,q.jsx)(`option`,{value:`ssl`,children:r(`secSsl`)}),(0,q.jsx)(`option`,{value:`starttls`,children:r(`secStarttls`)}),(0,q.jsx)(`option`,{value:`none`,children:r(`secNone`)})]})]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`port`),(0,q.jsx)(`input`,{className:`field`,type:`number`,min:1,max:65535,value:String(i.port??``),placeholder:String(ut[d]),onChange:e=>a({...i,port:e.target.value})})]}),f(`username`,r(`user`)),f(`password`,r(`password`),`password`,e?r(`passwordKeep`):``),f(`folder`,r(`folder`),`text`,r(`folderExample`)),f(`only_keyword`,r(`onlyKeyword`),`text`,`Docs`),f(`interval_min`,r(`interval`),`number`),f(`filed_keyword`,r(`filedKeyword`)),f(`tags`,r(`tags`),`text`,r(`mailboxTagsExample`))]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`mailboxTagsHint`)}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`folderHint`)}),d===`none`&&(0,q.jsx)(`div`,{className:`small warnbox`,children:r(`secNoneHint`)}),l&&!i.password&&(0,q.jsx)(`div`,{className:`small warn`,role:`alert`,children:r(`passwordRequired`)}),(0,q.jsxs)(`div`,{className:`row`,children:[p(`read_only`,r(`readOnly`)),p(`mark_filed`,r(`markFiled`)),p(`sync_tags`,r(`syncTags`)),p(`store_mail`,r(`storeMail`)),p(`enabled`,r(`enabled`))]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn primary`,disabled:s,children:r(`save`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:n,children:r(`cancel`)})]})]})}function _t({init:e,defaults:t,onSaved:n,onCancel:i}){let[a,o]=(0,K.useState)(e?{...e,password:``,tags:e.tags.join(`, `),client_id:e.m365?.client_id??``,tenant:e.m365?.tenant??``}:{...pt,client_id:t?.client_id??``,tenant:t?.tenant??`common`}),s=a.kind===`m365`,[c]=(0,K.useState)(a);U(W(a,c));let[l,u]=m(),[d,p]=(0,K.useState)(!1),h=(e,t,n=`text`,r)=>(0,q.jsxs)(`label`,{className:`f`,children:[t,(0,q.jsx)(`input`,{className:`field`,type:n,value:String(a[e]??``),placeholder:r,onChange:t=>o({...a,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),g=(e,t)=>(0,q.jsxs)(`label`,{className:`check`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:!!a[e],onChange:t=>o({...a,[e]:t.target.checked})}),t]});return(0,q.jsxs)(`form`,{className:`card col`,onSubmit:e=>{e.preventDefault(),u(async()=>{let e={...a};delete e.m365;try{await D.saveSource({...e,password:a.password||null,tags:String(a.tags??``).split(`,`).map(e=>e.trim()).filter(Boolean),client_id:s?a.client_id:null,tenant:s?a.tenant:null})}catch(e){throw dt(e)?(p(!0),Error(r(`passwordRequired`))):e}n()},r(`saved`))},children:[(0,q.jsxs)(`div`,{className:`kv`,children:[h(`name`,r(`name`)),(0,q.jsxs)(`label`,{className:`f`,children:[r(`kind`),(0,q.jsxs)(`select`,{className:`field`,value:String(a.kind),disabled:!!e,onChange:e=>o({...a,kind:e.target.value,path:mt[e.target.value]??``}),children:[(0,q.jsx)(`option`,{value:`folder`,children:r(`kindFolder`)}),(0,q.jsx)(`option`,{value:`webdav`,children:r(`kindWebdav`)}),(0,q.jsx)(`option`,{value:`m365`,children:r(`m365KindLong`)})]})]}),!s&&h(`path`,a.kind===`webdav`?r(`url`):r(`path`)),s&&h(`client_id`,r(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),s&&h(`tenant`,r(`m365Tenant`),`text`,`common`),h(`tags`,r(`tags`),`text`,r(`sourceTagsExample`)),a.kind===`webdav`&&h(`username`,r(`user`)),a.kind===`webdav`&&h(`password`,r(`password`),`password`,e?r(`passwordKeep`):``),(0,q.jsxs)(`label`,{className:`f`,children:[r(`afterImport`),(0,q.jsxs)(`select`,{className:`field`,value:String(a.after),onChange:e=>o({...a,after:e.target.value}),children:[(0,q.jsx)(`option`,{value:`move`,children:r(`afterMove`)}),(0,q.jsx)(`option`,{value:`delete`,children:r(`afterDelete`)}),(0,q.jsx)(`option`,{value:`keep`,children:r(`afterKeep`)})]})]}),h(`interval_min`,r(`interval`),`number`)]}),d&&!a.password&&(0,q.jsx)(`div`,{className:`small warn`,role:`alert`,children:r(`passwordRequired`)}),s&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`m365FormHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[g(`recursive`,r(`recursive`)),g(`subfolder_tags`,r(`subfolderTags`)),g(`shared_inbox`,r(`grpSourceShared`)),g(`separator_sheets`,r(`sepSource`)),g(`drop_blank_pages`,r(`blankSource`)),g(`enabled`,r(`enabled`))]}),!!a.shared_inbox&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`grpSourceSharedHint`)}),!!a.drop_blank_pages&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`blankSourceHint`)}),!!a.separator_sheets&&(0,q.jsxs)(`div`,{className:`small muted`,children:[r(`sepSourceHint`),` `,(0,q.jsx)(`a`,{href:E(f()),target:`_blank`,rel:`noreferrer`,children:r(`sepPrint`)})]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn primary`,disabled:l,children:r(`save`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:i,children:r(`cancel`)})]})]})}var vt=e=>String(e??``).split(`,`).map(e=>e.trim()).filter(Boolean);function yt({src:e,onChange:t}){let[n,i]=(0,K.useState)(null),[a,o]=m(),s=e.m365;return s?(0,q.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,q.jsxs)(`div`,{className:`row small`,children:[(0,q.jsxs)(`span`,{className:`grow`,children:[s.signed_in?r(`m365SignedInAs`,s.account||`?`):r(`m365NotSignedIn`),s.signed_in&&!s.writes&&e.after!==`keep`?` · ${r(`m365NeedsWrite`)}`:``]}),!s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm primary`,onClick:()=>i(`signin`),children:r(`m365SignIn`)}),s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm`,onClick:()=>i(n===`pick`?null:`pick`),children:r(`m365ChooseFolder`)}),s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm ghost`,disabled:a,onClick:()=>o(async()=>{await D.m365SignOut(e.id),t()},r(`m365SignedOut`)),children:r(`m365SignOut`)})]}),n===`signin`&&(0,q.jsx)(bt,{base:`sources`,id:e.id,onDone:()=>{i(null),t()},onCancel:()=>i(null)}),n===`pick`&&(0,q.jsx)(xt,{src:e,onDone:()=>{i(null),t()}})]}):null}function bt({base:e,id:n,onDone:i,onCancel:a}){let[o,s]=(0,K.useState)(null),[c,u]=(0,K.useState)(`start`),[d,f]=(0,K.useState)(null),p=(0,K.useRef)(void 0),m=(0,K.useRef)(i);return(0,K.useEffect)(()=>{m.current=i}),(0,K.useEffect)(()=>{let i=!0,a=o=>{p.current=window.setTimeout(async()=>{try{let s=await t.post(`/${e}/${n}/m365/poll`);if(!i)return;s.status===`pending`?a(o):s.status===`done`?(l(r(`m365SignedInAs`,(s.source??s.mailbox)?.m365?.account||``)),m.current()):u(s.status)}catch(e){i&&f(e)}},o*1e3)};return t.post(`/${e}/${n}/m365/signin`).then(e=>{i&&(s(e),u(`waiting`),a(Math.max(2,e.interval)))}).catch(e=>{i&&f(e)}),()=>{i=!1,window.clearTimeout(p.current)}},[e,n]),d?(0,q.jsx)(R,{error:d}):(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},role:`status`,children:[!o&&(0,q.jsx)(`span`,{className:`muted`,children:r(`loading`)}),o&&c===`waiting`&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`span`,{children:r(`m365SignInSteps`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`a`,{className:`btn sm`,href:o.verification_uri,target:`_blank`,rel:`noreferrer`,children:o.verification_uri}),(0,q.jsx)(`code`,{className:`mono`,style:{fontSize:`1.3em`,letterSpacing:`0.1em`},children:o.user_code}),(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:async()=>{try{await navigator.clipboard.writeText(o.user_code),l(r(`copied`))}catch{}},children:r(`copy`)})]}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`m365SignInWaiting`)})]}),c===`declined`&&(0,q.jsx)(`span`,{className:`warn-text`,children:r(`m365SignInDeclined`)}),c===`expired`&&(0,q.jsx)(`span`,{className:`warn-text`,children:r(`m365SignInExpired`)}),(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:a,children:r(`cancel`)})})]})}function xt({src:e,onDone:t}){let[n,i]=(0,K.useState)(null),[a,o]=(0,K.useState)(``),[s,c]=m(),l=t=>c(async()=>i(await D.m365Browse(e.id,t)));(0,K.useEffect)(()=>{l(e.m365?.drive_id?{drive_id:e.m365.drive_id,item_id:e.m365.item_id}:{})},[e.id]);let u=n?.drive_id&&n.item_id;return(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),a.trim()&&l({url:a.trim()})},children:[(0,q.jsx)(`input`,{className:`field grow`,value:a,placeholder:`https://contoso.sharepoint.com/sites/Office/Shared Documents/Scans`,"aria-label":r(`m365Address`),onChange:e=>o(e.target.value)}),(0,q.jsx)(`button`,{className:`btn sm`,disabled:s||!a.trim(),children:r(`m365Open`)})]}),n&&!n.drive_id&&(0,q.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,q.jsx)(`b`,{className:`small`,children:r(`m365Drives`)}),n.drives.map(e=>(0,q.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:s,onClick:()=>l({drive_id:e.id}),children:[e.name,e.owner?` · ${e.owner}`:``,` `,(0,q.jsx)(`span`,{className:`muted small`,children:e.kind})]},e.id)),n.drives.length===0&&(0,q.jsx)(`span`,{className:`muted small`,children:r(`m365NoDrives`)})]}),u&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`div`,{className:`row small`,children:[(0,q.jsx)(`b`,{className:`grow break`,children:n.path}),(0,q.jsxs)(`button`,{className:`btn sm ghost`,disabled:s,onClick:()=>l(n.parent_id?{drive_id:n.drive_id,item_id:n.parent_id}:{}),children:[`↑ `,r(`m365Up`)]}),(0,q.jsx)(`button`,{className:`btn sm primary`,disabled:s,onClick:()=>c(async()=>{await D.m365Folder(e.id,n.drive_id,n.item_id),t()},r(`saved`)),children:r(`m365UseFolder`)})]}),(0,q.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n.folders.map(e=>(0,q.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:s,onClick:()=>l({drive_id:n.drive_id,item_id:e.id}),children:[`📁 `,e.name]},e.id)),n.folders.length===0&&(0,q.jsx)(`span`,{className:`muted small`,children:r(`m365NoFolders`)})]})]})]})}var St=e=>Object.entries(e).map(([e,t])=>`${e} = ${t}`).join(`
`),Ct=e=>Object.fromEntries(e.split(`
`).map(e=>e.split(`=`)).filter(e=>e[0]?.trim()).map(e=>[e[0].trim(),(e[1]??``).trim()]));function wt({init:e,defaults:t,onSaved:n,onCancel:i}){let a=e?.m365,[o,s]=(0,K.useState)({name:e?.name??`Outlook`,client_id:a?.client_id??t?.client_id??``,tenant:a?.tenant??t?.tenant??`common`,after:a?.after??`keep`,move_to:a?.move_to??`Docs-abgelegt`,category:a?.category??`Docs`,only_category:a?.only_category??``,categories:St(a?.categories??{}),sync_tags:e?.sync_tags??!0,store_mail:e?.store_mail??!1,interval_min:e?.interval_min??15,enabled:e?.enabled??!1,tags:(e?.tags??[]).join(`, `)}),[c]=(0,K.useState)(o);U(W(o,c));let[l,u]=m(),d=(e,t,n=`text`,r)=>(0,q.jsxs)(`label`,{className:`f`,children:[t,(0,q.jsx)(`input`,{className:`field`,type:n,value:String(o[e]??``),placeholder:r,onChange:t=>s({...o,[e]:n===`number`?Number(t.target.value):t.target.value})})]}),f=(e,t)=>(0,q.jsxs)(`label`,{className:`check`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:!!o[e],onChange:t=>s({...o,[e]:t.target.checked})}),t]});return(0,q.jsxs)(`form`,{className:`card col`,onSubmit:t=>{t.preventDefault(),u(async()=>{await D.saveM365Mailbox({...o,id:e?.id??null,only_category:String(o.only_category||``)||null,categories:Ct(String(o.categories??``)),tags:vt(o.tags)}),n()},r(`saved`))},children:[(0,q.jsxs)(`div`,{className:`kv`,children:[d(`name`,r(`name`)),d(`client_id`,r(`m365ClientId`),`text`,`00000000-0000-0000-0000-000000000000`),d(`tenant`,r(`m365Tenant`),`text`,`common`),(0,q.jsxs)(`label`,{className:`f`,children:[r(`m365MailAfter`),(0,q.jsxs)(`select`,{className:`field`,value:String(o.after),onChange:e=>s({...o,after:e.target.value}),children:[(0,q.jsx)(`option`,{value:`keep`,children:r(`m365MailAfterKeep`)}),(0,q.jsx)(`option`,{value:`move`,children:r(`m365MailAfterMove`)}),(0,q.jsx)(`option`,{value:`read`,children:r(`m365MailAfterRead`)}),(0,q.jsx)(`option`,{value:`category`,children:r(`m365MailAfterCategory`)})]})]}),o.after===`move`&&d(`move_to`,r(`m365MailMoveTo`)),o.after===`category`&&d(`category`,r(`m365MailCategory`)),d(`only_category`,r(`m365MailOnlyCategory`),`text`,`Docs`),d(`tags`,r(`tags`),`text`,r(`mailboxTagsExample`)),d(`interval_min`,r(`interval`),`number`)]}),(0,q.jsxs)(`label`,{className:`f`,children:[r(`m365MailCategories`),(0,q.jsx)(`textarea`,{className:`field`,rows:3,value:String(o.categories??``),placeholder:`Rechnung = Rechnung
Privat =`,onChange:e=>s({...o,categories:e.target.value})})]}),!!a?.seen_categories?.length&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`m365MailSeen`,a.seen_categories.join(`, `))}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`m365MailFormHint`)}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`mailboxTagsHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[f(`sync_tags`,r(`m365MailSyncTags`)),f(`store_mail`,r(`storeMail`)),f(`enabled`,r(`enabled`))]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn primary`,disabled:l,children:r(`save`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:i,children:r(`cancel`)})]})]})}function Tt({box:e,onChange:t}){let[n,i]=(0,K.useState)(null),[a,o]=m(),s=e.m365;return s?(0,q.jsxs)(`div`,{className:`col`,style:{gap:8,flexBasis:`100%`},children:[(0,q.jsxs)(`div`,{className:`row small`,children:[(0,q.jsx)(`span`,{className:`grow`,children:s.signed_in?r(`m365SignedInAs`,s.account||`?`):r(`m365NotSignedIn`)}),!s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm primary`,onClick:()=>i(`signin`),children:r(`m365SignIn`)}),s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm`,onClick:()=>i(n===`pick`?null:`pick`),children:r(`m365ChooseFolder`)}),s.signed_in&&(0,q.jsx)(`button`,{className:`btn sm ghost`,disabled:a,onClick:()=>o(async()=>{await D.m365MailSignOut(e.id),t()},r(`m365SignedOut`)),children:r(`m365SignOut`)})]}),n===`signin`&&(0,q.jsx)(bt,{base:`mailboxes`,id:e.id,onDone:()=>{i(null),t()},onCancel:()=>i(null)}),n===`pick`&&(0,q.jsx)(Et,{box:e,onDone:()=>{i(null),t()}})]}):null}function Et({box:e,onDone:t}){let[n,i]=(0,K.useState)(null),[a,o]=m(),s=t=>o(async()=>i(await D.m365MailFolders(e.id,t)));return(0,K.useEffect)(()=>{s(e.m365?.folder_id)},[e.id]),(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[n?.folder_id&&(0,q.jsxs)(`div`,{className:`row small`,children:[(0,q.jsx)(`b`,{className:`grow break`,children:n.path}),(0,q.jsxs)(`button`,{className:`btn sm ghost`,disabled:a,onClick:()=>s(n.parent_id),children:[`↑ `,r(`m365Up`)]}),(0,q.jsx)(`button`,{className:`btn sm primary`,disabled:a,onClick:()=>o(async()=>{await D.m365MailFolder(e.id,n.folder_id),t()},r(`saved`)),children:r(`m365UseFolder`)})]}),n&&!n.folder_id&&(0,q.jsx)(`b`,{className:`small`,children:r(`m365MailFolders`)}),(0,q.jsxs)(`div`,{className:`col`,style:{gap:2},children:[n?.folders.map(e=>(0,q.jsxs)(`button`,{className:`btn ghost`,style:{justifyContent:`flex-start`},disabled:a,onClick:()=>s(e.id),children:[`✉ `,e.name,e.total==null?null:(0,q.jsxs)(`span`,{className:`muted small`,children:[` · `,e.total]})]},e.id)),n&&n.folders.length===0&&(0,q.jsx)(`span`,{className:`muted small`,children:r(`m365NoFolders`)})]})]})}var Dt=`@echo off\r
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
`,Ot=`#!/bin/sh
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
`,kt={bat:`docs-send.bat`,sh:`docs-send.sh`};function At(e,t,n=e===`bat`?Dt:Ot){if(!/^https?:\/\/[^\s"'`\\]+$/.test(t))throw Error(`Not a link for the folder script: ${t}`);let r=n.replace(/\r\n/g,`
`),[i,a]=e===`bat`?[/^set "DOCS_URL="$/m,()=>`set "DOCS_URL=${t.replace(/%/g,`%%`)}"`]:[/^DOCS_URL=""$/m,()=>`DOCS_URL='${t}'`];if(!i.test(r))throw Error(`The folder script has no DOCS_URL line.`);let o=r.replace(i,a);return e===`bat`?o.replace(/\n/g,`\r
`):o}function jt(e,t){let n=e===`bat`?`application/x-bat`:`application/x-sh`;v(new Blob([At(e,t)],{type:n}),kt[e])}var Mt=e=>e.split(/[,;\s]+/).map(e=>e.trim()).filter(Boolean);function Nt({link:e}){let t=t=>{try{jt(t,e)}catch(e){h(e)}};return(0,q.jsxs)(`div`,{className:`col`,style:{gap:4},children:[(0,q.jsx)(`b`,{className:`small`,children:r(`sendScript`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`bat`),children:r(`sendScriptWindows`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>t(`sh`),children:r(`sendScriptUnix`)})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`sendScriptHint`)})]})}function Pt(){let[e,n]=(0,K.useState)(null),[i,a]=(0,K.useState)(``),[o,s]=(0,K.useState)(null),[u,d]=(0,K.useState)(``),f=!!B()?.is_admin,p=g(async()=>{let[e,r,i,a]=await Promise.all([t.get(`/intake-link`),t.get(`/inbox`),t.get(`/me`),f?D.users().then(e=>e.items):Promise.resolve([])]);return n(r),d((r.shared_addresses??[]).join(`, `)),{link:e,me:i,users:a}},[f]),[_,v]=(0,K.useState)(``),[y,b]=(0,K.useState)(null),[x,S]=m(),[C,w]=ee(),T=C.get(`confirm`);(0,K.useEffect)(()=>{T&&(w(e=>(e.delete(`confirm`),e),{replace:!0}),D.confirmOwn(T).then(()=>{l(r(`rv3OwnConfirmed`)),p.reload()}).catch(h))},[T]);let E=i||p.data?.me.id||``;if(p.error)return(0,q.jsx)(R,{error:p.error,onRetry:p.reload});if(!p.data||!e)return null;let O=e.pending?.[E]??[],{link:k,me:A,users:j}=p.data,M=o&&o.person===E?o:{person:E,own:[...e.own[E]??[],...e.pending?.[E]??[]].join(`, `),allowed:(e.allowed[E]??[]).join(`, `)},N=e=>s({...e,person:E}),te=()=>S(async()=>{let e=await D.saveSenders({user_id:E,own:Mt(M.own),allowed:Mt(M.allowed)});s(null),p.reload(),e.pending.length&&l(r(e.confirm_by===`mail`?`rv3OwnPendingMail`:`rv3OwnPendingAdmin`,e.pending.join(`, `)))},r(`saved`)),ne=()=>S(async()=>{await t.post(`/inbox`,{domain:e.domain,require_sender:e.require_sender,shared_addresses:Mt(u)}),p.reload()},r(`saved`)),P=`versicherung+auto+${A.login}@${e.domain||`docs.example.com`}`;return(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsx)(`h2`,{children:r(`mailInTitle`)}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`mailInHint`)}),(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,q.jsx)(`b`,{children:r(`intakeLink`)}),k.link?(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:k.link,onFocus:e=>e.target.select(),"aria-label":r(`intakeLink`)}),(0,q.jsx)(`button`,{className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(k.link),l(r(`copied`))}catch{}},children:r(`copy`)}),(0,q.jsx)(`button`,{className:`btn sm ghost`,onClick:()=>c(r(`intakeRotateToast`),`intake-link`,async()=>{await t.post(`/intake-link`),p.reload()}),children:r(`intakeRotate`)})]}):(0,q.jsx)(`div`,{className:`small muted`,children:r(`intakeNoUrl`)}),k.link&&(0,q.jsx)(Nt,{link:k.link})]}),(0,q.jsxs)(`div`,{className:`card col`,style:{gap:8},children:[(0,q.jsx)(`b`,{children:r(`mailInAddress`)}),f&&(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsxs)(`label`,{className:`f`,children:[r(`mailInDomain`),(0,q.jsx)(`input`,{className:`field`,style:{width:240,maxWidth:`100%`},value:e.domain,placeholder:`docs.example.com`,onChange:t=>n({...e,domain:t.target.value})})]}),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`grpSharedAddresses`),(0,q.jsx)(`input`,{className:`field`,value:u,placeholder:`eingang, inbox`,onChange:e=>d(e.target.value)})]}),(0,q.jsx)(`button`,{className:`btn`,disabled:x,onClick:ne,children:r(`save`)})]}),(0,q.jsxs)(`form`,{className:`col`,style:{gap:8},onSubmit:e=>{e.preventDefault(),te()},children:[f&&j.length>1&&(0,q.jsxs)(`label`,{className:`f`,style:{maxWidth:280},children:[r(`grpListsOf`),(0,q.jsx)(`select`,{className:`field`,value:E,onChange:e=>a(e.target.value),children:j.map(e=>(0,q.jsx)(`option`,{value:e.id,children:e.name},e.id))})]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`grpOwnAddresses`),(0,q.jsx)(`input`,{className:`field`,value:M.own,placeholder:`ich@example.org, ich@example.net`,onChange:e=>N({...M,own:e.target.value})})]}),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`mailInSenders`),(0,q.jsx)(`input`,{className:`field`,value:M.allowed,placeholder:r(`sendersExample`),onChange:e=>N({...M,allowed:e.target.value})})]}),(0,q.jsx)(`button`,{className:`btn primary`,disabled:x,children:r(`save`)})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`grpOwnAddressesHint`)}),O.length>0&&(0,q.jsx)(`div`,{className:`col small`,style:{gap:4},role:`note`,children:O.map(e=>(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`span`,{className:`chip warn`,children:e}),(0,q.jsx)(`span`,{className:`muted grow`,children:r(`rv3OwnPending`)}),f&&(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:x,onClick:()=>S(async()=>{await D.approveOwn(E,e,!0),p.reload()},r(`saved`)),children:r(`rv3OwnApprove`)}),f&&(0,q.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:x,onClick:()=>S(async()=>{await D.approveOwn(E,e,!1),p.reload()},r(`saved`)),children:r(`rv3OwnDrop`)})]},e))})]}),(!i||i===A.id)&&(0,q.jsx)(Ft,{domain:e.domain}),(0,q.jsxs)(`div`,{className:`small muted`,children:[r(`mailInExample`),` `,(0,q.jsx)(`code`,{className:`break`,children:P})]}),e.shared_addresses.length>0&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`grpSharedAddressHint`,`${e.shared_addresses[0]}@${e.domain||`docs.example.com`}`)}),(0,q.jsxs)(`div`,{className:`small muted`,children:[r(`grpMarkersHint`),` `,(0,q.jsxs)(`code`,{className:`break`,children:[`Fwd: Stromrechnung @`,A.login,` #steuer`]})]}),(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),S(async()=>b(await t.post(`/inbox/try`,{address:_||P})))},children:[(0,q.jsx)(`input`,{className:`field grow mono`,value:_,placeholder:P,onChange:e=>v(e.target.value),"aria-label":r(`mailInTry`)}),(0,q.jsx)(`button`,{className:`btn sm`,children:r(`mailInTry`)})]}),y&&(0,q.jsxs)(`div`,{className:`row small`,style:{gap:6},children:[(0,q.jsxs)(`span`,{className:y.user?``:`warn-text`,children:[`→ `,y.user??r(`mailNoPerson`),y.space?` · ${y.space}`:``]}),y.tags.map(e=>(0,q.jsx)(`span`,{className:`chip small`,children:e},e)),Object.entries(y.corrected).map(([e,t])=>(0,q.jsxs)(`span`,{className:`muted`,children:[e,` → `,t]},e)),y.unknown.map(e=>(0,q.jsxs)(`span`,{className:`chip small warn`,children:[e,`? (`,r(`mailInSuggested`),`)`]},e))]})]})]})}function Ft({domain:e}){let t=g(()=>D.secret(),[]),[n,i]=m();if(!t.data)return null;let a=t.data,o=e=>i(async()=>{await D.saveSecret(e),t.reload()},r(`saved`));return(0,q.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,q.jsx)(`b`,{className:`small`,children:r(`rv3SecretTitle`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`rv3SecretHint`)}),a.local?(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:a.address??`${a.local}@${e||`…`}`,"aria-label":r(`rv3SecretTitle`),onFocus:e=>e.target.select()}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>c(r(`rv3SecretRotateToast`),`secret-rotate`,async()=>{await D.saveSecret({enabled:!0,only:a.only,rotate:!0}),t.reload()}),children:r(`rv4SecretRotate`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm ghost`,disabled:n,onClick:()=>o({enabled:!1,only:!1}),children:r(`rv3SecretOff`)})]}),(0,q.jsxs)(`label`,{className:`check small`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:a.only,disabled:n,onChange:e=>o({enabled:!0,only:e.target.checked})}),r(`rv3SecretOnly`)]})]}):(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,disabled:n,onClick:()=>o({enabled:!0,only:!1}),children:r(`rv3SecretMake`)})})]})}function It({value:e,label:t}){return(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow mono`,readOnly:!0,value:e,"aria-label":t,onFocus:e=>e.target.select()}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(e),l(r(`copied`))}catch{}},children:r(`copy`)})]})}function Lt(){let e=g(()=>t.get(`/dav-access`),[]),[n,i]=m(),[a,o]=(0,K.useState)(!1),[s,c]=(0,K.useState)(null);if(e.error)return(0,q.jsx)(R,{error:e.error,onRetry:e.reload});if(!e.data)return null;let u=e.data,d=[...new Set([...u.urls,`${location.origin}/dav/`])],f=async()=>{(!u.enabled||await I(r(`davRenewQ`),{ok:r(`davRenew`),danger:!0}))&&i(async()=>{await t.post(`/dav-access`),o(!0),e.reload()},u.enabled?r(`davRenewed`):r(`davMade`))},p=async()=>{await I(r(`davOffQ`),{ok:r(`davOff`),danger:!0})&&i(async()=>{await t.del(`/dav-access`),e.reload()},r(`saved`))},h=s??u.levels;return(0,q.jsxs)(`div`,{className:`card col dav-card`,style:{gap:8},children:[(0,q.jsx)(`b`,{children:r(`davTitle`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`davHint`,u.show_minutes)}),u.enabled?(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`span`,{className:`small`,children:r(`davAddress`)}),d.map(e=>(0,q.jsx)(It,{value:e,label:r(`davAddress`)},e)),(0,q.jsxs)(`div`,{className:`row`,style:{gap:12},children:[(0,q.jsxs)(`label`,{className:`f`,style:{minWidth:160},children:[r(`davUser`),(0,q.jsx)(`input`,{className:`field mono`,readOnly:!0,value:u.user,onFocus:e=>e.target.select()})]}),(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`davPassword`),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow mono`,readOnly:!0,type:a?`text`:`password`,value:u.password??``,onFocus:e=>e.target.select(),"aria-label":r(`davPassword`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:()=>o(!a),"aria-pressed":a,children:r(a?`hide`:`show`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn sm`,onClick:async()=>{try{await navigator.clipboard.writeText(u.password??``),l(r(`copied`))}catch{}},children:r(`copy`)})]})]})]}),(0,q.jsxs)(`form`,{className:`row`,onSubmit:n=>{n.preventDefault(),i(async()=>{await t.post(`/dav-access/settings`,{levels:h}),c(null),e.reload()},r(`saved`))},children:[(0,q.jsxs)(`label`,{className:`f grow`,children:[r(`davLevels`),(0,q.jsx)(`input`,{className:`field mono`,value:h,placeholder:`korrespondent,feld:Jahr`,onChange:e=>c(e.target.value)})]}),(0,q.jsx)(`button`,{className:`btn`,disabled:n||h===u.levels,children:r(`save`)})]}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`davLevelsHint`)}),(0,q.jsxs)(`ul`,{className:`small muted dav-clients`,children:[(0,q.jsx)(`li`,{children:r(`davWindows`)}),(0,q.jsx)(`li`,{children:r(`davMac`)}),(0,q.jsx)(`li`,{children:r(`davLinux`)}),(0,q.jsx)(`li`,{children:r(`davScanner`,u.max_upload_mb)})]}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn sm`,disabled:n,onClick:()=>void f(),children:r(`davRenew`)}),(0,q.jsx)(`button`,{className:`btn sm ghost danger`,disabled:n,onClick:()=>void p(),children:r(`davOff`)})]})]}):(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{className:`btn primary`,disabled:n,onClick:()=>void f(),children:r(`davMake`)})})]})}function Rt(){let e=g(()=>D.scanSettings(),[]),[t,n]=m();if(!e.data)return null;let i=e.data,a=t=>n(async()=>{await D.saveScanSettings({inbox_visibility:i.inbox_visibility,personal_folders:i.personal_folders,...t}),e.reload(),V().catch(()=>void 0)},r(`saved`));return(0,q.jsxs)(`div`,{className:`card col`,children:[(0,q.jsx)(`b`,{children:r(`grpSharedInbox`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`grpSharedInboxHint`)}),(0,q.jsxs)(`label`,{className:`f`,style:{maxWidth:360},children:[r(`grpVisibility`),(0,q.jsxs)(`select`,{className:`field`,value:i.inbox_visibility,disabled:t,onChange:e=>a({inbox_visibility:e.target.value}),children:[(0,q.jsx)(`option`,{value:`admins`,children:r(`grpVisibilityAdmins`)}),(0,q.jsx)(`option`,{value:`all`,children:r(`grpVisibilityAll`)})]})]}),i.inbox_visibility===`all`&&(0,q.jsx)(`span`,{className:`small warnbox`,role:`note`,children:r(`rv3InboxAllHint`)}),(0,q.jsx)(`b`,{children:r(`grpDropFolders`)}),(0,q.jsxs)(`label`,{className:`check`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:i.personal_folders,disabled:t,onChange:e=>a({personal_folders:e.target.checked})}),r(`grpDropFoldersOn`)]}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`grpDropFoldersHint`,(e=>e.includes(`\\`)?`${e}\\<login>\\`:`${e}/<login>/`)(i.personal_root??`/consume/personal`))})]})}function zt(){let e=g(()=>t.get(`/network`),[]),[n,i]=(0,K.useState)(null),[a,o]=m();if(!e.data)return null;let s=(e.data.allow_internal??[]).join(`, `),c=n??s,l=e.data.from_env??[];return(0,q.jsxs)(`form`,{className:`card col`,onSubmit:n=>{n.preventDefault();let a=c.split(/[\s,;]+/).map(e=>e.trim()).filter(Boolean);o(async()=>{await t.post(`/network`,{allow_internal:a}),i(null),e.reload()},r(`saved`))},children:[(0,q.jsx)(`b`,{children:r(`networkInternal`)}),(0,q.jsx)(`span`,{className:`small muted`,children:r(`networkInternalHint`)}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`input`,{className:`field grow`,value:c,placeholder:`nas.home.arpa, 192.168.178.20, 192.168.178.0/24`,"aria-label":r(`networkInternal`),onChange:e=>i(e.target.value)}),(0,q.jsx)(`button`,{className:`btn`,disabled:a||c===s,children:r(`save`)})]}),l.length>0&&(0,q.jsx)(`span`,{className:`small muted`,children:r(`networkInternalEnv`,l.join(`, `))})]})}var Bt=e=>[r(`fetchResult`,e.found??e.new??0,e.documents,e.failed),...e.errors.slice(0,3)].join(` · `);function Vt({mailAllowed:e}){let t=!!B()?.is_admin,n=g(async()=>{let[e,n]=await Promise.all([D.mailboxes(),t?D.sources():Promise.resolve({items:[],m365_defaults:void 0})]);return{boxes:e.items,srcs:n.items,defaults:n.m365_defaults,mailDefaults:e.m365_defaults}},[t]),[i,a]=(0,K.useState)(null),[s,c]=m(),u=()=>{a(null),n.reload()},d=e=>c(async()=>{let t=await e();l(t),o(`docs`,`counts`),n.reload()});return(0,q.jsxs)(`section`,{className:`col`,style:{gap:22},children:[(0,q.jsx)(Pt,{}),(0,q.jsx)(Lt,{}),t&&(0,q.jsx)(zt,{}),t&&(0,q.jsx)(Rt,{}),(0,q.jsx)(z,{state:n,children:({boxes:o,srcs:c,defaults:l,mailDefaults:f})=>(0,q.jsxs)(q.Fragment,{children:[t&&(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`folderSources`)}),(0,q.jsxs)(`button`,{className:`btn`,onClick:()=>a(`src-new`),children:[`+ `,r(`newSource`)]})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`folderSourcesHint`)}),i===`src-new`&&(0,q.jsx)(_t,{defaults:l,onSaved:u,onCancel:()=>a(null)}),c.map(e=>i===e.id?(0,q.jsx)(_t,{init:e,onSaved:u,onCancel:()=>a(null)},e.id):(0,q.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,q.jsx)(`b`,{children:e.name}),e.shared_inbox&&(0,q.jsx)(`span`,{className:`chip`,children:r(`grpSharedInbox`)}),(0,q.jsxs)(`span`,{className:`muted small grow break`,children:[e.kind===`m365`?r(`kindM365`):e.kind,` · `,e.path||(e.kind===`m365`?r(`m365NoFolder`):``),` · `,e.enabled?r(`on`):r(`off`),e.last_run_at?` · ${r(`lastRun`)} ${be(e.last_run_at)}`:``]}),e.last_error&&(0,q.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,q.jsx)(`button`,{className:`btn`,disabled:s||e.kind===`m365`&&!(e.m365?.signed_in&&e.m365.item_id),onClick:()=>d(async()=>Bt(await D.runSource(e.id))),children:r(`fetch`)}),(0,q.jsx)(`button`,{className:`btn ghost`,onClick:()=>a(e.id),children:r(`edit`)}),e.kind===`m365`&&(0,q.jsx)(yt,{src:e,onChange:n.reload})]},e.id))]}),(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`mailboxes`)}),e&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`button`,{className:`btn`,onClick:()=>a(`box-new`),children:[`+ `,r(`newMailbox`)]}),(0,q.jsxs)(`button`,{className:`btn`,onClick:()=>a(`m365-new`),children:[`+ `,r(`m365MailNew`)]})]})]}),!e&&(0,q.jsx)(`div`,{className:`muted`,children:r(`erpMail`)}),i===`box-new`&&(0,q.jsx)(gt,{onSaved:u,onCancel:()=>a(null)}),i===`m365-new`&&(0,q.jsx)(wt,{defaults:f,onSaved:u,onCancel:()=>a(null)}),o.map(e=>i===e.id?e.kind===`m365-mail`?(0,q.jsx)(wt,{init:e,onSaved:u,onCancel:()=>a(null)},e.id):(0,q.jsx)(gt,{init:e,onSaved:u,onCancel:()=>a(null)},e.id):(0,q.jsxs)(`div`,{className:`card row`,style:{flexWrap:`wrap`},children:[(0,q.jsx)(`b`,{children:e.name}),e.kind===`m365-mail`?(0,q.jsxs)(`span`,{className:`muted small grow break`,children:[r(`m365MailKind`),` · `,e.folder||r(`m365NoFolder`),e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.enabled?r(`on`):r(`off`)]}):(0,q.jsxs)(`span`,{className:`muted small grow break`,children:[e.host,`:`,e.port??ut[e.security||`ssl`],` · `,r(e.security===`starttls`?`secStarttls`:e.security===`none`?`secNone`:`secSsl`),` · `,e.folder,e.only_keyword?` · ${e.only_keyword}`:``,` · `,e.read_only?r(`readOnly`):``,` `,e.enabled?r(`on`):r(`off`)]}),(e.tags??[]).map(e=>(0,q.jsx)(`span`,{className:`chip small`,children:e},e)),e.last_error&&(0,q.jsx)(`span`,{className:`small warn-text break`,role:`note`,children:e.last_error}),(0,q.jsx)(`button`,{className:`btn`,disabled:s,onClick:()=>d(async()=>{let t=await D.testMailbox(e.id);return r(`mailboxTestResult`,t.messages,t.matching)}),children:r(`test`)}),(0,q.jsx)(`button`,{className:`btn`,disabled:s,onClick:()=>d(async()=>Bt(await D.fetchMailbox(e.id))),children:r(`fetch`)}),(0,q.jsx)(`button`,{className:`btn ghost`,onClick:()=>a(e.id),children:r(`edit`)}),e.kind===`m365-mail`&&(0,q.jsx)(Tt,{box:e,onChange:n.reload})]},e.id))]})]})})]})}var Ht=[`added`,`filed`,`tagged`,`changed`,`date`,`schedule`,`button`],Ut=[[`tag`,`tags`],[`doc_type`,`type`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`doc_date`,`date`],[`title`,`title`],[`status`,`f_status`],[`note`,`note`]],Wt=[`is`,`is_not`,`has`,`has_not`,`contains`,`gt`,`lt`,`set`,`unset`],Gt=[[`doc_type`,`type`],[`tag`,`tags`],[`correspondent`,`correspondent`],[`amount`,`amount`],[`due_date`,`due`],[`status`,`f_status`],[`source`,`f_source`],[`mailbox`,`f_mailbox`],[`text`,`f_text`]],Kt=[`add_tags`,`remove_tags`,`set_field`,`notify`,`log`,`todo`],qt=[`mail`,`push`,`telegram`,`whatsapp`,`ntfy`,`webhook`],Jt=[`due_date`,`doc_date`,`amount`,`title`,`note`,`fields.paid_on`],Yt=null;function Xt(){let[e,t]=(0,K.useState)([]);return(0,K.useEffect)(()=>{Yt??=D.mailboxes().then(e=>e.items.map(e=>e.name)).catch(()=>[]),Yt.then(t)},[]),e}var Zt=null;function Qt(){let[e,t]=(0,K.useState)([]);return(0,K.useEffect)(()=>{Zt??=D.fields().then(e=>[...new Set(e.items.map(e=>e.name))]).catch(()=>[]);let e=!0;return Zt.then(n=>{e&&t(n)}).catch(()=>void 0),()=>{e=!1}},[]),e}var $t=e=>new Date(2026,0,4+e).toLocaleDateString(f(),{weekday:`long`}),Z=(e,t,n,r,i=170)=>(0,q.jsx)(`select`,{className:`field`,style:{width:i},value:e,onChange:e=>n(e.target.value),"aria-label":r,children:t.map(([e,t])=>(0,q.jsx)(`option`,{value:e,children:t},e))}),Q=(e,t,n,r=0,i=99)=>(0,q.jsx)(`input`,{className:`field`,type:`number`,min:r,max:i,style:{width:72},value:Number(e??0),onChange:e=>t(Number(e.target.value)),"aria-label":n});function en({tr:e,set:t}){let n=String(e.type??`filed`);return(0,q.jsxs)(`div`,{className:`row wf-when`,children:[(0,q.jsx)(`b`,{children:r(`when`)}),Z(n,Ht.map(e=>[e,r(`tr_${e}`)]),e=>t({type:e,...e===`date`?{field:`due_date`,days:3,hour:8}:e===`schedule`?{every:`weekly`,weekday:1,hour:8}:e===`changed`?{fields:[`tag`]}:{}}),r(`when`),220),n===`tagged`&&(0,q.jsx)(`input`,{className:`field`,style:{width:160},value:String(e.tag??``),placeholder:r(`tags`),onChange:n=>t({...e,tag:n.target.value}),"aria-label":r(`tags`)}),n===`changed`&&(0,q.jsx)(tn,{tr:e,set:t}),n===`date`&&(0,q.jsxs)(q.Fragment,{children:[Z(String(e.field??`due_date`),[[`due_date`,r(`due`)],[`doc_date`,r(`date`)]],n=>t({...e,field:n}),r(`field`),130),Q(e.days,n=>t({...e,days:n}),r(`daysBefore`)),(0,q.jsxs)(`span`,{className:`small`,children:[r(`daysBefore`),`, `,r(`atHour`)]}),Q(e.hour??8,n=>t({...e,hour:n}),r(`hourSuffix`),0,23),(0,q.jsx)(`span`,{className:`small`,children:r(`hourSuffix`)})]}),n===`schedule`&&(0,q.jsxs)(q.Fragment,{children:[Z(String(e.every??`daily`),[`daily`,`weekly`,`monthly`].map(e=>[e,r(`every_${e}`)]),n=>t({...e,every:n}),r(`tr_schedule`),140),e.every===`weekly`&&Z(String(e.weekday??1),[1,2,3,4,5,6,7].map(e=>[String(e),$t(e)]),n=>t({...e,weekday:Number(n)}),r(`weekdayLabel`),140),e.every===`monthly`&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`span`,{className:`small`,children:r(`onDay`)}),Q(e.day??1,n=>t({...e,day:n}),r(`onDay`),1,28)]}),(0,q.jsx)(`span`,{className:`small`,children:r(`atHour`)}),Q(e.hour??8,n=>t({...e,hour:n}),r(`hourSuffix`),0,23),(0,q.jsx)(`span`,{className:`small`,children:r(`hourSuffix`)})]})]})}function tn({tr:e,set:t}){let n=Array.isArray(e.fields)?e.fields:[],i=n.filter(e=>e.startsWith(`fields.`)).map(e=>e.slice(7)),[a,o]=(0,K.useState)(i.join(`, `)),s=(r,i)=>t({...e,fields:i?[...n,r]:n.filter(e=>e!==r)}),c=Qt();return(0,q.jsxs)(`span`,{className:`row small`,style:{gap:4},role:`group`,"aria-label":r(`wfWatch`),children:[(0,q.jsx)(`span`,{children:r(`wfWatch`)}),Ut.map(([e,t])=>(0,q.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:n.includes(e),onChange:t=>s(e,t.target.checked)}),r(t)]},e)),c.map(e=>(0,q.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:n.includes(`custom.${e}`),onChange:t=>s(`custom.${e}`,t.target.checked)}),`✎ `,e]},`custom.${e}`)),(0,q.jsx)(`input`,{className:`field`,style:{width:170},value:a,placeholder:r(`wfWatchOwn`),"aria-label":r(`wfWatchOwn`),onChange:e=>o(e.target.value),onBlur:()=>t({...e,fields:[...n.filter(e=>!e.startsWith(`fields.`)),...a.split(`,`).map(e=>e.trim()).filter(Boolean).map(e=>`fields.${e}`)]})})]})}function nn({a:e,set:t,remove:n,targets:i,made:a}){let o=t=>Array.isArray(e[t])?e[t]:[];return(0,q.jsxs)(`div`,{className:`row wf-line`,children:[Z(e.type,Kt.map(e=>[e,r(`act_${e}`)]),e=>t({type:e,...e===`notify`&&i?{to:[{type:`person`,id:i.me}]}:{}}),r(`then`),190),(e.type===`add_tags`||e.type===`remove_tags`)&&(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:o(`tags`).join(`, `),placeholder:r(`wfTagsExample`),onChange:n=>t({...e,tags:n.target.value.split(`,`).map(e=>e.trim()).filter(Boolean)}),"aria-label":r(`tags`)}),e.type===`set_field`&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`input`,{className:`field`,list:`wf-fields`,style:{width:150},value:String(e.field??``),onChange:n=>t({...e,field:n.target.value}),"aria-label":r(`field`),placeholder:r(`field`)}),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.value??``),placeholder:r(`valueHint`),onChange:n=>t({...e,value:n.target.value}),"aria-label":r(`value`)})]}),e.type===`notify`&&(0,q.jsxs)(q.Fragment,{children:[(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:160},value:String(e.message??``),placeholder:r(`message`),onChange:n=>t({...e,message:n.target.value}),"aria-label":r(`message`)}),(0,q.jsxs)(`span`,{className:`row small`,style:{gap:4},children:[qt.map(n=>(0,q.jsxs)(`label`,{className:`chip`,style:{cursor:`pointer`},children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:o(`channels`).includes(n),onChange:r=>t({...e,channels:r.target.checked?[...o(`channels`),n]:o(`channels`).filter(e=>e!==n)})}),r(`ch_${n}`)]},n)),o(`channels`).length===0&&(0,q.jsxs)(`span`,{className:`muted`,children:[`(`,r(`allChannels`),`)`]})]}),(0,q.jsx)(`div`,{className:`wf-to`,children:(0,q.jsx)(we,{value:e.to??[],onChange:n=>t({...e,to:n}),targets:i,docSpace:!0,emptyLabel:r(a?`rmCreator`:`rmDocSpaceWrite`)})})]}),e.type===`log`&&(0,q.jsx)(`input`,{className:`field grow`,value:String(e.text??``),onChange:n=>t({...e,text:n.target.value}),"aria-label":r(`note`)}),e.type===`todo`&&(0,q.jsxs)(q.Fragment,{children:[Z(String(e.kind??`task`),[[`task`,r(`otKind_task`)],[`note`,r(`otKind_note`)]],n=>t({...e,kind:n}),r(`kind`),110),(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:140},value:String(e.title??``),placeholder:r(`otWfTitle`),"aria-label":r(`title`),onChange:n=>t({...e,title:n.target.value})}),(0,q.jsx)(`input`,{className:`field`,type:`number`,style:{width:90},value:e.days==null?``:String(e.days),placeholder:r(`otWfDays`),"aria-label":r(`otWfDays`),onChange:n=>t({...e,days:n.target.value===``?void 0:Number(n.target.value)})})]}),(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost`,"aria-label":`${r(`remove`)}: ${r(`act_${e.type}`)}`,onClick:n,children:`×`})]})}function rn({wf:e,onSaved:t,edit:n,onDiscard:i,targets:a}){let[o,s]=(0,K.useState)(e),[l,u]=m(),[d,f]=(0,K.useState)(!1),p=Qt(),h=Xt(),g=[...Gt.map(([e,t])=>[e,r(t)]),...p.map(e=>[`custom.${e}`,`✎ ${e}`]),...o.conditions.filter(e=>!Gt.some(([t])=>t===e.field)&&!p.some(t=>`custom.${t}`===e.field)).map(e=>[e.field,e.field])],_=JSON.stringify(o)!==JSON.stringify(e)||!e.id;U(W(o,e));let v=(e,t)=>s({...o,conditions:t?o.conditions.map((n,r)=>r===e?t:n):o.conditions.filter((t,n)=>n!==e)}),y=(e,t)=>s({...o,actions:t?o.actions.map((n,r)=>r===e?t:n):o.actions.filter((t,n)=>n!==e)}),b=e=>u(async()=>t(await D.saveWorkflow(e)),r(`saved`));return(0,q.jsxs)(`fieldset`,{className:`card col plain-fieldset`,disabled:!n,style:{gap:8,opacity:o.enabled?1:.7},children:[(0,q.jsxs)(`div`,{className:`row wf-head`,children:[(0,q.jsxs)(`label`,{className:`row small`,children:[(0,q.jsx)(`input`,{type:`checkbox`,checked:o.enabled,onChange:()=>{let e={...o,enabled:!o.enabled};s(e),o.id&&b(e)}}),o.enabled?r(`on`):r(`off`)]}),(0,q.jsx)(`input`,{className:`field grow`,style:{fontWeight:600},value:G(o.name),onChange:e=>s({...o,name:e.target.value}),"aria-label":r(`name`)}),o.trigger.type===`button`&&(0,q.jsx)(`span`,{className:`chip`,children:r(`buttonLabel`)}),n&&(0,q.jsx)(`button`,{className:`btn primary`,disabled:!_||l,onClick:()=>b(o),children:r(`save`)}),n&&o.id&&(0,q.jsx)(`button`,{className:`btn icon ghost danger`,"aria-label":`${r(`remove`)}: ${G(o.name)}`,onClick:()=>c(r(`removedToast`,G(o.name)),o.id,async()=>{await D.deleteWorkflow(o.id),t(o)}),children:`×`}),!o.id&&i&&(0,q.jsx)(`button`,{className:`btn ghost`,onClick:i,children:r(`cancel`)})]}),(0,q.jsx)(en,{tr:o.trigger,set:e=>s({...o,trigger:e})}),o.conditions.map((e,t)=>(0,q.jsxs)(`div`,{className:`row wf-line`,children:[(0,q.jsx)(`span`,{className:`small muted wf-and`,children:r(`andIf`)}),Z(e.field,g,n=>v(t,{...e,field:n,op:n!==`tag`&&(e.op===`has`||e.op===`has_not`)?e.op===`has`?`is`:`is_not`:e.op}),r(`field`),150),Z(e.op,Wt.map(e=>[e,r(`op_${e}`)]),n=>v(t,{...e,op:n}),r(`operator`),140),e.op!==`set`&&e.op!==`unset`&&(0,q.jsx)(`input`,{className:`field grow`,style:{minWidth:120},value:String(e.value??``),onChange:n=>v(t,{...e,value:n.target.value}),"aria-label":r(`value`),list:e.field===`mailbox`?`wf-mailboxes`:void 0,placeholder:e.field===`doc_type`?`invoice`:e.field===`status`?`inbox`:e.field===`mailbox`?h[0]??``:``}),(0,q.jsx)(`button`,{type:`button`,className:`btn icon ghost`,"aria-label":`${r(`remove`)}: ${r(`andIf`)} ${t+1}`,onClick:()=>v(t,null),children:`×`})]},t)),o.conditions.some(e=>e.field===`mailbox`)&&(0,q.jsx)(`datalist`,{id:`wf-mailboxes`,children:h.map(e=>(0,q.jsx)(`option`,{value:e},e))}),o.actions.map((e,t)=>(0,q.jsx)(nn,{a:e,set:e=>y(t,e),remove:()=>y(t,null),targets:a,made:!o.id||!!o.created_by},t)),n&&(0,q.jsxs)(`div`,{className:`row wf-line`,children:[(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>s({...o,conditions:[...o.conditions,{field:`tag`,op:`has`,value:``}]}),children:r(`addCondition`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn ghost`,onClick:()=>s({...o,actions:[...o.actions,{type:`add_tags`,tags:[]}]}),children:r(`addAction`)}),e.id&&(0,q.jsx)(`button`,{type:`button`,className:`btn wf-apply`,disabled:_,title:_?r(`btSaveFirst`):void 0,onClick:()=>f(!0),children:r(`btApplyExisting`)})]}),d&&e.id&&(0,q.jsx)(re,{id:e.id,name:G(e.name),onClose:()=>f(!1)})]})}function an(){let e=u(),t=B(),n=H(t),i=g(async()=>(await D.workflows()).items,[]),a=Ce(),[o,s]=(0,K.useState)([]),c=e=>n||!!e.space_id,l=Qt();return(0,q.jsxs)(`div`,{className:`col`,style:{gap:14},children:[(0,q.jsx)(`p`,{className:`small muted`,style:{margin:0},children:r(`workflowsHint`)}),!n&&(0,q.jsx)(`p`,{className:`small note`,role:`note`,style:{margin:0},children:r(`sharedAdminOnly`)}),(0,q.jsx)(`datalist`,{id:`wf-fields`,children:[...Jt,...l.map(e=>`custom.${e}`)].map(e=>(0,q.jsx)(`option`,{value:e},e))}),(0,q.jsx)(z,{state:i,children:t=>t.filter(t=>!t.id||!e.has(t.id)).map(e=>(0,q.jsx)(rn,{wf:e,edit:c(e),onSaved:i.reload,targets:a.data},e.id+JSON.stringify(e)))}),o.map(e=>(0,q.jsx)(rn,{wf:e.wf,edit:!0,targets:a.data,onSaved:()=>{s(t=>t.filter(t=>t.key!==e.key)),i.reload()},onDiscard:()=>s(t=>t.filter(t=>t.key!==e.key))},e.key)),n&&(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsxs)(`button`,{className:`btn`,onClick:()=>s([...o,{key:crypto.randomUUID(),wf:{name:r(`newWorkflow`),enabled:!0,position:(i.data?.length??0)+o.length,trigger:{type:`filed`},conditions:[],actions:[]}}]),children:[`+ `,r(`newWorkflow`)]})})]})}var on=[[``,`general`],[`sources`,`sourcesNav`],[`filing`,`filing`],[`workflows`,`workflows`],[`reminders`,`reminders`],[`opentodo`,`otNav`],[`learned`,`rv3Learned`]],sn={"":`languages`,learned:`learned`,sources:`mail`,filing:`filing`,workflows:`workflows`,reminders:`reminders`,opentodo:`opentodo`};function cn(){let{tab:e=``}=T(),t=x(),n=B();(0,K.useEffect)(()=>{n||V().catch(()=>void 0)},[n]);let i=on.find(([t])=>t===e)?.[1];if(s(i?`${r(i)} · ${r(`settings`)}`:r(`settings`)),Ee(e))return(0,q.jsx)(S,{to:`/admin/${e}${t.search}${t.hash}`,replace:!0});if(!i)return(0,q.jsx)(me,{});let a=e===`filing`?(0,q.jsx)(Qe,{}):e===`workflows`?(0,q.jsx)(an,{}):e===`reminders`?(0,q.jsx)(lt,{}):e===`sources`?(0,q.jsx)(Vt,{mailAllowed:!0}):e===`opentodo`?(0,q.jsx)(rt,{}):e===`learned`?(0,q.jsx)(nt,{}):(0,q.jsx)(fn,{});return(0,q.jsxs)(`section`,{className:`col`,style:{gap:18,maxWidth:1100},children:[(0,q.jsxs)(`div`,{className:`page-head`,children:[(0,q.jsx)(`h1`,{children:r(`settings`)}),sn[e]&&(0,q.jsx)(L,{topic:sn[e]})]}),(0,q.jsx)(ln,{label:r(`settings`),base:`/settings`,tabs:on}),(0,q.jsx)(K.Suspense,{fallback:(0,q.jsx)(`p`,{className:`muted loading`,role:`status`,children:r(`loading`)}),children:a})]})}function ln({label:e,base:t,tabs:n}){let i=(0,K.useRef)(null),{pathname:a}=x();return(0,K.useEffect)(()=>{let e=i.current,t=e?.querySelector(`.settings-tab.active`);e&&t&&(e.scrollLeft+=t.getBoundingClientRect().left-e.getBoundingClientRect().left-(e.clientWidth-t.offsetWidth)/2)},[a]),(0,q.jsx)(`nav`,{ref:i,className:`settings-tabs`,"aria-label":e,children:(0,q.jsx)(`div`,{className:`settings-tab-group`,children:n.map(([e,n])=>(0,q.jsx)(w,{end:!0,to:`${t}${e?`/`+e:``}`,className:({isActive:e})=>`settings-tab${e?` active`:``}`,children:r(n)},e))})})}var un=`AT.AU.BE.BG.CA.CH.CN.CY.CZ.DE.DK.EE.ES.FI.FR.GB.GR.HK.HR.HU.IE.IN.IS.IT.JP.KR.LI.LT.LU.LV.MC.MT.NL.NO.NZ.PH.PL.PT.RO.SE.SI.SK.TW.US.ZA`.split(`.`);function dn(){let e=g(()=>t.get(`/settings/region`),[]),[n,i]=m(),a=(()=>{try{return new Intl.DisplayNames([f()],{type:`region`})}catch{return null}})(),o=e=>a?.of(e)??e,s=n=>i(async()=>{await t.post(`/settings/region`,{country:n||null}),e.reload()},r(`saved`));return(0,q.jsx)(z,{state:e,children:e=>(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`country`)}),(0,q.jsxs)(`select`,{className:`field`,disabled:n,value:e.stored?e.country??``:``,onChange:e=>s(e.target.value),children:[(0,q.jsx)(`option`,{value:``,children:r(`countryFromLocale`,e.country?o(e.country):`—`)}),[...un].sort((e,t)=>o(e).localeCompare(o(t))).map(e=>(0,q.jsx)(`option`,{value:e,children:o(e)},e))]})]}),(0,q.jsxs)(`div`,{className:`row nowrap set-note`,children:[(0,q.jsxs)(`span`,{className:`small muted grow`,children:[r(`countryHint`),` `,r(`taxYear`,p(e.current[0]),p(e.current[1]))]}),(0,q.jsx)(L,{topic:`pay`})]})]})})}function fn(){let e=B(),o=g(async()=>e?.is_admin?(await D.users()).items:[],[e?.is_admin]),s=g(async()=>(await D.groups()).items,[]),[c,u]=(0,K.useState)(``),[d,p]=(0,K.useState)(!1),[_,v]=m();if(!e)return(0,q.jsx)(`p`,{className:`muted loading`,role:`status`,children:r(`loading`)});let y=()=>{V().catch(h)},b=ge(e)&&e.has_password!==!1;return(0,q.jsxs)(`section`,{className:`col`,style:{gap:22},children:[(0,q.jsxs)(`div`,{className:`card col set-list`,children:[(0,q.jsxs)(`div`,{className:`small muted`,children:[e.name,` · `,e.auth===`none`?r(`singleUser`):e.login]}),(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`language`)}),(0,q.jsx)(`select`,{className:`field`,value:f(),onChange:e=>void ve(e.target.value),children:n.map(e=>(0,q.jsx)(`option`,{value:e,children:a(e)},e))})]}),(0,q.jsx)(dn,{}),(0,q.jsx)(_n,{}),(0,q.jsx)(yn,{})]}),_e(e)&&(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`signInSection`)}),(0,q.jsx)(L,{topic:`security`})]}),b&&(d?(0,q.jsxs)(`div`,{className:`card col`,children:[(0,q.jsx)(`b`,{children:r(`changePassword`)}),(0,q.jsx)(j,{onDone:()=>{p(!1),l(r(`passwordChanged`))}})]}):null),(0,q.jsxs)(`div`,{className:`row`,children:[b&&!d&&(0,q.jsx)(`button`,{className:`btn`,onClick:()=>p(!0),children:r(`changePassword`)}),e.auth_portal_url&&(0,q.jsxs)(`a`,{className:`btn`,href:e.auth_portal_url,target:`_blank`,rel:`noreferrer`,children:[r(`secondFactorSetup`),` ↗`]}),(0,q.jsx)(`button`,{className:`btn`,onClick:()=>N().catch(h),children:r(`signOut`)}),he(e)&&(0,q.jsx)(`button`,{className:`btn ghost`,onClick:async()=>{await I(r(`signOutAll`),{text:r(`signOutAllHint`),ok:r(`signOutAll`)})&&N(!0).catch(h)},children:r(`signOutAll`)})]}),e.auth_portal_url&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`secondFactorHint`)}),e.oidc&&(0,q.jsx)(M,{name:e.oidc.name,linked:e.oidc.linked,hasPassword:b,onChange:()=>{y(),l(r(`saved`))}})]}),(0,q.jsx)(je,{}),e.drop_folder&&(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`grpDropFolder`)}),(0,q.jsx)(L,{topic:`scan`})]}),(0,q.jsxs)(`div`,{className:`card row`,children:[(0,q.jsx)(`code`,{className:`mono break grow`,children:e.drop_folder}),(0,q.jsx)(`button`,{className:`btn sm`,onClick:()=>navigator.clipboard?.writeText(e.drop_folder).then(()=>l(r(`copied`))).catch(()=>void 0),children:r(`copy`)})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`grpDropFolderHint`)})]}),(0,q.jsxs)(`div`,{className:`col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`h2`,{className:`grow`,children:r(`spaces`)}),(0,q.jsx)(L,{topic:`people`})]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`spacesHint`)}),o.error?(0,q.jsx)(R,{error:o.error,onRetry:o.reload}):null,e.spaces.map(t=>(0,q.jsxs)(`div`,{className:`card col`,children:[(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`b`,{className:`grow`,children:t.kind===`inbox`?r(`grpSharedInbox`):t.name}),(0,q.jsx)(`span`,{className:`chip`,children:t.kind===`personal`?r(`personal`):t.kind===`inbox`?r(`grpSharedInbox`):r(`entity`)}),(0,q.jsx)(`span`,{className:`chip`,children:i(`acc_${t.access}`)??t.access})]}),t.kind===`inbox`?(0,q.jsx)(`div`,{className:`small muted`,children:r(`grpSharedInboxSpaceHint`)}):(0,q.jsx)(q.Fragment,{children:(0,q.jsx)(gn,{space:t,meId:e.id,users:o.data??[],groups:s.data??[],onChange:y,mayShare:t.kind===`personal`?t.access===`owner`:t.access===`write`||e.is_admin})}),(0,q.jsxs)(`div`,{className:`row small space-tools`,children:[t.kind!==`inbox`&&(t.kind===`personal`?t.access===`owner`:t.access===`write`)&&(0,q.jsx)(mn,{space:t}),(t.access===`owner`||t.access===`write`||e.is_admin)&&(0,q.jsx)(hn,{space:t})]})]},t.id)),(0,q.jsxs)(`form`,{className:`row`,onSubmit:e=>{e.preventDefault(),c.trim()&&v(async()=>{await t.post(`/entities`,{name:c.trim()}),u(``),y()},r(`saved`))},children:[(0,q.jsx)(`input`,{className:`field grow`,value:c,placeholder:r(`newEntity`),onChange:e=>u(e.target.value),"aria-label":r(`newEntity`)}),(0,q.jsx)(`button`,{className:`btn`,disabled:_||!c.trim(),children:r(`create`)})]})]})]})}var pn=[[`name`,`name`,`organization`],[`street`,`rpStreet`,`street-address`],[`postal_code`,`rpPostal`,`postal-code`],[`city`,`rpCity`,`address-level2`],[`country`,`country`,`country-name`],[`email`,`email`,`email`],[`phone`,`phone`,`tel`],[`signature`,`rpSignature`,`name`]];function mn({space:e}){let[t,n]=(0,K.useState)(null),[i,a]=(0,K.useState)(null),[o,s]=m();return U(!!t&&!!i&&JSON.stringify(t)!==JSON.stringify(i)),t?(0,q.jsxs)(`form`,{className:`col space-open`,style:{gap:6},onSubmit:e=>{e.preventDefault(),s(async()=>{let{stored:e,may_edit:r,...i}=t,o=await D.saveLetterhead(i);n(null),a(o)},r(`saved`))},children:[(0,q.jsxs)(`b`,{className:`small`,children:[`✉ `,r(`rpAddress`)]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`rpAddressHint`)}),(0,q.jsx)(`div`,{className:`kv`,children:pn.map(([i,a,o])=>(0,q.jsxs)(`label`,{className:`f`,children:[r(a),(0,q.jsx)(`input`,{className:`field`,autoComplete:o,value:String(t[i]??``),placeholder:i===`name`?e.name:i===`signature`?r(`rpSignatureHint`):``,onChange:e=>n({...t,[i]:e.target.value})})]},i))}),(0,q.jsxs)(`div`,{className:`row`,children:[(0,q.jsx)(`button`,{className:`btn primary sm`,disabled:o||!t.may_edit,children:r(`save`)}),(0,q.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>n(null),children:r(`cancel`)})]})]}):(0,q.jsxs)(`button`,{className:`btn sm ghost`,onClick:()=>s(async()=>{let t=await D.letterhead(e.id);n(t),a(t)}),children:[`✉ `,r(`rpAddress`)]})}function hn({space:e}){let[t,n]=(0,K.useState)(null),[i,a]=m(),o=()=>a(async()=>n(await D.pdfPasswords(e.id)));return t?(0,q.jsxs)(`div`,{className:`col pdf-passwords space-open`,style:{gap:6},children:[(0,q.jsxs)(`b`,{className:`small`,children:[`🔑 `,r(`pdfPwList`)]}),(0,q.jsx)(`div`,{className:`small muted`,children:r(`pdfPwListHint`)}),t.length===0&&(0,q.jsx)(`div`,{className:`small muted`,children:r(`pdfPwNone`)}),t.map(t=>(0,q.jsxs)(`div`,{className:`row small`,style:{flexWrap:`wrap`},children:[(0,q.jsx)(`b`,{children:t.label}),(0,q.jsx)(`span`,{className:`chip`,children:t.scope===`space`?r(`pdfPwScopeSpace`):t.document_id?(0,q.jsx)(C,{to:`/documents/${t.document_id}`,children:t.document_title??r(`pdfPwScopeDoc`)}):r(`pdfPwScopeDoc`)}),!t.usable&&(0,q.jsx)(`span`,{className:`chip`,style:{color:`var(--bad)`,borderColor:`var(--bad)`},children:r(`pdfPwUnusable`)}),(0,q.jsxs)(`span`,{className:`muted grow`,children:[r(`pdfPwCreated`,p(t.created_at),t.created_by),t.last_used_at?` · ${r(`pdfPwUsed`,p(t.last_used_at))}`:``,` · `,r(`pdfPwOpened`,t.opened_count),t.scope===`space`&&(t.stored_opened||t.stored_pending)?` · ${r(t.stored_pending?`pdfStoredPending`:`pdfStoredOpened`,t.stored_opened??0)}`:``]}),(0,q.jsx)(`button`,{className:`btn ghost sm`,disabled:i,onClick:async()=>{await I(r(`pdfPwForget`),{text:`${t.label}: ${r(`pdfPwForgetHint`)}`,ok:r(`pdfPwForget`),danger:!0})&&a(async()=>{await D.forgetPdfPassword(t.id),n(await D.pdfPasswords(e.id))},r(`pdfPwForgotten`))},children:r(`pdfPwForget`)})]},t.id)),(0,q.jsx)(`div`,{className:`row`,children:(0,q.jsx)(`button`,{type:`button`,className:`btn ghost sm`,onClick:()=>n(null),children:r(`close`)})})]}):(0,q.jsxs)(`button`,{className:`btn sm ghost`,disabled:i,onClick:()=>void o(),children:[`🔑 `,r(`pdfPwList`)]})}var $=8;function gn({space:e,meId:n,users:i,groups:a,mayShare:o,onChange:s}){let c=u(),[d,f]=m(),[p,g]=(0,K.useState)(!1),[_,v]=(0,K.useState)(null),[y,b]=(0,K.useState)(`read`),x=e.members.filter(t=>!c.has(`${e.id}:${t.user_id}`)),ee=(e.groups??[]).filter(t=>!c.has(`sg:${e.id}:${t.group_id}`)),S=(n,r)=>t.post(`/spaces/${e.id}/members`,{user_id:n,access:r}),C=[...x.map(t=>(0,q.jsxs)(`span`,{className:`chip`,children:[t.name,`: `,(0,q.jsx)(vn,{value:t.access,may:o,busy:d,what:t.name,onSwitch:e=>f(async()=>{await S(t.user_id,e),s()},r(`saved`))}),o&&(0,q.jsx)(`button`,{className:`x`,"aria-label":r(`removeMember`,t.name,e.name),title:r(`remove`),onClick:()=>f(async()=>{await S(t.user_id,`none`),s(),l(r(`memberRemovedToast`,t.name,e.name),()=>{S(t.user_id,t.access).then(s).catch(h)})}),children:`×`})]},`u`+t.user_id)),...ee.map(t=>(0,q.jsxs)(`span`,{className:`chip`,children:[r(`grpChip`,t.name),`: `,(0,q.jsx)(vn,{value:t.access,may:o,busy:d,what:t.name,onSwitch:n=>f(async()=>{await D.spaceGroup(e.id,t.group_id,n),s()},r(`saved`))}),o&&(0,q.jsx)(`button`,{className:`x`,"aria-label":r(`grpRemoveSpace`,e.name,t.name),title:r(`remove`),onClick:()=>f(async()=>{await D.spaceGroup(e.id,t.group_id,`none`),s(),l(r(`grpSpaceRemovedToast`,e.name,t.name),()=>{D.spaceGroup(e.id,t.group_id,t.access).then(s).catch(h)})}),children:`×`})]},`g`+t.group_id))],w=[...i.filter(t=>t.id!==n&&!e.members.some(e=>e.user_id===t.id)).map(e=>({key:`u`+e.id,label:e.name,add:()=>S(e.id,y)})),...a.filter(t=>!(e.groups??[]).some(e=>e.group_id===t.id)).map(t=>({key:`g`+t.id,label:r(`grpChip`,t.name),add:()=>D.spaceGroup(e.id,t.id,y)}))],T=(_??``).trim().toLowerCase(),E=w.filter(e=>e.label.toLowerCase().includes(T)).slice(0,8),O=e=>f(async()=>{await e.add(),v(null),s()},r(`saved`));return!C.length&&(!o||!w.length)?null:(0,q.jsxs)(`div`,{className:`col`,style:{gap:6},children:[(0,q.jsxs)(`div`,{className:`row small`,children:[p?C:C.slice(0,$),C.length>$&&(0,q.jsx)(`button`,{className:`btn ghost sm`,onClick:()=>g(!p),children:p?r(`showLess`):r(`moreCount`,C.length-$)}),o&&w.length>0&&_===null&&(0,q.jsxs)(`button`,{className:`btn ghost sm`,onClick:()=>v(``),"aria-label":r(`shareSpace`,e.name),children:[`+ `,r(`share`)]})]}),o&&_!==null&&(0,q.jsxs)(`div`,{className:`col share-find`,style:{gap:6},children:[(0,q.jsxs)(`div`,{className:`row small`,children:[(0,q.jsx)(`input`,{className:`field grow`,autoFocus:!0,value:_,placeholder:r(`shareFind`),"aria-label":r(`shareSpace`,e.name),disabled:d,onChange:e=>v(e.target.value),onKeyDown:e=>{e.key===`Enter`&&T&&E[0]&&(e.preventDefault(),O(E[0])),e.key===`Escape`&&v(null)}}),(0,q.jsxs)(`select`,{className:`field`,style:{width:`auto`},value:y,onChange:e=>b(e.target.value),"aria-label":r(`shareAccess`),children:[(0,q.jsx)(`option`,{value:`read`,children:r(`acc_read`)}),(0,q.jsx)(`option`,{value:`write`,children:r(`acc_write`)})]}),(0,q.jsx)(`button`,{className:`btn ghost sm`,onClick:()=>v(null),children:r(`cancel`)})]}),(0,q.jsxs)(`div`,{className:`row small`,children:[E.map(e=>(0,q.jsx)(`button`,{className:`btn sm`,disabled:d,onClick:()=>void O(e),children:e.label},e.key)),!E.length&&(0,q.jsx)(`span`,{className:`muted`,children:r(`shareNoMatch`)}),w.filter(e=>e.label.toLowerCase().includes(T)).length>E.length&&(0,q.jsx)(`span`,{className:`muted`,children:r(`shareTypeMore`)})]})]})]})}function _n(){let e=le(),t=se(),n=P();return(0,q.jsxs)(q.Fragment,{children:[(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`thScheme`)}),(0,q.jsx)(`select`,{className:`field`,value:e.scheme,onChange:t=>e.setScheme(t.target.value),"data-testid":`theme-scheme`,children:ce.map(e=>(0,q.jsx)(`option`,{value:e,children:r(`th_${e}`)},e))})]}),(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`thLook`)}),(0,q.jsxs)(`select`,{className:`field`,value:e.look,onChange:t=>e.setLook(t.target.value),"data-testid":`theme-look`,title:r(`thLookHint`),children:[(0,q.jsx)(`option`,{value:`standard`,children:r(`th_standard`)}),(0,q.jsx)(`option`,{value:`contrast`,children:r(`th_contrast`)})]})]}),(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`icStyle`)}),(0,q.jsx)(`select`,{className:`field`,value:t.style,onChange:e=>t.setStyle(e.target.value),"data-testid":`icon-style`,title:r(`icStyleHint`),children:oe.map(e=>(0,q.jsx)(`option`,{value:e,children:r(`ic_${e}`)},e))})]}),(0,q.jsxs)(`label`,{className:`set-row`,children:[(0,q.jsx)(`span`,{children:r(`coColour`)}),(0,q.jsx)(`select`,{className:`field`,value:n.colour,onChange:e=>n.setColour(e.target.value),"data-testid":`colour-setting`,title:r(`coColourHint`),children:ue.map(e=>(0,q.jsx)(`option`,{value:e,children:r(`co_${e}`)},e))})]})]})}function vn({value:e,may:t,busy:n,what:a,onSwitch:o}){let s=i(`acc_${e}`)??e;if(!t||e!==`read`&&e!==`write`)return(0,q.jsx)(q.Fragment,{children:s});let c=e===`read`?`write`:`read`;return(0,q.jsx)(`button`,{className:`link`,disabled:n,onClick:()=>o(c),title:r(`accSwitch`,a,r(`acc_${c}`)),children:s})}function yn(){let[e,t]=ae();return d(`(min-width: 900px) and (pointer: fine)`)?(0,q.jsxs)(`div`,{className:`row nowrap set-help`,children:[(0,q.jsxs)(`label`,{className:`set-row grow`,children:[(0,q.jsx)(`span`,{children:r(`wkViewer`)}),(0,q.jsxs)(`select`,{className:`field`,value:e?`pdf`:`pictures`,onChange:e=>t(e.target.value===`pdf`),"data-testid":`viewer-setting`,children:[(0,q.jsx)(`option`,{value:`pictures`,children:r(`wkViewerPictures`)}),(0,q.jsx)(`option`,{value:`pdf`,children:r(`wkViewerPdf`)})]})]}),(0,q.jsx)(L,{topic:`documents`})]}):null}export{ln as n,Te as r,cn as t};