// SPDX-License-Identifier: GPL-2.0-or-later
.import "RuntimeView.js" as Runtime
.import "R7/ControlProfiles.js" as Controls
.import "R7/HudPrefs.js" as Hud
var routes=["arm64","i386","amd64","win32","win64","winarm64","android"]
var families=["all","linux","windows","android"]
function family(r){return r==="android"?"android":r.indexOf("win")===0?"windows":"linux"}
function tag(r){return {arm64:"ARM64",i386:"x86",amd64:"x64",win32:"x86",win64:"x64",winarm64:"ARM64",android:"APK"}[r]||"?"}
function platform(r){return {linux:"Linux",android:"Android",windows:"Windows"}[family(r)]}
function tone(r){return {arm64:"#a9e8ad",i386:"#e4c89b",amd64:"#95c9dd",win64:"#c1b2f1",win32:"#c1b2f1",winarm64:"#c1b2f1",android:"#e6a995"}[r]||"#c9c9c9"}
function language(list){for(var i=0; i<(list||[]).length; i++){var k=String(list[i]).replace(/_/g,"-").toLowerCase().split("-")[0];if(k==="pt"||k==="en")return k}return "en"}
function safeTitle(v){return typeof v==="string"&&v.trim()===v&&v.length>0&&v.length<=96&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/.test(v)}
function rowOk(x){return x&&typeof x.id==="string"&&/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(x.id)&&safeTitle(x.title)&&routes.includes(x.route)&&typeof x.source==="string"&&x.source.length<=8192&&typeof x.example==="boolean"&&((x.example&&x.source==="")||(!x.example&&x.source.indexOf("file:///")===0))}
function rowsOk(list,demo){if(!Array.isArray(list)||list.length>128)return false;var ids=[],sources=[];return list.every(function(x){if(!rowOk(x)||(!demo&&x.example)||ids.includes(x.id)||(x.source&&sources.includes(x.source)))return false;ids.push(x.id);if(x.source)sources.push(x.source);return true})}
function examples(){return [["SuperTuxKart","arm64"],["Órbita","android"],["Linha do Norte","amd64"],["Contra o Tempo","win64"],["Circuito 32","i386"]].map(function(a,i){return {id:"a8410000-00aa-4000-b000-00000000000"+(i+1),title:a[0],route:a[1],source:"",example:true}})}
function search(rows,category,q){q=String(q||"").trim().toLocaleLowerCase();return rows.filter(function(g){return (category==="all"||family(g.route)===category)&&(!q||[g.title,platform(g.route),g.route,tag(g.route)].join(" ").toLocaleLowerCase().includes(q))})}
function supportedInput(route){return ["arm64","i386","amd64","win32","win64"].includes(route)}
function validPrefs(rows,map){if(!map||typeof map!=="object"||Array.isArray(map)||Object.keys(map).length>128)return false;return Object.keys(map).every(function(id){var r=rows.find(function(x){return x.id===id}),p=map[id];if(!r||!p||!["auto","balanced","power-saver","performance"].includes(p.energy))return false;return (r.route==="winarm64"?p.runtime==="auto":Runtime.canSelect(r.route,p.runtime))&&Hud.valid(p.hud,r.route==="android")})}
function defaults(route){return {runtime:"auto",energy:"auto",hud:Hud.preset("simple",route==="android")}}
function snapshot(rows,prefs,lib,assign,demo){if(!rowsOk(rows,demo)||!validPrefs(rows,prefs))return null;var controls=Controls.encode(lib,assign);if(controls===null)return null;var keys=Object.keys(assign);if(!keys.every(function(k){return rows.some(function(r){return supportedInput(r.route)&&k===r.id+"|"+r.route})}))return null;return JSON.stringify({version:1,rows:rows,prefs:prefs,controls:controls})}
function restore(text,demo){try{var d=JSON.parse(text);if(d.version!==1)return null;var ctr=Controls.decode(d.controls);return ctr&&snapshot(d.rows,d.prefs,ctr.library,ctr.assignments,demo)!==null?{rows:d.rows,prefs:d.prefs,library:ctr.library,assignments:ctr.assignments}:null}catch(e){return null}}
