// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import "ControlProfiles.js" as Controls
import "I18n.js" as L
Item {
 id:ed
 required property var surfaceItem
 property string selectedId:""
 property bool adding:false
 property bool globalOpen:false
 property bool specificOpen:false
 property string inspectorTab:"look"
 property bool saving:false
 onSelectedIdChanged:inspectorTab="look"
 property bool previewOnly:false
 property string fail:""
 readonly property var draft:surfaceItem.draft
 readonly property var elements:draft?Controls.layoutFor(draft):[]
 readonly property string orient:width>=height?"landscape":"portrait"
 readonly property var selected:elements.find(function(e){return e.id===selectedId})||null
 function clear(){selectedId="";adding=false;globalOpen=false;specificOpen=false;previewOnly=false;saving=false;fail=""}
 onVisibleChanged:clear()
 function tr(k){return surfaceItem.tr(k)}
 function modify(changes){
  if(!selected||previewOnly)return false
  var n=Controls.setElement(draft,selected.id,changes);if(!n){fail=tr("layoutError");return false}
  surfaceItem.draft=n;fail="";return true
 }
 function moveTo(id,cx,cy,size,sizeH){
  if(previewOnly||!draft||id!==selectedId)return false
  return modify({[orient]:Controls.normalized(cx,cy,safe.width,safe.height,size,sizeH)})
 }
 function add(kind,shape){
  if(previewOnly||!draft)return false
  var n=Controls.newElement(draft,kind,shape);if(!n)return false
  if(draft.style==="pad"&&(kind==="dpad"||kind==="analog")){var dd=n.draft;["PAD_UP","PAD_RIGHT","PAD_DOWN","PAD_LEFT"].forEach(function(k,i){dd=Controls.setBinding(dd,n.id,i,k)});n.draft=dd}
  surfaceItem.draft=n.draft;selectedId=n.id;adding=false;specificOpen=false;if(kind==="button"||kind==="multi")inspectorTab="bindings";return true
 }
 function displayBinding(code){return Controls.themedBinding(code,Controls.themeFor(draft))||L.binding(code,surfaceItem.uiLocale)}
 function addSpecific(code){var n=Controls.newSpecific(draft,code);if(!n)return;surfaceItem.draft=n.draft;selectedId=n.id;adding=false;specificOpen=false}
 function updateTheme(t){var p=Controls.setTheme(draft,t);if(p){surfaceItem.draft=p;selectedId="";inspectorTab="look"}}
 function globalChange(k,v){var n=Controls.setGlobalVisual(draft,k,v);if(n)surfaceItem.draft=n}
 function removeSelected(){if(!selected||previewOnly)return;var n=Controls.removeElement(draft,selected.id);if(n){surfaceItem.draft=n;selectedId=""}}
 function bind(i,key){var n=selected?Controls.setBinding(draft,selected.id,i,key):null;if(n){surfaceItem.draft=n;fail=""}else fail=tr("bindingConflict")}
 function addBinding(){var next=selected?Controls.addBindingRow(draft,selected.id):null;if(next)surfaceItem.draft=next}
 function removeBinding(i){var next=selected?Controls.removeBindingRow(draft,selected.id,i):null;if(next)surfaceItem.draft=next}
 Rectangle{anchors.fill:parent;color:"#55000000"}
 Item{
  id:safe;objectName:"editorCanvas";x:surfaceItem.safeLeft;y:surfaceItem.safeTop
  width:Math.max(0,ed.width-surfaceItem.safeLeft-surfaceItem.safeRight)
  height:Math.max(0,ed.height-surfaceItem.safeTop-surfaceItem.safeBottom)
  // This local background deselects an item. It never emits a gameplay edge.
  MouseArea{anchors.fill:parent;enabled:!ed.previewOnly;onClicked:{ed.selectedId="";ed.adding=false;ed.globalOpen=false}}
  Repeater{
   model:ed.elements.length
   delegate:Item {
    id:handle;required property int index;readonly property var e:ed.elements[index]
    readonly property var geom:e?Controls.geometry(e,safe.width,safe.height,ed.orient,ed.draft):({x:0,y:0,w:0,h:0})
    objectName:e?"edit_"+e.id:"";x:geom.x;y:geom.y;width:geom.w;height:geom.h
    z:e&&ed.selectedId===e.id?2:1
    VisualGlyph{
      anchors.fill:parent;element:handle.e||{kind:"button",shape:"round"};selected:!!handle.e&&ed.selectedId===handle.e.id&&!ed.previewOnly;transparency:Controls.effectiveTransparency(handle.e,ed.draft);tone:Controls.colorFor(handle.e,ed.draft)
      label:handle.e&&handle.e.kind==="multi"?(handle.e.bindings.length?handle.e.bindings.length+"×":"—"):handle.e&&handle.e.kind==="button"?(handle.e.bindings.length?(Controls.compactBinding(handle.e.bindings[0])||ed.displayBinding(handle.e.bindings[0])):"—"):""
      caption:handle.e&&handle.e.text?handle.e.text:handle.e&&Controls.subtitleFor(handle.e,ed.draft)?(ed.draft.family==="stk"?L.action(ed.draft.family,handle.e.label,handle.index,ed.surfaceItem.uiLocale):""):""
    }
    MouseArea {
     anchors.fill:parent;enabled:!ed.previewOnly&&!!handle.e;preventStealing:true
     property real dx:0;property real dy:0
     onPressed:function(m){ed.selectedId=handle.e.id;ed.adding=false;ed.globalOpen=false;dx=m.x-handle.width/2;dy=m.y-handle.height/2}
     onPositionChanged:function(m){if(pressed&&handle.e&&ed.selectedId===handle.e.id){var pos=mapToItem(safe,m.x,m.y);ed.moveTo(handle.e.id,pos.x-dx,pos.y-dy,handle.width,handle.height)}}
    }
   }
  }
 }
 Rectangle{
  id:toolbar;anchors.top:parent.top;anchors.topMargin:surfaceItem.safeTop;anchors.horizontalCenter:parent.horizontalCenter
  width:Math.min(ed.width-surfaceItem.safeLeft-surfaceItem.safeRight,730);height:ed.width>600?67:104
  radius:14;color:"#1b232c";border.color:"#4e626b";opacity:.98
  Column{
   anchors.fill:parent;anchors.margins:7;spacing:4
   Row {
    width:parent.width;spacing:6
    Text{height:24;verticalAlignment:Text.AlignVCenter;color:"#edf5fa";font.bold:true;font.pixelSize:14;text:ed.tr("visualEdit")+" · "+ed.tr(surfaceItem.editingStyle==="pc"?"pc":"gamepad")}
    Text{visible:ed.width>690;height:24;verticalAlignment:Text.AlignVCenter;color:"#a5bcc3";font.pixelSize:11;text:ed.tr(ed.previewOnly?"showLayout":"dragHint")}
   }
   Flow{
    width:parent.width;spacing:5
    Chip{objectName:"cancelVisual";text:ed.tr("cancel");height:32;onClicked:surfaceItem.cancelDraft()}
    Chip{objectName:"addVisual";text:"+ "+ed.tr("addControl");height:32;visible:!ed.previewOnly;onClicked:{ed.adding=!ed.adding;ed.selectedId="";ed.globalOpen=false;ed.specificOpen=false}}
    Chip{objectName:"globalVisual";visible:!ed.previewOnly;text:ed.tr("globalControls");height:32;onClicked:{ed.globalOpen=!ed.globalOpen;ed.selectedId="";ed.adding=false}}
    Chip{objectName:"previewVisual";text:ed.tr(ed.previewOnly?"visualEdit":"showLayout");height:32;onClicked:{ed.previewOnly=!ed.previewOnly;ed.selectedId="";ed.adding=false;ed.globalOpen=false}}
    Chip{objectName:"saveVisual";text:ed.tr("saveLayout");selected:true;height:32;onClicked:{ed.saving=true;ed.selectedId="";ed.adding=false;ed.globalOpen=false}}
   }
  }
 }
 Rectangle{
  id:addPanel;objectName:"addPanel";visible:ed.adding&&!ed.previewOnly
  anchors.centerIn:parent;width:Math.min(360,ed.width-36);height:ed.draft&&ed.draft.style==="pad"?310:270;radius:16;color:"#202b36";border.color:"#657b84";z:12
  Column{
   anchors.fill:parent;anchors.margins:12;spacing:6
   Text{text:ed.tr("addControl");color:"#edf5fa";font.bold:true;font.pixelSize:18}
   Chip{visible:ed.draft&&ed.draft.style==="pad";objectName:"specificButtons";height:34;text:ed.tr(ed.specificOpen?"genericButtons":"specific");onClicked:ed.specificOpen=!ed.specificOpen}
   Grid{visible:!ed.specificOpen;columns:2;spacing:7
     Chip{objectName:"addRound";width:(addPanel.width-31)/2;height:60;text:ed.tr("roundButton");onClicked:ed.add("button","round")}
     Chip{objectName:"addRect";width:(addPanel.width-31)/2;height:60;text:ed.tr("rectButton");onClicked:ed.add("button","rect")}
     Chip{objectName:"addAnalog";width:(addPanel.width-31)/2;height:60;text:ed.tr("analog");onClicked:ed.add("analog","round")}
     Chip{objectName:"addDpad";width:(addPanel.width-31)/2;height:60;text:ed.tr("dpad");onClicked:ed.add("dpad","round")}
     Chip{objectName:"addMulti";width:(addPanel.width-31)/2;height:60;text:ed.tr("multi");onClicked:ed.add("multi","round")}
   }
   Grid{visible:ed.specificOpen;columns:3;spacing:7;Repeater{model:["PAD_A","PAD_B","PAD_X","PAD_Y","PAD_START","PAD_LB","PAD_RB","PAD_LT","PAD_RT"];delegate:Chip{required property string modelData;width:(addPanel.width-38)/3;height:48;text:ed.displayBinding(modelData);onClicked:ed.addSpecific(modelData)}}}
   Chip{text:ed.tr("back");height:30;onClicked:{ed.adding=false;ed.specificOpen=false}}
  }
 }
 Rectangle{
  id:saveDialog;visible:ed.saving;anchors.centerIn:parent;width:Math.min(430,ed.width-36);height:154;radius:14;color:"#202b36";border.color:"#627881";z:14
  Column{anchors.fill:parent;anchors.margins:12;spacing:8
    Text{text:ed.tr("saveLayout");font.bold:true;font.pixelSize:17;color:"#edf5fa"}
    C.TextField{width:parent.width;height:42;text:surfaceItem.draftName;maximumLength:48;placeholderText:ed.tr("saveName");onTextEdited:surfaceItem.draftName=text;color:"#edf5fa";background:Rectangle{radius:8;color:"#263449";border.color:"#526176"}}
    Row{spacing:6;Chip{text:ed.tr("saveLayout");selected:true;height:36;onClicked:if(surfaceItem.saveDraft())ed.saving=false} Chip{text:ed.tr("cancel");height:36;onClicked:ed.saving=false}}
  }
 }
 Rectangle{
  id:inspector;objectName:"controlInspector";visible:(ed.selected!==null||ed.globalOpen)&&!ed.adding&&!ed.previewOnly&&!ed.saving
  width:Math.min(300,ed.width-surfaceItem.safeLeft-surfaceItem.safeRight)
  x:ed.selected&&ed.selected[ed.orient].x>.57?surfaceItem.safeLeft:ed.width-width-surfaceItem.safeRight
  y:toolbar.y+toolbar.height+8;height:Math.min(ed.height-y-surfaceItem.safeBottom,fields.implicitHeight+20)
  color:"#202b36";radius:14;border.color:"#627881";z:10
  Flickable{
   anchors.fill:parent;anchors.margins:10;clip:true;contentWidth:width;contentHeight:fields.implicitHeight
   C.ScrollBar.vertical:C.ScrollBar{}
   Column{
    id:fields;width:parent.width;spacing:5
    readonly property bool simple:!!ed.selected&&["button","multi"].includes(ed.selected.kind)
    Text{width:parent.width;elide:Text.ElideRight;text:ed.globalOpen?ed.tr("globalSettings"):(ed.selected?(ed.selected.kind==="button"?ed.tr("controlConfig")+": "+(ed.selected.bindings.length?ed.displayBinding(ed.selected.bindings[0]):ed.tr("unbound")):ed.tr(ed.selected.kind)):ed.tr("controlConfig"));font.pixelSize:17;font.bold:true;color:"#edf5fa"}
    Row{visible:!ed.globalOpen;spacing:6
      Chip{objectName:"lookTab";height:34;text:ed.tr("appearance");selected:ed.inspectorTab==="look";onClicked:ed.inspectorTab="look"}
      Chip{objectName:"bindTab";height:34;text:ed.tr("bindings");selected:ed.inspectorTab==="bindings";onClicked:ed.inspectorTab="bindings"}
    }
    Column{
     width:parent.width;spacing:3;visible:ed.globalOpen||ed.inspectorTab==="look"
     // Button editor has exactly four independent appearance sliders. Inherited
     // width/height follow the profile global size until explicitly overridden.
     SliderRow{
      visible:ed.globalOpen||!fields.simple;label:ed.tr(ed.globalOpen?"sizeGlobal":"size")
      fromValue:60;toValue:250;v:ed.globalOpen?Controls.globalVisual(ed.draft).size:Controls.effectiveSize(ed.selected,ed.draft)
      inherited:!ed.globalOpen&&!!ed.selected&&ed.selected.scale===null
      hasReset:!ed.globalOpen&&!!ed.selected&&ed.selected.scale!==null;onAdjusted:function(n){ed.globalOpen?ed.globalChange("size",n):ed.modify({scale:n})};onReset:ed.modify({scale:null})
     }
     SliderRow{
      objectName:"controlWidth";visible:!ed.globalOpen&&fields.simple;label:ed.tr("width");fromValue:60;toValue:250
      v:ed.selected&&ed.selected.widthPct!==null?ed.selected.widthPct:Controls.effectiveSize(ed.selected,ed.draft)
      inherited:!!ed.selected&&ed.selected.widthPct===null;hasReset:!!ed.selected&&ed.selected.widthPct!==null
      onAdjusted:function(n){ed.modify({widthPct:n})};onReset:ed.modify({widthPct:null})
     }
     SliderRow{
      objectName:"controlHeight";visible:!ed.globalOpen&&fields.simple;label:ed.tr("height");fromValue:60;toValue:250
      v:ed.selected&&ed.selected.heightPct!==null?ed.selected.heightPct:Controls.effectiveSize(ed.selected,ed.draft)
      inherited:!!ed.selected&&ed.selected.heightPct===null;hasReset:!!ed.selected&&ed.selected.heightPct!==null
      onAdjusted:function(n){ed.modify({heightPct:n})};onReset:ed.modify({heightPct:null})
     }
     SliderRow{
      objectName:"controlCorners";visible:!ed.globalOpen&&fields.simple;label:ed.tr("corners");fromValue:0;toValue:100
      v:ed.selected?(ed.selected.corner===null?(ed.selected.shape==="round"?100:20):ed.selected.corner):100
      hasReset:!!ed.selected&&ed.selected.corner!==null;onAdjusted:function(n){ed.modify({corner:n})};onReset:ed.modify({corner:null})
     }
     SliderRow{
      objectName:"controlAlpha";label:ed.tr(ed.globalOpen?"transparencyGlobal":"transparency");fromValue:0;toValue:90
      v:ed.globalOpen?Controls.globalVisual(ed.draft).transparency:Controls.effectiveTransparency(ed.selected,ed.draft)
      inherited:!ed.globalOpen&&!!ed.selected&&ed.selected.alpha===null
      hasReset:!ed.globalOpen&&!!ed.selected&&ed.selected.alpha!==null
      onAdjusted:function(n){ed.globalOpen?ed.globalChange("transparency",n):ed.modify({alpha:n})};onReset:ed.modify({alpha:null})
     }
     Chip{visible:ed.globalOpen;objectName:"globalCaptions";height:34;text:ed.tr("actionCaptions")+": "+ed.tr(ed.draft&&ed.draft.visualDescriptions?"on":"off");onClicked:{var n=Controls.setDescriptions(ed.draft,!ed.draft.visualDescriptions);if(n)surfaceItem.draft=n}}
     DarkCombo{visible:ed.globalOpen&&!!ed.draft&&ed.draft.style==="pad";objectName:"visualTheme";width:parent.width;height:36;model:[ed.tr("xbox"),ed.tr("ps"),ed.tr("genericTheme")];currentIndex:["xbox","ps","generic"].indexOf(Controls.themeFor(ed.draft));onActivated:function(i){ed.updateTheme(["xbox","ps","generic"][i])}}
     Chip{visible:ed.globalOpen;objectName:"resetGlobalVisual";text:ed.tr("resetGlobal");height:34;onClicked:{ed.globalChange("size",100);ed.globalChange("transparency",22)}}
    }
    Column{
     width:parent.width;spacing:5;visible:!ed.globalOpen&&ed.inspectorTab==="bindings"
     Text{visible:!!ed.selected&&ed.selected.kind==="multi";width:parent.width;wrapMode:Text.Wrap;color:"#a9c5c8";font.pixelSize:12;text:ed.tr("manualOnly")}
     Text{visible:!!ed.selected&&ed.selected.bindings.length===0;text:ed.tr("unbound");font.pixelSize:13;color:"#cbd9df"}
     Repeater{
      model:ed.selected?ed.selected.bindings.length:0
      delegate:Row{
       id:bindRow;required property int index;width:fields.width;spacing:5
       Text{width:55;height:38;verticalAlignment:Text.AlignVCenter;color:"#cbd9df";font.pixelSize:11;text:ed.selected&&ed.selected.kind==="multi"?ed.tr("action")+" "+(bindRow.index+1):ed.selected&&ed.selected.kind==="button"?ed.tr("binding"):ed.tr(["upDirection","right","downDirection","left"][bindRow.index])}
       DarkCombo{objectName:"visualBinding"+bindRow.index;width:parent.width-60-(fields.simple?40:0);height:38;property var codes:ed.draft?Controls.allowed[ed.draft.style]:[];model:codes.map(function(k){return ed.displayBinding(k)});currentIndex:ed.selected?Math.max(0,codes.indexOf(ed.selected.bindings[bindRow.index])):0;Accessible.name:ed.tr("binding");onActivated:function(i){ed.bind(bindRow.index,codes[i])}}
       Chip{objectName:"removeAction"+bindRow.index;visible:fields.simple;width:34;height:38;text:"−";hint:ed.tr("removeAction");onClicked:ed.removeBinding(bindRow.index)}
      }
     }
     Chip{objectName:"addAction";visible:fields.simple&&!!ed.selected&&ed.selected.bindings.length<10;text:"+ "+ed.tr("addAction");height:34;onClicked:ed.addBinding()}
     C.TextField{visible:fields.simple;objectName:"customLabel";width:parent.width;height:36;maximumLength:24;placeholderText:ed.tr("customLabel");placeholderTextColor:"#9ab0bd";text:ed.selected&&ed.selected.text!==null?ed.selected.text:"";color:"#eef1f4";background:Rectangle{radius:8;color:"#263449";border.color:"#526176"} onEditingFinished:ed.modify({text:text.trim()||null})}
     DarkCombo{visible:fields.simple;objectName:"symbolColor";width:parent.width;height:36;property var colors:[null].concat(Controls.palette);model:[ed.tr("defaultColor"),ed.tr("white"),ed.tr("green"),ed.tr("red"),ed.tr("blue"),ed.tr("yellow"),ed.tr("pink"),ed.tr("gray")];currentIndex:ed.selected?Math.max(0,colors.indexOf(ed.selected.ink)):0;onActivated:function(i){ed.modify({ink:colors[i]})}}
     Chip{visible:fields.simple&&ed.draft&&ed.draft.family==="stk"&&!!ed.selected&&!ed.selected.text;objectName:"captionToggle";height:34;text:ed.tr("actionCaptions")+": "+ed.tr(Controls.subtitleFor(ed.selected,ed.draft)?"on":"off");onClicked:ed.modify({subtitle:!Controls.subtitleFor(ed.selected,ed.draft)})}
     Text{visible:!!ed.fail;width:parent.width;wrapMode:Text.Wrap;color:"#ffb9aa";text:ed.fail}
    }
    Row{spacing:5
     Chip{objectName:"removeVisual";visible:!ed.globalOpen;text:ed.tr("remove");height:33;onClicked:ed.removeSelected()}
     Chip{text:ed.tr("done");height:33;onClicked:{ed.selectedId="";ed.globalOpen=false}}
    }
   }
  }
 }
 component SliderRow:Column{
  id:r;width:parent.width;spacing:0
  required property string label
  required property int fromValue
  required property int toValue
  required property int v
  property bool inherited:false
  property bool hasReset:false
  signal adjusted(int n)
  signal reset()
  Row{
   width:parent.width;spacing:4
   Text{width:parent.width-(r.hasReset?32:0);height:18;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight;text:r.label+": "+r.v+"%"+(r.inherited?" · "+ed.tr("inherited"):"");color:"#b8cdce";font.pixelSize:12}
   Chip{visible:r.hasReset;width:28;height:23;text:"↶";hint:ed.tr("useGlobal");onClicked:r.reset()}
  }
  C.Slider{width:parent.width;height:30;from:r.fromValue;to:r.toValue;stepSize:1;value:r.v;Accessible.name:r.label;onMoved:r.adjusted(Math.round(value))}
 }
}
