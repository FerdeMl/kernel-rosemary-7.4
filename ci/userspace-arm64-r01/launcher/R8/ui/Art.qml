// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
Item {
 id:a; property string route:"arm64"; property color ink:"#a9e8ad"; property bool compact:false
 onRouteChanged:c.requestPaint();onInkChanged:c.requestPaint();onWidthChanged:c.requestPaint();onHeightChanged:c.requestPaint()
 Canvas{
  id:c;anchors.fill:parent
  onPaint:{var p=getContext("2d"),w=width,h=height;if(!w||!h)return;p.clearRect(0,0,w,h);
   var scheme={arm64:["#19352a","#344d36"],android:["#482b32","#594744"],amd64:["#1e3544","#344c59"],win64:["#302e48","#443e61"],win32:["#302e48","#443e61"],winarm64:["#302e48","#443e61"],i386:["#443928","#4e4b35"]}[a.route]||["#263936","#39514c"];
   var bg=p.createLinearGradient(0,0,w,h);bg.addColorStop(0,scheme[0]);bg.addColorStop(1,scheme[1]);p.fillStyle=bg;p.fillRect(0,0,w,h);
   var idx=["arm64","android","amd64","win64","i386","win32","winarm64"].indexOf(a.route);
   p.save();p.scale(w/360,h/150);p.strokeStyle=a.ink;p.lineWidth=1.3;
   function line(points,alpha,thick){p.globalAlpha=alpha;p.lineWidth=thick;p.beginPath();p.moveTo(points[0],points[1]);for(var q=2;q<points.length;q+=2)p.lineTo(points[q],points[q+1]);p.stroke()}
   function ring(x,y,r,alpha){p.globalAlpha=alpha;p.beginPath();p.arc(x,y,r,0,6.284);p.stroke()}
   if(idx===0){ // Winding road; two edges, broken centre line.
    function track(d){p.beginPath();p.moveTo(-25,166+d);p.bezierCurveTo(38,109+d,98,148+d,128,91+d);p.bezierCurveTo(149,46+d,97,23+d,155,17+d);p.bezierCurveTo(216,12+d,190,88+d,247,62+d);p.bezierCurveTo(277,48+d,287,10+d,373,17+d);p.stroke()}
    for(var k=0;k<2;k++){p.lineWidth=k?1.5:16;p.globalAlpha=k?.85:.20;track(0)}
    p.setLineDash([7,9]);p.lineWidth=1.2;p.globalAlpha=.54;track(0);p.setLineDash([]);
    for(var n=0;n<4;n++)line([240+n*17,150,345+n*17,70],.15,1)
   }else if(idx===1){ // Planet, small satellite and nested orbits.
    p.lineWidth=1.5;p.fillStyle=a.ink;p.globalAlpha=.25;p.beginPath();p.arc(217,89,44,0,6.284);p.fill();
    p.save();p.translate(217,89);p.rotate(-.32);p.scale(1,.47);for(var rad=65;rad<=125;rad+=17)ring(0,0,rad,.54);p.restore();ring(217,89,44,.92);ring(127,104,6,.85);
    for(var n=0;n<18;n++){p.globalAlpha=.30;p.fillRect(15+((n*67)%340),17+((n*39)%115),2,2)}
   }else if(idx===2){ // Topographic mountains.
    p.fillStyle=a.ink;p.globalAlpha=.13;p.beginPath();p.moveTo(-6,123);p.lineTo(88,55);p.lineTo(138,91);p.lineTo(202,17);p.lineTo(299,93);p.lineTo(366,52);p.lineTo(366,150);p.lineTo(-6,150);p.fill();
    for(var k=0;k<6;k++)line([-8,123+k*6,88,55+k*10,138,91+k*7,202,17+k*12,299,93+k*8,366,52+k*8],.80-k*.095,k?1.2:2);
    ring(261,27,10,.65)
   }else if(idx===4){ // Angular circuitry for the 32-bit example.
    for(var n=0;n<7;n++){var y=18+n*17;line([-8,y,48+n*8,y,78+n*8,y+25,144+n*8,y+25,162+n*7,y+12,275+n*6,y+12],.22+(n%3)*.2,1.8);ring(277+n*6,y+12,3,.73)}
    p.lineWidth=1;for(var n=0;n<4;n++)line([305+n*11,-5,305+n*11,110-n*12,367,160-n*12],.29,1.1)
   }else{ // Three offset time dials and slanted speed marks.
    p.lineWidth=2;for(var k=0;k<6;k++){p.globalAlpha=.20+.08*k;p.beginPath();p.arc(228,86,24+k*10,-2.8,.68);p.stroke()}
    line([228,86,262,47],.9,2.4);ring(228,86,4,.8);
    for(var n=0;n<7;n++)line([8+n*9,132-n*13,105+n*12,75-n*13],.20+(n%3)*.12,2)
   }
   p.globalAlpha=.38;p.lineWidth=1;for(var z=0;z<5;z++){p.fillStyle=a.ink;p.fillRect(13+z*5,13,2,2)}p.restore();
  }
 }
}