// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
C.Button {
    id: c
    property bool selected: false
    property bool compact: false
    property bool minimal:false
    property string mark: ""
    property string hint: ""
    property color ink: minimal ? (down?"#b1bdc7":"#f2f5fc") : (!enabled ? "#7d899a" : (selected || down ? "#132b27" : "#f2f5fc"))
    implicitWidth: Math.max(48, words.implicitWidth + 26)
    implicitHeight: 48
    focusPolicy: Qt.StrongFocus
    Accessible.name: hint || text
    background: Rectangle {
        radius: c.compact ? 15 : 12
        color: c.minimal ? "transparent" : (c.selected || c.down ? "#9ae3c5" : "#263449")
        border.color: c.visualFocus ? "#fff0b5" : (c.selected ? "#bdffe2" : "#526176")
        border.width: c.visualFocus ? 3 : (c.minimal?0:1)
    }
    contentItem: Item {
        Text {
            id: words; anchors.centerIn: parent; visible: !c.mark
            text: c.text; color: c.ink; font.pixelSize: 14; font.bold: true
        }
        Canvas {
            id: graphic; height: 24; width: 24; anchors.centerIn: parent; scale:c.minimal?0.82:1; visible: !!c.mark
            onPaint: {
              var p=getContext("2d"); p.reset(); p.lineJoin="round"; p.lineCap="round";
              p.strokeStyle=c.ink.toString(); p.lineWidth=1.9;
              if(c.mark==="settings"){
                  var yy=[6,12,18],xx=[9,16,7];
                  for(var j=0;j<3;j++){p.beginPath();p.moveTo(3,yy[j]);p.lineTo(xx[j]-2,yy[j]);p.moveTo(xx[j]+2,yy[j]);p.lineTo(21,yy[j]);p.stroke();p.beginPath();p.arc(xx[j],yy[j],2.2,0,2*Math.PI);p.stroke()}
              } else if(c.mark==="gamepad") {
                  p.beginPath();p.moveTo(6,7);p.quadraticCurveTo(3,7,2,16);p.quadraticCurveTo(2,20,6,17);p.lineTo(9,14);p.lineTo(15,14);p.lineTo(18,17);p.quadraticCurveTo(22,20,22,16);p.quadraticCurveTo(21,7,18,7);p.closePath();p.stroke();p.beginPath();p.moveTo(5,10.8);p.lineTo(10,10.8);p.moveTo(7.5,8.5);p.lineTo(7.5,13);p.stroke();p.fillStyle=c.ink.toString();p.fillRect(16,9,2,2);p.fillRect(18,11.5,2,2)
              } else if(c.mark==="keyboard") {
                  p.strokeRect(2,5,20,14);p.fillStyle=c.ink.toString();
                  for(var y=8;y<=12;y+=4)for(var x=5;x<20;x+=4)p.fillRect(x,y,1.65,1.65);
                  p.fillRect(7,15,10,1.4)
              }
            }
            Connections {target:c; function onInkChanged(){graphic.requestPaint()} function onMarkChanged(){graphic.requestPaint()}}
        }
    }
}
