// SPDX-License-Identifier: GPL-2.0-or-later
// Review-only. Stable IDs; all edits are copy-on-save and local to library data.
var styles=["pad","pc"];
var slots=["left","right","brake","accel","item","drift","nitro"]
var allowed={
 pad:["NONE","PAD_LEFT","PAD_RIGHT","PAD_UP","PAD_DOWN","PAD_A","PAD_B","PAD_X","PAD_Y","PAD_LB","PAD_RB","PAD_LT","PAD_RT","PAD_START"],
 pc:["NONE","KEY_LEFT","KEY_RIGHT","KEY_DOWN","KEY_UP","KEY_SPACE","KEY_V","KEY_N","KEY_W","KEY_A","KEY_S","KEY_D","KEY_Q","KEY_E","KEY_R","KEY_F","KEY_SHIFT","KEY_CTRL","KEY_ENTER","KEY_ESC","MOUSE_LEFT","MOUSE_RIGHT"]
}
function clone(x){return JSON.parse(JSON.stringify(x))}
function seeds(){
 return [
 {id:"stk-pad",style:"pad",builtin:"stk",name:"",family:"stk",mapping:["PAD_LEFT","PAD_RIGHT","PAD_B","PAD_A","PAD_X","PAD_Y","PAD_RB"],sensitivity:1,layout:"standard"},
 {id:"stk-pc",style:"pc",builtin:"stk",name:"",family:"stk",mapping:["KEY_LEFT","KEY_RIGHT","KEY_DOWN","KEY_UP","KEY_SPACE","KEY_V","KEY_N"],sensitivity:1,layout:"standard"},
 {id:"generic-pad",style:"pad",builtin:"generic",name:"",family:"generic",mapping:["NONE","NONE","NONE","NONE","NONE","NONE","NONE"],sensitivity:1,layout:"standard"},
 {id:"generic-pc",style:"pc",builtin:"generic",name:"",family:"generic",mapping:["NONE","NONE","NONE","NONE","NONE","NONE","NONE"],sensitivity:1,layout:"standard"}]
}
function nameOk(n){return typeof n==="string"&&n.trim()===n&&n.length>0&&n.length<=48&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/.test(n)}
function validMap(p){
 if(!p||styles.indexOf(p.style)<0||["standard","mirrored"].indexOf(p.layout)<0||["stk","generic"].indexOf(p.family)<0||[0.5,1,1.5,2].indexOf(p.sensitivity)<0||!Array.isArray(p.mapping)||p.mapping.length!==slots.length)return false;
 var used={};
 for(var i=0;i<p.mapping.length;i++){var k=p.mapping[i];if(allowed[p.style].indexOf(k)<0||(k!=="NONE"&&used[k]))return false;used[k]=true}
 return (p.themeLayouts===undefined||(p.style==="pad"&&validThemeLayouts(p.themeLayouts)))&&(p.visualDescriptions===undefined||typeof p.visualDescriptions==="boolean")&&(p.visualTheme===undefined||(p.style==="pad"&&["xbox","ps","generic"].includes(p.visualTheme)))&&(p.visualDefaults===undefined||validVisualDefaults(p.visualDefaults))&&(p.elements===undefined||validElements(p.elements,p.style))
}
function get(lib,id){return lib.find(function(p){return p.id===id})||null}
function forStyle(lib,style){return lib.filter(function(p){return p.style===style})}
function defaults(stk){return {pad:stk?"stk-pad":"generic-pad",pc:stk?"stk-pc":"generic-pc"}}
function select(lib,old,style,id){var p=get(lib,id);if(!p||p.style!==style)return null;return Object.assign({},old,{[style]:id})}
function remap(draft,index,key){
 if(!validMap(draft)||Math.floor(index)!==index||index<0||index>=slots.length||allowed[draft.style].indexOf(key)<0)return null;
 var next=clone(draft),pos=next.mapping.indexOf(key);
 if(key!=="NONE"&&pos>=0&&pos!==index)next.mapping[pos]=next.mapping[index];
 next.mapping[index]=key;return validMap(next)?next:null
}
function saveCopy(lib,draft,name){
 if(lib.length>=128||!validMap(draft)||!nameOk(name))return null;
 var n=1;while(get(lib,"custom-"+n))n++;
 var p=clone(draft);p.id="custom-"+n;p.builtin="";p.name=name;
 return {profile:p,library:lib.concat([p])}
}
function encode(lib,assignments){
 if(!Array.isArray(lib)||lib.length<4||lib.length>128||typeof assignments!=="object"||assignments===null||Array.isArray(assignments)||Object.keys(assignments).length>256)return null
 var base=seeds(),seen={};
 for(var i=0;i<lib.length;i++){var p=lib[i];if(!validMap(p)||typeof p.id!=="string"||seen[p.id])return null;seen[p.id]=true;
   if(i<4){if(JSON.stringify(p)!==JSON.stringify(base[i]))return null}
   else if(!/^custom-[1-9][0-9]*$/.test(p.id)||p.builtin!==""||!nameOk(p.name))return null
 }
 var ks=Object.keys(assignments);for(var k=0;k<ks.length;k++){var id=ks[k],m=assignments[id];if(!/^[a-f0-9-]{36}\|(arm64|i386|amd64|win32|win64)$/.test(id)||!m||Object.keys(m).length!==2)return null;for(var j=0;j<styles.length;j++){var s=styles[j],p=get(lib,m[s]);if(!p||p.style!==s)return null}}
 var txt=JSON.stringify({version:1,library:lib,assignments:assignments});return txt.length<=150000?txt:null
}
function decode(txt){if(typeof txt!=="string"||txt.length>150000)return null;try{var o=JSON.parse(txt);return o.version===1&&encode(o.library,o.assignments)!==null?o:null}catch(e){return null}}

