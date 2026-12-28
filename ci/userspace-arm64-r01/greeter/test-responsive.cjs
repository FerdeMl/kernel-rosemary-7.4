const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const context = vm.createContext({});
const root = __dirname;
vm.runInContext(fs.readFileSync(path.join(root,'candidate','CoverLogic.js'),'utf8').replace(/^\.pragma library\s*/,''), context);
const cases=[[478,845],[720,768],[480,768],[393,873],[845,478],[320,480],[240,320],[480,300],[393,600]];
let passed=0;
for (const [w,h] of cases) {
  for(const s of [0.85,1,1.25,1.4,2.75]) {
    const v=context.layoutMetrics(w,h,s);
    const statusWidth=2*v.icon+2*v.spacing+v.batteryTextWidth+v.batteryGap+v.batteryBody+v.terminal;
    assert(statusWidth<=v.contentWidth, JSON.stringify(v));
    assert(v.top+v.icon<=v.clockY);
    assert(v.clockY+v.timeHeight+v.clockGap+v.dateHeight<=h);
    assert(v.timeFont<=64 && v.timeFont<=h*0.092);
    assert(v.timeMinFont<=v.timeFont && v.dateMinFont<=v.dateFont);
    // Conservative width for AM/PM and longest PT-BR date; reserve two lines.
    assert(9*v.timeMinFont<=v.contentWidth);
    assert(29*v.dateMinFont<=v.contentWidth);
    assert(v.dateHeight>=v.dateMinFont*2);
    if(s===1) console.log(w+'x'+h+' time='+v.timeFont+'px date='+v.dateFont+'px icon='+v.icon+'px bottom='+Math.round(v.clockY+v.timeHeight+v.clockGap+v.dateHeight)+'px max-status='+Math.round(statusWidth)+'px');
    passed++;
  }
}
// Gesture and battery semantics must remain exactly as prior verified R08/R09.
assert.equal(context.shouldReveal(0,120,0,120),false);
assert.equal(context.shouldReveal(0,120,0,64),true);
assert.equal(context.shouldReveal(0,120,0,180),false);
assert.equal(context.batteryPercent({batteryPresent:true,batteryPercent:89.8}),90);
assert.equal(context.batteryPercent({batteryPresent:false,batteryPercent:90}),-1);
console.log('PASS '+passed+' geometry profiles + 5 unchanged behavior checks; no QML runtime or font rendering tested');
