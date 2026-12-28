const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'candidate','CoverLogic.js'),'utf8').replace(/^\.pragma library[\r\n]+/,'');
const ctx = vm.createContext({});
vm.runInContext(source,ctx);
const tests = [
  ['valid portrait upward swipe',()=>assert.equal(ctx.shouldReveal(240,660,242,588),true)],
  ['bottom-edge tap cannot reveal',()=>assert.equal(ctx.shouldReveal(240,703,244,704),false)],
  ['downward swipe cannot reveal',()=>assert.equal(ctx.shouldReveal(240,400,240,480),false)],
  ['horizontal swipe cannot reveal',()=>assert.equal(ctx.shouldReveal(40,500,220,499),false)],
  ['short non-tap drag cannot reveal',()=>assert.equal(ctx.shouldReveal(240,600,240,570),false)],
  ['click cannot reveal',()=>assert.equal(ctx.shouldReveal(240,600,240,600),false)],
  ['diagonal outside tolerance cannot reveal',()=>assert.equal(ctx.shouldReveal(50,600,200,520),false)],
  ['sideways-dominant swipe must not reveal',()=>assert.equal(ctx.shouldReveal(0,100,119,44),false)],
  ['threshold 56 px upward succeeds',()=>assert.equal(ctx.shouldReveal(240,600,240,544),true)],
  ['invalid coordinates fail safe',()=>assert.equal(ctx.shouldReveal(NaN,1,1,1),false)],
  ['absent status omits battery',()=>assert.equal(ctx.batteryPercent(null),-1)],
  ['unknown presence omits battery',()=>assert.equal(ctx.batteryPercent({batteryPercent:72}),-1)],
  ['battery absent despite percent',()=>assert.equal(ctx.batteryPercent({batteryPresent:false,batteryPercent:80}),-1)],
  ['out-of-range battery omitted',()=>assert.equal(ctx.batteryPercent({batteryPresent:true,batteryPercent:102}),-1)],
  ['not numeric battery omitted',()=>assert.equal(ctx.batteryPercent({batteryPresent:true,batteryPercent:"76"}),-1)],
  ['zero is a legitimate reading',()=>assert.equal(ctx.batteryPercent({batteryPresent:true,batteryPercent:0}),0)],
  ['percentage rounded only when present',()=>assert.equal(ctx.batteryPercent({batteryPresent:true,batteryPercent:81.7}),82)]
];
for (const [name,run] of tests){run();console.log('PASS '+name)}
console.log('TOTAL '+tests.length+' / '+tests.length);