// Visual editor extension. Builtin profile records and their IDs remain byte-identical.
var kinds=["button","analog","dpad","multi"],shapes=["round","rect"]
var directionKeys=["up","right","down","left"]
function unit(n){return typeof n==="number"&&isFinite(n)&&n>=0&&n<=1}
function pointOk(p){return p&&Object.keys(p).length===2&&unit(p.x)&&unit(p.y)}
function validElements(arr,style){
 if(!Array.isArray(arr)||arr.length>24||!allowed[style])return false
 var ids={}
 for(var i=0;i<arr.length;i++){
   var e=arr[i];if(!e||Object.keys(e).length!==15||!/^[a-z][a-z0-9-]{0,31}$/.test(e.id)||ids[e.id]||!kinds.includes(e.kind)||!shapes.includes(e.shape)||!(e.scale===null||validSize(e.scale))||!(e.alpha===null||validTransparency(e.alpha))||!(e.widthPct===null||validSize(e.widthPct))||!(e.heightPct===null||validSize(e.heightPct))||!(e.corner===null||(Number.isInteger(e.corner)&&e.corner>=0&&e.corner<=100))||!(e.ink===null||palette.includes(e.ink))||!(e.text===null||labelOk(e.text))||!(e.subtitle===null||typeof e.subtitle==="boolean")||!pointOk(e.landscape)||!pointOk(e.portrait)||!Array.isArray(e.bindings)||(e.kind==="multi"?(e.bindings.length>10):e.kind==="button"?e.bindings.length>1:e.bindings.length!==4)||!(slots.includes(e.label)||e.label==="new"))return false;
   ids[e.id]=true
   var bound={};for(var j=0;j<e.bindings.length;j++){var k=e.bindings[j];if(!allowed[style].includes(k)||(k!=="NONE"&&bound[k]))return false;bound[k]=true}
   if(e.kind==="multi"&&opposing(e.bindings))return false
 }
 return true
}
function layoutFor(profile){
 if(!profile)return []
 if(profile.elements!==undefined)return clone(profile.elements)
 if(profile.style==="pad"&&themeFor(profile)!=="generic")return consoleDefaults(profile,themeFor(profile))
 var land=[[.07,.91],[.17,.91],[.72,.79],[.82,.79],[.92,.79],[.72,.92],[.82,.92]]
 var port=[[.10,.91],[.27,.91],[.74,.73],[.91,.73],[.74,.84],[.91,.84],[.91,.95]]
 return slots.map(function(id,i){
  var a=land[i],b=port[i],m=profile.layout==="mirrored";
  return {id:id,kind:"button",shape:profile.style==="pad"&&themeFor(profile)!=="generic"?"round":"rect",scale:null,alpha:null,widthPct:null,heightPct:null,corner:null,ink:null,text:null,subtitle:null,label:id,landscape:{x:m?1-a[0]:a[0],y:a[1]},portrait:{x:m?1-b[0]:b[0],y:b[1]},bindings:[profile.mapping[i]]}
 })
}
function setElement(draft,elementId,changes){
 if(!draft||!validMap(draft)||!changes||Object.keys(changes).some(function(k){return !["shape","scale","alpha","widthPct","heightPct","corner","ink","text","subtitle","landscape","portrait","bindings"].includes(k)}))return null
 var next=clone(draft);next.elements=layoutFor(draft)
 var i=next.elements.findIndex(function(e){return e.id===elementId});if(i<0)return null
 next.elements[i]=Object.assign({},next.elements[i],clone(changes))
 return validMap(next)?next:null
}
function newElement(draft,kind,shape){
 if(!draft||!validMap(draft)||!kinds.includes(kind)||!shapes.includes(shape))return null
 var next=clone(draft);next.elements=layoutFor(draft);if(next.elements.length>=24)return null
 var i=1;while(next.elements.some(function(e){return e.id==="extra-"+i}))i++
 var e={id:"extra-"+i,kind:kind,shape:kind==="button"||kind==="multi"?shape:"round",scale:null,alpha:null,widthPct:null,heightPct:null,corner:null,ink:null,text:null,subtitle:null,label:"new",landscape:{x:.5,y:.52},portrait:{x:.5,y:.48},bindings:kind==="button"||kind==="multi"?[]:["NONE","NONE","NONE","NONE"]}
 next.elements.push(e);return validMap(next)?{draft:next,id:e.id}:null
}
function removeElement(draft,id){
 if(!draft||!validMap(draft))return null
 var next=clone(draft);next.elements=layoutFor(draft).filter(function(e){return e.id!==id})
 return validMap(next)?next:null
}
function setBinding(draft,id,index,code){
 if(!draft||!validMap(draft)||!allowed[draft.style].includes(code))return null
 var next=clone(draft),arr=next.elements=layoutFor(draft),target=arr.find(function(e){return e.id===id})
 if(!target||!Number.isInteger(index)||index<0||index>=target.bindings.length)return null
 var previous=target.bindings[index]
 if(code!=="NONE"&&target.bindings.some(function(k,i){return i!==index&&k===code}))return null
 target.bindings[index]=code;return validMap(next)?next:null
}
function geometry(e,w,h,orientation,profile){
 var max=Math.max(0,Math.min(w,h)),base=Math.max(44,Math.min(64,max*0.115));
 var simple=e.kind==="button"||e.kind==="multi",factor=simple?1:1.55;
 var size=Math.min(max,Math.max(44,base*(effectiveSize(e,profile)/100)*factor));
 var dw=simple&&e.widthPct!==null?Math.min(w,Math.max(44,base*e.widthPct/100)):size;
 var dh=simple&&e.heightPct!==null?Math.min(h,Math.max(44,base*e.heightPct/100)):size;
 var at=e[orientation]||e.landscape
 return {w:dw,h:dh,x:Math.max(0,Math.min(w-dw,at.x*w-dw/2)),y:Math.max(0,Math.min(h-dh,at.y*h-dh/2))}
}
function normalized(cx,cy,w,h,sizeW,sizeH){
 if(w<=0||h<=0)return {x:.5,y:.5}
 var hw=Math.min(w/2,sizeW/2),hh=Math.min(h/2,(sizeH===undefined?sizeW:sizeH)/2)
 return {x:Math.min(w-hw,Math.max(hw,cx))/w,y:Math.min(h-hh,Math.max(hh,cy))/h}
}

