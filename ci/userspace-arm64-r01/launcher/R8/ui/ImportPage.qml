// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import "Library.js" as Lib
Item{
 id:p;required property var host;signal choose()
 function t(pt,en){return host.t(pt,en)}
 ColumnLayout{anchors.fill:parent;spacing:12
  Action{text:p.t("‹  Biblioteca","‹  Library");flatTone:true;onClicked:p.host.goBack()}
  C.ScrollView{id:sc;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth
   ColumnLayout{width:sc.availableWidth;spacing:14
    Text{text:p.t("IMPORTAÇÃO LOCAL","LOCAL IMPORT");font.pixelSize:11;font.letterSpacing:1.3;color:"#b3dfbb"}
    Text{Layout.fillWidth:true;text:p.t("Adicionar jogo","Add a game");font.pixelSize:32;font.weight:Font.DemiBold;color:"#f0f4ec";wrapMode:Text.Wrap}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;color:"#bdcac0";font.pixelSize:15;text:p.t("Escolha um executável Linux, Windows ou um APK. O formato é conferido pelo conteúdo, não pelo nome.","Choose a Linux or Windows executable, or an APK. The format is checked by content rather than filename.")}
    Action{objectName:"chooseFile";text:p.t("Escolher arquivo…","Choose file…");onClicked:p.choose()}
    Text{visible:!!p.host.observed;Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:15;color:p.host.observed&&p.host.observed.ok?"#b2e9bc":"#f0b7a5";text:!p.host.observed?"":p.host.observed.ok?(Lib.platform(p.host.observed.route)+"  /  "+Lib.tag(p.host.observed.route)+"  ·  "+p.host.observed.format):p.t("Arquivo não reconhecido ou alterado. Escolha outro.","Unrecognized or changed file. Choose another.")}
    Text{visible:!!p.host.observed&&p.host.observed.ok;text:p.t("Nome na biblioteca","Library title");font.pixelSize:14;color:"#d5e2d7"}
    C.TextField{objectName:"importTitle";visible:!!p.host.observed&&p.host.observed.ok;Layout.fillWidth:true;maximumLength:96;text:p.host.importTitle;onTextEdited:p.host.importTitle=text;selectByMouse:true}
    Action{objectName:"confirmImport";visible:!!p.host.observed&&p.host.observed.ok;enabled:Lib.safeTitle(p.host.importTitle.trim())&&p.host.writable;filled:true;text:p.t("Adicionar à biblioteca","Add to library");onClicked:p.host.confirmImport()}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;color:"#a7b8ab";font.pixelSize:13;text:p.t("Nenhum arquivo será instalado, enviado ou executado.","Your file will not be installed, uploaded or executed.")}
   }
  }
 }
}