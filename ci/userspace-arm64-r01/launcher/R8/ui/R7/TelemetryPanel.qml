// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import "HudPrefs.js" as Hud
Rectangle{
 id:page;required property var surfaceItem;radius:16;color:"#142032";border.color:"#576c7e"
 Flickable{
  anchors.fill:parent;anchors.margins:12;clip:true;contentWidth:width;contentHeight:col.implicitHeight;C.ScrollBar.vertical:C.ScrollBar{}
  Column{
   id:col;width:parent.width;spacing:6
   Text{width:parent.width;wrapMode:Text.Wrap;text:page.surfaceItem.tr(page.surfaceItem.androidRoute?"telemetry":"hudSettings");font.bold:true;font.pixelSize:20;color:"#edf5fa"}
   Text{width:parent.width;wrapMode:Text.Wrap;text:page.surfaceItem.tr(page.surfaceItem.androidRoute?"hostNotice":"requested");font.pixelSize:12;color:"#a9bccb"}
   Row {spacing:5;Repeater{model:["simple","complete","custom"];delegate:Chip{required property string modelData;height:36;text:page.surfaceItem.tr(modelData);selected:page.surfaceItem.hudPrefs.preset===modelData;onClicked:page.surfaceItem.updateHud(modelData==="custom"?Object.assign({},page.surfaceItem.hudPrefs,{preset:"custom"}):Hud.preset(modelData,page.surfaceItem.androidRoute))}}}
   Grid{
    id:g;columns:col.width>=580?3:(col.width>=380?2:1);spacing:4
    Repeater{
     model:page.surfaceItem.androidRoute?Hud.host:Hud.keys
     delegate:Chip{required property string modelData;objectName:"metric_"+modelData;width:(col.width-(g.columns-1)*g.spacing)/g.columns;height:33;text:(selected?"✓  ":"")+page.surfaceItem.tr(modelData);selected:page.surfaceItem.hudPrefs.metrics.includes(modelData);onClicked:page.surfaceItem.updateHud(Hud.toggle(page.surfaceItem.hudPrefs,modelData,page.surfaceItem.androidRoute))}
    }
   }
   Grid{columns:col.width>=600?2:1;spacing:5
    Repeater{model:[{key:"position",v:Hud.positions,n:["topLeft","topRight","bottomLeft","bottomRight"]},{key:"alpha",v:[0,0.25,0.45,0.75,1]}];delegate:DarkCombo{required property var modelData;height:38;width:col.width>=600?(col.width-5)/2:col.width;model:modelData.v.map(function(v,i){return (modelData.n?page.surfaceItem.tr(modelData.n[i]):page.surfaceItem.tr(modelData.key==="scale"?"scale":"opacity")+": "+Math.round((modelData.key==="alpha"?1-v:v)*100)+"%")});currentIndex:Math.max(0,modelData.v.indexOf(page.surfaceItem.hudPrefs[modelData.key]));onActivated:function(i){page.surfaceItem.updateHud(Hud.change(page.surfaceItem.hudPrefs,modelData.key,modelData.v[i],page.surfaceItem.androidRoute))}}}
   }
   Row{
    width:parent.width;spacing:8
    Text{height:40;verticalAlignment:Text.AlignVCenter;color:"#cbd9df";font.pixelSize:13;text:page.surfaceItem.tr("scale")+": "+Math.round(page.surfaceItem.hudPrefs.scale*100)+"%"}
    C.Slider{objectName:"hudScale";width:Math.max(100,parent.width-170);height:40;from:60;to:160;stepSize:1;value:Math.round(page.surfaceItem.hudPrefs.scale*100);Accessible.name:page.surfaceItem.tr("scale");onMoved:page.surfaceItem.updateHud(Hud.change(page.surfaceItem.hudPrefs,"scale",Math.round(value)/100,page.surfaceItem.androidRoute))}
   }
   Row {spacing:6;Chip{text:page.surfaceItem.tr("reset");height:38;onClicked:page.surfaceItem.updateHud(Hud.preset("simple",page.surfaceItem.androidRoute))}Chip{text:page.surfaceItem.tr("back");height:38;onClicked:page.surfaceItem.closeProfiles()}}
  }
 }
}