function validSize(n){return Number.isInteger(n)&&n>=60&&n<=250}
function validTransparency(n){return Number.isInteger(n)&&n>=0&&n<=90}
function validVisualDefaults(d){return !!d&&Object.keys(d).length===2&&validSize(d.size)&&validTransparency(d.transparency)}
function globalVisual(profile){return profile&&profile.visualDefaults?clone(profile.visualDefaults):{size:100,transparency:22}}
function effectiveSize(e,profile){return e&&e.scale!==null?e.scale:globalVisual(profile).size}
function effectiveTransparency(e,profile){return e&&e.alpha!==null?e.alpha:globalVisual(profile).transparency}
function setGlobalVisual(draft,key,v){
 if(!draft||!validMap(draft)||!["size","transparency"].includes(key))return null
 var next=clone(draft);next.visualDefaults=globalVisual(next);next.visualDefaults[key]=v;return validMap(next)?next:null
}

function opposing(a){return [["KEY_UP","KEY_DOWN"],["KEY_LEFT","KEY_RIGHT"],["PAD_UP","PAD_DOWN"],["PAD_LEFT","PAD_RIGHT"]].some(function(p){return a.includes(p[0])&&a.includes(p[1])})}
function resizeCombo(draft,id,count){
 if(!Number.isInteger(count)||count<0||count>10||!draft||!validMap(draft))return null
 var next=clone(draft);next.elements=layoutFor(draft);var e=next.elements.find(function(x){return x.id===id})
 if(!e||e.kind!=="multi")return null
 e.bindings=e.bindings.slice(0,count);while(e.bindings.length<count)e.bindings.push("NONE");
 return validMap(next)?next:null
}

