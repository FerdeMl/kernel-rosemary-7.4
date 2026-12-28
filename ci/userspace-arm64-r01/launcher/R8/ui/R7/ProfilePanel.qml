// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import "ControlProfiles.js" as Controls
import "I18n.js" as L
Rectangle {
 id:page;required property var surfaceItem;radius:16;color:"#142032";border.color:"#576c7e"
 Column {
  anchors.fill:parent;anchors.margins:12;spacing:8
  Text{text:page.surfaceItem.tr("profileLibrary");font.bold:true;font.pixelSize:20;color:"#f3f7fa"}
  Text{width:parent.width;wrapMode:Text.Wrap;text:page.surfaceItem.tr("profileHint");color:"#b9c8d1";font.pixelSize:13}
  Repeater {
   model:["pad","pc"]
   delegate:Column {
    id:slot;required property string modelData;property string kind:modelData;width:parent.width;spacing:4
    Text{text:page.surfaceItem.tr(slot.kind==="pad"?"gamepad":"pc");font.bold:true;font.pixelSize:12;color:"#9dddbd"}
    Row {width:parent.width;spacing:6
     DarkCombo {
      id:choice;objectName:"profile_"+slot.kind; width:parent.width-editor.width-6
      property var options:Controls.forStyle(page.surfaceItem.controlLibrary,slot.kind)
      model:options.map(function(p){return L.label(p,page.surfaceItem.uiLocale)})
      currentIndex:Math.max(0,options.findIndex(function(p){return p.id===page.surfaceItem.selectedSlots[slot.kind]}))
      Accessible.name:page.surfaceItem.tr(slot.kind==="pad"?"gamepad":"pc")
      onActivated:function(i){page.surfaceItem.assignControl(slot.kind,options[i].id)}
     }
     Chip{id:editor;objectName:"edit_"+slot.kind;text:page.surfaceItem.tr("edit");onClicked:page.surfaceItem.editControl(slot.kind)}
    }
   }
  }
  Chip{objectName:"profilesBack";text:page.surfaceItem.tr("back");onClicked:page.surfaceItem.closeProfiles()}
 }
}
