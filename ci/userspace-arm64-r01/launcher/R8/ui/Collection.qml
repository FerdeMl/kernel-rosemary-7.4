// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import "Library.js" as Lib
Item{
 id:page;required property var host
 readonly property var matches:Lib.search(host.rows,host.category,host.searchText)
 readonly property bool compact:width<640
 function t(p,e){return host.t(p,e)}
 ColumnLayout{
  anchors.fill:parent;spacing:page.compact?10:14
  RowLayout{Layout.fillWidth:true;spacing:7
   Rectangle{width:9;height:9;radius:3;color:"#b5ebbc";rotation:45}
   Text{text:page.t("ROSEMARY   /   CENTRO DE JOGOS","ROSEMARY   /   GAME CENTER");font.pixelSize:11;font.weight:Font.DemiBold;font.letterSpacing:1.6;color:"#a2b7a9"}
   Item{Layout.fillWidth:true}
   Text{visible:page.host.isDemo;text:page.t("PRÉVIA","PREVIEW");font.pixelSize:10;font.weight:Font.Bold;font.letterSpacing:1.3;color:"#b3c5b7"}
  }
  RowLayout{Layout.fillWidth:true;spacing:8
   Text{Layout.fillWidth:true;text:page.t("Biblioteca","Library");font.pixelSize:page.compact?34:42;font.weight:Font.DemiBold;color:"#eef4ed";elide:Text.ElideRight}
   Action{objectName:"addButton";text:page.t("+  Adicionar","+  Add game");filled:true;enabled:page.host.writable;onClicked:page.host.openImport()}
  }
  C.TextField{id:search;objectName:"searchField";Layout.fillWidth:true;Layout.preferredHeight:43;leftPadding:15;rightPadding:12;font.pixelSize:14;color:"#f3f5ef";placeholderTextColor:"#9eada3";selectByMouse:true;placeholderText:page.t("Buscar por nome, sistema ou arquitetura","Search by name, system or architecture");text:page.host.searchText;onTextEdited:page.host.searchText=text
   background:Rectangle{radius:10;color:"#19251f";border.color:search.activeFocus?"#a9e8ad":"#334139"}
  }
  RowLayout{Layout.fillWidth:true;spacing:5
   Repeater{model:["all","linux","android","windows"];delegate:Action{required property string modelData;objectName:"filter_"+modelData;text:modelData==="all"?page.t("Todos","All"):modelData[0].toUpperCase()+modelData.slice(1);filled:page.host.category===modelData;leftPadding:page.compact?8:14;rightPadding:leftPadding;onClicked:page.host.category=modelData}}
  }
  RowLayout{Layout.fillWidth:true;spacing:6
   Text{text:page.t("COLEÇÃO","COLLECTION");font.pixelSize:11;font.weight:Font.Bold;font.letterSpacing:1.6;color:"#b9c9be"}
   Rectangle{width:3;height:3;radius:2;color:"#647368"}
   Text{text:page.matches.length;font.pixelSize:12;color:"#b8d0bd"}
   Item{Layout.fillWidth:true}
   Text{visible:page.host.isDemo;text:page.t("Títulos de exemplo","Example titles");font.pixelSize:12;color:"#b4c2b8"}
  }
  GridView{
   id:grid;objectName:"gameGrid";Layout.fillWidth:true;Layout.fillHeight:true;clip:true;model:page.matches;boundsBehavior:Flickable.StopAtBounds
   readonly property int cols:width<345?1:(width<700?2:(width<1000?3:4))
   cellWidth:Math.floor(width/cols);cellHeight:page.compact?154:181
   C.ScrollBar.vertical:C.ScrollBar{}
   delegate:Item{required property var modelData;required property int index;width:grid.cellWidth;height:grid.cellHeight
    C.AbstractButton{id:card;objectName:"game_"+modelData.route;anchors.fill:parent;anchors.rightMargin:7;anchors.bottomMargin:8;Accessible.name:modelData.title+", "+Lib.platform(modelData.route)+" "+Lib.tag(modelData.route);onClicked:page.host.showGame(modelData.id)
     background:Rectangle{radius:12;color:card.down||card.hovered?"#26332b":"#1b2620";border.color:card.activeFocus?"#b6e6be":"#34433a"}
     contentItem:Column{
      anchors.fill:parent;anchors.margins:7;spacing:5
      Item{width:parent.width;height:page.compact?71:90;clip:true
       Art{anchors.fill:parent;route:modelData.route;ink:Lib.tone(modelData.route)}
       Text{anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:5;text:("0"+(index+1)).slice(-2);color:"#e0e6db";font.pixelSize:10;font.weight:Font.Bold}
      }
      Text{width:parent.width;text:modelData.title;textFormat:Text.PlainText;color:"#f1f4ed";font.pixelSize:page.compact?15:18;font.weight:Font.DemiBold;elide:Text.ElideRight}
      Text{width:parent.width;text:Lib.platform(modelData.route)+"   ·   "+Lib.tag(modelData.route);color:Lib.tone(modelData.route);font.pixelSize:12;elide:Text.ElideRight}
     }
    }
   }
   Column{anchors.centerIn:parent;width:parent.width-20;spacing:5;visible:page.matches.length===0
    Text{width:parent.width;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;color:"#dfeae0";font.pixelSize:20;text:page.host.rows.length?page.t("Nenhum resultado","No matches"):page.t("Sua coleção começa aqui","Start your collection")}
    Text{width:parent.width;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;color:"#a4b4a8";font.pixelSize:14;text:page.host.rows.length?page.t("Tente outro nome ou filtro.","Try another title or filter."):page.t("Adicione um arquivo Linux, Windows ou Android.","Add a Linux, Windows or Android file.")}
   }
  }
 }
}