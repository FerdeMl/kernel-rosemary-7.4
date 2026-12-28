// SPDX-License-Identifier: GPL-2.0-or-later
// Allowlisted preferences only, based on v0.8.4/data/MangoHud.conf.
// Battery temperature is intentionally not an upstream MangoHud option.
var game=["fps","avg","low1","frametime","graph"]
var host=["cpu_stats","cpu_mhz","cpu_temp","gpu_stats","gpu_core_clock","gpu_temp","ram","swap","battery","battery_watt","batteryTemp"]
var keys=game.concat(host)
var positions=["top-left","top-right","bottom-left","bottom-right"]
function preset(k,android){
 var all=k==="complete"?(android?host:keys):android?["cpu_stats","gpu_stats","ram","battery"]:["fps","frametime","cpu_stats","gpu_stats","ram","battery"];
 return {preset:k==="complete"?"complete":"simple",metrics:all.slice(),position:"top-right",scale:1,alpha:0}
}
function valid(p,android){
 if(!p||["simple","complete","custom"].indexOf(p.preset)<0||positions.indexOf(p.position)<0||(typeof p.scale!=="number"||!isFinite(p.scale)||p.scale<0.6||p.scale>1.6||Math.abs(Math.round(p.scale*100)-p.scale*100)>0.00001)||[0,0.25,0.45,0.75,1].indexOf(p.alpha)<0||!Array.isArray(p.metrics))return false;
 var allowed=android?host:keys;return p.metrics.length<=allowed.length&&p.metrics.every(function(k,i){return allowed.includes(k)&&p.metrics.indexOf(k)===i})
}
function toggle(p,k,android){if(!valid(p,android)||!(android?host:keys).includes(k))return null;return Object.assign({},p,{preset:"custom",metrics:p.metrics.includes(k)?p.metrics.filter(function(x){return x!==k}):p.metrics.concat([k])})}
function change(p,k,v,android){if(["position","scale","alpha"].indexOf(k)<0)return null;var next=Object.assign({},p,{[k]:v,preset:"custom"});return valid(next,android)?next:null}
function mangoOptions(p,android){
 if(android||!valid(p,false))return null;
 var selected=p.metrics,raw=["fps","frametime","cpu_stats","cpu_mhz","cpu_temp","gpu_stats","gpu_core_clock","gpu_temp","ram","swap","battery","battery_watt"];
 var out=raw.map(function(k){return k+"="+(selected.includes(k)?1:0)})
 out.push("frame_timing="+(selected.includes("graph")?1:0));var stats=[];if(selected.includes("avg"))stats.push("avg");if(selected.includes("low1"))stats.push("0.01");if(stats.length)out.push("fps_metrics="+stats.join(","));
 out.push("position="+p.position,"font_scale="+p.scale,"background_alpha="+p.alpha,"alpha=1","text_outline=1","hud_compact=1");return out
}
