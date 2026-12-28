// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
Item {
 id:g
 required property var element
 property color tone:"#ffffff"
 property bool selected:false
 property bool pressed:false
 property string label:""
 property int transparency:22
 readonly property real cornerRadius:(element.kind==="button"||element.kind==="multi")?Math.min(width,height)/2*(element.corner===null||element.corner===undefined?(element.shape==="rect"?20:100):element.corner)/100:Math.min(width,height)/2
 property string caption:""
 property real axisX:0
 property real axisY:0
 Item {anchors.fill:parent;opacity:1-g.transparency/100
 Rectangle {anchors.fill:parent;radius:g.cornerRadius;color:g.pressed?"#25ffffff":"transparent";border.width:1.4;border.color:"#d1d7df"}
 Column {
  visible:g.element.kind==="button"||g.element.kind==="multi"; anchors.centerIn:parent;spacing:1;width:parent.width-6
  Text {width:parent.width;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;color:g.tone;font.pixelSize:Math.max(13,Math.min(24,g.width*.40,g.width/Math.max(1,g.label.length*.71)));font.bold:true;style:Text.Outline;styleColor:"#202020";text:g.label}
  Text {visible:!!g.caption;width:parent.width;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight;color:"#eef1f4";font.pixelSize:Math.max(8,Math.min(12,g.width*.17));text:g.caption}
 }
 Item {
  visible:g.element.kind==="dpad";anchors.fill:parent;anchors.margins:g.width*.1
  Rectangle {width:parent.width*.36;height:parent.height*.86;anchors.centerIn:parent;color:"transparent";border.color:"#b9c2cc";radius:5}
  Rectangle {height:parent.height*.36;width:parent.width*.86;anchors.centerIn:parent;color:"#465d64";radius:5}
  Text{anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.02;text:"↑";color:g.tone;font.pixelSize:parent.width*.2}
  Text{anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.73;text:"↓";color:g.tone;font.pixelSize:parent.width*.2}
  Text{anchors.verticalCenter:parent.verticalCenter;x:parent.width*.02;text:"←";color:g.tone;font.pixelSize:parent.width*.2}
  Text{anchors.verticalCenter:parent.verticalCenter;x:parent.width*.75;text:"→";color:g.tone;font.pixelSize:parent.width*.2}
 }
 Item {
  visible:g.element.kind==="analog";anchors.fill:parent
  Rectangle {anchors.centerIn:parent;width:parent.width*.8;height:width;color:"transparent";border.color:"#d1d7df";radius:width/2}
  Rectangle {width:parent.width*.43;height:width;x:(parent.width-width)/2+g.axisX*parent.width*.22;y:(parent.height-height)/2+g.axisY*parent.height*.22;color:"#303840";border.color:"#d1d7df";radius:width/2}
 }
 }
 Rectangle{anchors.fill:parent;visible:g.selected;color:"transparent";border.color:"#f4f8ff";border.width:3;radius:g.cornerRadius}
}
