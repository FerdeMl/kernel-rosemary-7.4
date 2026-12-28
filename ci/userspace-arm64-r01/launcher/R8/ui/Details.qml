// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import "Library.js" as Lib
Item{
 id:page;required property var host
 readonly property var g:host.currentGame
 function t(p,e){return host.t(p,e)}
 ColumnLayout{anchors.fill:parent;spacing:12
  RowLayout{Layout.fillWidth:true
   Action{objectName:"backDetails";text:page.t("‹  Biblioteca","‹  Library");flatTone:true;onClicked:page.host.goBack()}
   Item{Layout.fillWidth:true}
   Text{text:page.t("FICHA DO JOGO","GAME DETAILS");font.pixelSize:10;font.letterSpacing:1.4;color:"#9daf9f"}
  }
  C.ScrollView{id:sc;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth
   ColumnLayout{width:sc.availableWidth;spacing:12
    Rectangle{Layout.fillWidth:true;Layout.preferredHeight:page.width<560?97:126;color:"#23382a";clip:true;radius:10
     Art{anchors.fill:parent;route:page.host.route;ink:Lib.tone(route)}
     Text{anchors.left:parent.left;anchors.bottom:parent.bottom;anchors.margins:12;text:"ROSEMARY  /  "+Lib.platform(page.host.route).toUpperCase();color:"#f0f5e9";font.pixelSize:11;font.letterSpacing:1.5;font.weight:Font.Bold}
    }
    Text{Layout.fillWidth:true;text:page.g?page.g.title:"";textFormat:Text.PlainText;font.pixelSize:page.width<560?29:38;font.weight:Font.DemiBold;color:"#f1f4ed";wrapMode:Text.Wrap}
    Text{Layout.fillWidth:true;text:Lib.platform(page.host.route)+"   /   "+Lib.tag(page.host.route)+(Lib.family(page.host.route)==="windows"?page.t("   ·   Experimental","   ·   Experimental"):"");color:Lib.tone(page.host.route);font.pixelSize:15}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:13;color:"#b6c7b9";text:page.g&&page.g.example?page.t("Título de exemplo. Nenhum jogo instalado ou em execução.","Example title. No game is installed or running."):page.t("Formato reconhecido. Isso não comprova instalação, autenticidade ou execução.","Format recognized. This does not prove installation, authenticity or launch.")}
    Rectangle{Layout.fillWidth:true;Layout.preferredHeight:1;color:"#34433a"}
    Text{text:page.t("Preferências deste jogo","Game preferences");font.pixelSize:20;font.weight:Font.DemiBold;color:"#eef2e9"}
    Action{objectName:"openRuntimes";Layout.fillWidth:true;text:page.t("Ambiente e versões","Runtime and versions");onClicked:page.host.section="runtime"}
    Action{objectName:"openControls";Layout.fillWidth:true;visible:page.host.inputRoute;text:page.t("Perfis de controle","Control profiles");onClicked:page.host.section="profiles"}
    Action{objectName:"openHud";Layout.fillWidth:true;text:page.host.androidRoute?page.t("Métricas do sistema","System metrics"):page.t("Configurar MangoHud","Configure MangoHud");onClicked:page.host.section="hud"}
    Text{visible:page.host.androidRoute;Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:12;color:"#afc0b1";text:page.t("Android usa o toque do próprio jogo. FPS do app depende de uma fonte de quadros validada.","Android uses the game’s own touch input. App FPS needs a verified frame source.")}
    Text{text:page.t("Energia solicitada","Requested power profile");color:"#dce9dd";font.pixelSize:14;font.weight:Font.DemiBold}
    C.ComboBox{objectName:"energyPicker";Layout.preferredWidth:Math.min(300,page.width);model:[page.t("Usar o sistema","Use system setting"),page.t("Equilibrado","Balanced"),page.t("Economia","Power saver"),page.t("Desempenho","Performance")];currentIndex:Math.max(0,["auto","balanced","power-saver","performance"].indexOf(page.host.pref.energy));onActivated:function(i){page.host.updatePref({energy:["auto","balanced","power-saver","performance"][i]})}}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;color:"#aab9ad";font.pixelSize:12;text:page.t("Preferência salva, sem alterar a energia do aparelho.","Saved preference; does not change device power.")}
   }
  }
 }
}