function addBindingRow(draft,id){
 if(!draft||!validMap(draft))return null;
 var next=clone(draft);next.elements=layoutFor(draft);var e=next.elements.find(function(x){return x.id===id})
 if(!e||!["button","multi"].includes(e.kind)||e.bindings.length>=10)return null
 if(e.kind==="button"&&e.bindings.length===1)e.kind="multi";e.bindings.push("NONE");return validMap(next)?next:null
}
function removeBindingRow(draft,id,i){
 if(!draft||!validMap(draft))return null;
 var next=clone(draft);next.elements=layoutFor(draft);var e=next.elements.find(function(x){return x.id===id})
 if(!e||!["button","multi"].includes(e.kind)||!Number.isInteger(i)||i<0||i>=e.bindings.length)return null
 e.bindings.splice(i,1);return validMap(next)?next:null
}

function themeFor(p){return p&&p.style==="pad"&&["xbox","ps","generic"].includes(p.visualTheme)?p.visualTheme:"xbox"}
function themeRecord(p){return {elements:layoutFor(p),visualDefaults:globalVisual(p),visualDescriptions:!!p.visualDescriptions}}
function validThemeLayouts(m){
 if(!m||typeof m!=="object"||Array.isArray(m)||Object.keys(m).length>3)return false
 return Object.keys(m).every(function(k){var r=m[k];return ["xbox","ps","generic"].includes(k)&&r&&Object.keys(r).length===3&&validElements(r.elements,"pad")&&validVisualDefaults(r.visualDefaults)&&typeof r.visualDescriptions==="boolean"})
}
function setTheme(p,theme){
 if(!p||!validMap(p)||p.style!=="pad"||!["xbox","ps","generic"].includes(theme))return null
 if(themeFor(p)===theme)return clone(p)
 var n=clone(p),bank=clone(p.themeLayouts||{});bank[themeFor(p)]=themeRecord(p);n.visualTheme=theme
 var previous=bank[theme];if(previous){n.elements=clone(previous.elements);n.visualDefaults=clone(previous.visualDefaults);n.visualDescriptions=previous.visualDescriptions}
 else{delete n.elements;delete n.visualDefaults;n.visualDescriptions=theme==="generic"&&p.family==="stk";n.elements=layoutFor(n)}
 n.themeLayouts=bank;return validMap(n)?n:null
}
function consoleDefaults(p,theme){
 var stk=p.family==="stk",m=p.layout==="mirrored";
 function item(id,kind,x,y,px,py,scale,bindings,label){
  return {id:id,kind:kind,shape:"round",scale:scale,alpha:null,widthPct:null,heightPct:null,corner:null,ink:null,text:null,subtitle:null,label:label,
  landscape:{x:m?1-x:x,y:y},portrait:{x:m?1-px:px,y:py},bindings:stk?bindings:bindings.map(function(){return "NONE"})}
 }
 var ps=theme==="ps"
 return [
  item("left","dpad",ps?.09:.23,ps?.69:.86,.15,.77,100,["NONE",p.mapping[1],"NONE",p.mapping[0]],"left"),
  item("analog-left","analog",ps?.25:.09,ps?.87:.66,.17,.93,115,[ "PAD_UP","PAD_RIGHT","PAD_DOWN","PAD_LEFT"],"new"),
  item("analog-right","analog",.66,.86,.56,.94,95,["NONE","NONE","NONE","NONE"],"new"),
  item("accel","button",.86,.87,.86,.91,null,[p.mapping[3]],"accel"),
  item("brake","button",.94,.73,.94,.78,null,[p.mapping[2]],"brake"),
  item("item","button",.78,.73,.70,.78,null,[p.mapping[4]],"item"),
  item("drift","button",.86,.59,.86,.66,null,[p.mapping[5]],"drift"),
  item("nitro","button",.93,.48,.93,.51,null,[p.mapping[6]],"nitro"),
  item("shoulder-left","button",.08,.48,.08,.51,null,[ "PAD_LB"],"new"),
  item("start","button",.50,.74,.50,.57,85,["PAD_START"],"new")
 ]
}
function newSpecific(p,code){
 if(!p||p.style!=="pad"||!["PAD_A","PAD_B","PAD_X","PAD_Y","PAD_START","PAD_LB","PAD_RB","PAD_LT","PAD_RT"].includes(code))return null
 var r=newElement(p,"button","round");if(!r)return null
 var n=addBindingRow(r.draft,r.id);n=setBinding(n,r.id,0,code);return n?{draft:n,id:r.id}:null
}
function themedBinding(code,theme){
 if(theme==="ps"){var t={PAD_A:"×",PAD_B:"○",PAD_X:"□",PAD_Y:"△",PAD_LB:"L1",PAD_RB:"R1",PAD_LT:"L2",PAD_RT:"R2",PAD_START:"Start"};if(t[code])return t[code]}
 if(code==="PAD_START")return "Start"
 return ""
}

