const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const file=fs.readFileSync(require('node:path').join(__dirname,'candidate','Main.qml'),'utf8');
const s=file.slice(file.indexOf('function rosemaryBack('),file.indexOf('function switchToPage('));
function test(name,changes,expected,action=[]){let calls=[];let c={anim:{running:false},yAnim:{running:false},QQC2:{Overlay:{overlay:{visible:false}}},pageStack:{layers:{busy:false,depth:1},depth:1,currentIndex:0,currentItem:{objectName:'Time'},goBack(){calls.push('back')}}};c.root={active:true,getPage(name){return name},switchToPage(name,depth){calls.push([name,depth])}};changes(c);vm.createContext(c);vm.runInContext(s,c);a.equal(c.rosemaryBack(),expected);a.deepEqual(calls,action);console.log('PASS '+name)}
for(const p of ['Time','Alarms','Timers','Stopwatch'])test(p+' root preserves background process',c=>c.pageStack.currentItem.objectName=p,2);
test('settings root returns Time',c=>c.pageStack.currentItem.objectName='Settings',1,[['Time',0]]);
for(const p of ['Timer','Settings'])test(p+' nested uses native Kirigami back',c=>Object.assign(c.pageStack,{depth:2,currentIndex:1,currentItem:{objectName:p}}),1,['back']);
test('About marked read-only supports Back',c=>Object.assign(c.pageStack,{depth:3,currentIndex:2,currentItem:{rosemaryReadOnlyBack:true}}),1,['back']);
test('unnamed editor not discarded',c=>Object.assign(c.pageStack,{depth:2,currentIndex:1,currentItem:{objectName:''}}),0);
test('unrecognized root refused',c=>c.pageStack.currentItem.objectName='x',0);
test('modal overlay refused',c=>c.QQC2.Overlay.overlay.visible=true,0);
test('layered editor refused',c=>c.pageStack.layers.depth=2,0);
test('animation no action',c=>c.anim.running=true,0);
test('inactive window no action',c=>c.root.active=false,0);
test('empty current item no action',c=>c.pageStack.currentItem=null,0);
test('ambiguous root with more pages refused',c=>c.pageStack.depth=3,0);
