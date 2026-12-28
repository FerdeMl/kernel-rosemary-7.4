// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import "RuntimeView.js" as Runtime
Item{
 id:p;required property var host;readonly property var v:host.runtimeView
 function t(pt,en){return host.t(pt,en)}
 function line(o){if(o.id==="auto")return t("Escolha do sistema","System choice");return o.family==="wine"?o.version.split(" · ")[0]:o.version}
 function status(o){if(o.id==="auto")return t("Segue o padrão compatível desta plataforma.","Follow the platform’s compatible default.");if(o.family==="wine")return t("Referência de código-fonte. Não selecionável.","Source reference. Not selectable.");if(o.status==="bytes-verified")return t("Arquivos conferidos anteriormente; não instalados.","Files checked previously; not installed.");return t("Referência do catálogo; não instalada.","Catalogue reference; not installed.")}
 ColumnLayout{anchors.fill:parent;spacing:12
  Action{text:p.t("‹  Voltar","‹  Back");flatTone:true;onClicked:p.host.goBack()}
  C.ScrollView{id:sc;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth
   ColumnLayout{width:sc.availableWidth;spacing:12
    Text{text:p.t("AMBIENTE DO JOGO","GAME ENVIRONMENT");font.pixelSize:11;font.letterSpacing:1.4;color:"#b3dfbb"}
    Text{Layout.fillWidth:true;text:p.t("Versões e compatibilidade","Versions and compatibility");font.pixelSize:p.width<550?27:36;font.weight:Font.DemiBold;color:"#f0f4ec";wrapMode:Text.Wrap}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:14;color:"#b9c7bb";text:p.v?p.t("Escolha a versão preferida. A escolha não instala nem ativa o ambiente.","Choose your preferred version. Selecting it does not install or activate a runtime."):p.t("Formato identificado, mas esta arquitetura ainda não tem rota configurada.","Format recognized; no runtime route has been configured for this architecture.")}
    Repeater{model:p.v?p.v.options:[];delegate:Rectangle{
     required property var modelData;required property int index;Layout.fillWidth:true;implicitHeight:row.implicitHeight+22;radius:10;color:"#1b2720";border.color:p.host.pref.runtime===modelData.id?"#a7d9b0":"#3a493f"
     ColumnLayout{id:row;anchors.left:parent.left;anchors.right:parent.right;anchors.margins:12;anchors.verticalCenter:parent.verticalCenter;spacing:4
      Text{Layout.fillWidth:true;text:p.line(modelData);color:"#edf3ea";font.pixelSize:16;wrapMode:Text.Wrap;font.weight:Font.DemiBold}
      Text{Layout.fillWidth:true;text:p.status(modelData);color:"#b8c9bb";font.pixelSize:13;wrapMode:Text.Wrap}
      Action{objectName:"choice_"+index;visible:modelData.selectable;enabled:p.host.writable;filled:p.host.pref.runtime===modelData.id;text:filled?p.t("Selecionada","Selected"):p.t("Preferir esta versão","Prefer this version");onClicked:p.host.setRuntime(modelData.id)}
     }
    }}
    Text{visible:p.v&&p.v.scope==="experimental-windows";Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:13;color:"#bec5da";text:p.t("Neste Proton, Wine e FEX vêm juntos. Não é possível trocar essas peças separadamente.","This Proton bundles Wine and FEX. Its components cannot be replaced separately.")}
    Text{Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:12;color:"#adbcae";text:p.t("Nenhuma versão ativa foi verificada. Downloads e atualização não são iniciados por esta tela.","No active version has been verified. This screen does not start downloads or updates.")}
   }
  }
 }
}