var palette=["#ffffff","#76d475","#f07078","#71a9ff","#f2cb69","#eda2d4","#aeb9c7"]
function labelOk(text){return typeof text==="string"&&text.length<=24&&text.trim()===text&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/.test(text)}
function colorFor(e,p){
 if(e&&e.ink)return e.ink
 if(!e||!p||p.style!=="pad"||e.kind!=="button"||themeFor(p)==="generic")return "#ffffff"
 var c=e.bindings[0];return ({PAD_A:themeFor(p)==="ps"?"#71a9ff":"#76d475",PAD_B:"#f07078",PAD_X:themeFor(p)==="ps"?"#eda2d4":"#71a9ff",PAD_Y:themeFor(p)==="ps"?"#76d475":"#f2cb69"})[c]||"#ffffff"
}
function subtitleFor(e,p){return !!(e&&e.text)||(e&&e.subtitle!==null?e.subtitle:!!(p&&p.visualDescriptions))}
function setDescriptions(p,show){if(!p||!validMap(p)||typeof show!=="boolean")return null;var next=clone(p);next.visualDescriptions=show;return next}

function compactBinding(code){return ({KEY_SPACE:"␣",KEY_SHIFT:"⇧",KEY_ENTER:"↵",KEY_CTRL:"Ctrl",MOUSE_LEFT:"LMB",MOUSE_RIGHT:"RMB"})[code]||""}
