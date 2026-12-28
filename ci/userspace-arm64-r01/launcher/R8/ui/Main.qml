// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import QtQuick.Dialogs
import "R7" as Old
import "R7/ControlProfiles.js" as Controls
import "R7/I18n.js" as L
import "R7/HudPrefs.js" as Hud
import "Library.js" as Lib
import "RuntimeView.js" as Runtime
C.ApplicationWindow{
 id:app;objectName:"libraryWindow";visible:true;width:1024;height:710;minimumWidth:320;minimumHeight:320;color:"#101815"
 title:t("Biblioteca de jogos · Rosemary","Game library · Rosemary")
 readonly property string uiLocale:Lib.language(gameBridge.languages)
 readonly property bool isDemo:gameBridge.demo
 property bool writable:false
 property var rows:[]
 property var prefs:({})
 property var controlLibrary:Controls.seeds()
 property var assignments:({})
 property string currentId:""
 readonly property var currentGame:rows.find(function(r){return r.id===currentId})||null
 readonly property string route:currentGame?currentGame.route:""
 readonly property bool androidRoute:route==="android"
 readonly property bool inputRoute:Lib.supportedInput(route)
 readonly property var pref:currentGame?(prefs[currentId]||Lib.defaults(route)):Lib.defaults("arm64")
 readonly property var hudPrefs:pref.hud
 readonly property var selectedSlots:!inputRoute?({}):(assignments[currentId+"|"+route]||Controls.defaults(currentGame.example&&currentGame.title==="SuperTuxKart"))
 readonly property var runtimeView:currentGame?Runtime.view(route,pref.runtime):null
 property string section:"library"
 property string category:"all"
 property string searchText:""
 property string notice:""
 property string editingStyle:"pad";property var draft:null;property string draftName:"";property string editError:""
 readonly property int safeTop:8;readonly property int safeBottom:8;readonly property int safeLeft:8;readonly property int safeRight:8
 property url chosenFile:"";property var observed:null;property string importTitle:""
 function t(pt,en){return uiLocale==="pt"?pt:en}
 function tr(k){return L.t(k,uiLocale)}
 function msg(pt,en){notice=t(pt,en);msgTimer.restart()}
 function persist(r,p,c,a){if(!writable){msg("Biblioteca somente para leitura.","Library is read-only.");return false}
   var text=Lib.snapshot(r,p,c,a,isDemo);if(text===null){msg("A alteração não pôde ser validada.","This change could not be validated.");return false}
   var res=gameBridge.writeState(text);if(!res.ok){msg(res.code==="changed"?"A biblioteca foi alterada em outra janela. Reabra antes de salvar.":"Não foi possível salvar. Nada foi substituído.",res.code==="changed"?"Another window changed this library. Reopen it before saving.":"Cannot save. Nothing was replaced.");return false}
   rows=r;prefs=p;controlLibrary=c;assignments=a;return true
 }
 function updatePref(changes){if(!currentGame)return false;var next=Object.assign({},prefs);next[currentId]=Object.assign({},pref,changes);return persist(rows,next,controlLibrary,assignments)}
 function updateHud(p){return Hud.valid(p,androidRoute)&&updatePref({hud:p})}
 function setRuntime(id){return Runtime.canSelect(route,id)&&updatePref({runtime:id})}
 function assignControl(style,id){if(!inputRoute)return false;var p=Controls.select(controlLibrary,selectedSlots,style,id);if(!p)return false;var next=Object.assign({},assignments);next[currentId+"|"+route]=p;return persist(rows,prefs,controlLibrary,next)}
 function editControl(style){if(!inputRoute)return;var p=Controls.get(controlLibrary,selectedSlots[style]);if(!p)return;editingStyle=style;draft=Controls.clone(p);draftName=((p.name||L.label(p,uiLocale))+" · "+tr("copy")).slice(0,48).trim();editError="";section="editor"}
 function saveDraft(){var copy=Controls.saveCopy(controlLibrary,draft,draftName.trim());if(!copy){editError=tr("invalid");return false}
  var slots=Controls.select(copy.library,selectedSlots,editingStyle,copy.profile.id);if(!slots)return false;var next=Object.assign({},assignments);next[currentId+"|"+route]=slots;
  if(!persist(rows,prefs,copy.library,next))return false;draft=null;section="profiles";return true}
 function cancelDraft(){draft=null;section="profiles"}
 function closeProfiles(){draft=null;section="details"}
 function goBack(){if(section==="editor"){cancelDraft();return}if(["profiles","runtime","hud"].includes(section)){closeProfiles();return}section="library";currentId="";observed=null;chosenFile=""}
 function showGame(id){if(!rows.some(function(x){return x.id===id}))return;currentId=id;section="details"}
 function openImport(){observed=null;chosenFile="";importTitle="";section="import"}
 function inspectChosen(url){chosenFile=url;observed=gameBridge.inspect(url);importTitle=observed.ok?String(observed.fileName).replace(/\.(exe|apk|bin)$/i,"").slice(0,96):""}
 function confirmImport(){if(!observed||!observed.ok||!Lib.safeTitle(importTitle.trim())||!writable)return false;
  var m=gameBridge.record(chosenFile);if(!m.ok||m.route!==observed.route||m.format!==observed.format){observed={ok:false,code:"changed"};return false}
  if(rows.some(function(x){return x.source===m.source})){msg("Este arquivo já está na biblioteca.","This file is already in the library.");return false}
  var r={id:m.id,title:importTitle.trim(),route:m.route,source:m.source,example:false};if(!persist(rows.concat([r]),prefs,controlLibrary,assignments))return false;showGame(r.id);observed=null;chosenFile="";return true}
 function restore(){var d=gameBridge.readState();if(!d.ok){msg("Arquivo local ilegível; gravação bloqueada.","Unreadable local file; writes blocked.");return}if(!d.text){rows=isDemo?Lib.examples():[];writable=true;return}
  var old=Lib.restore(d.text,isDemo);if(!old){msg("Dados incompatíveis; a biblioteca foi preservada.","Incompatible data; your library was preserved.");return}
  rows=old.rows;prefs=old.prefs;controlLibrary=old.library;assignments=old.assignments;writable=true}
 Component.onCompleted:restore()
 Shortcut{sequence:"Escape";enabled:app.section!=="library"&&!picker.visible;onActivated:app.goBack()}
 FileDialog{id:picker;objectName:"nativeFilePicker";title:app.t("Escolher jogo","Choose a game");fileMode:FileDialog.OpenFile;onAccepted:app.inspectChosen(selectedFile)}
 Item{anchors.fill:parent;anchors.margins:app.section==="editor"?3:(app.width<600?14:26)
  Loader{anchors.fill:parent;sourceComponent:({library:homeComp,details:detailComp,import:importComp,profiles:profilesComp,hud:hudComp,runtime:runtimeComp,editor:editorComp})[app.section]||homeComp}
 }
 Component{id:homeComp;Collection{host:app}}
 Component{id:detailComp;Details{host:app}}
 Component{id:importComp;ImportPage{host:app;onChoose:picker.open()}}
 Component{id:runtimeComp;RuntimePage{host:app}}
 Component{id:profilesComp;Old.ProfilePanel{surfaceItem:app}}
 Component{id:editorComp;Old.VisualEditor{surfaceItem:app}}
 Component{id:hudComp;Old.TelemetryPanel{surfaceItem:app}}
 Rectangle{visible:app.notice!=="";z:40;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:14;width:Math.min(parent.width-24,message.implicitWidth+26);height:message.implicitHeight+16;color:"#26352e";border.color:"#8faa98";radius:10
  Text{id:message;anchors.centerIn:parent;width:Math.min(implicitWidth,app.width-52);horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;text:app.notice;textFormat:Text.PlainText;font.pixelSize:13;color:"#f0f5ee"}
 }
 Timer{id:msgTimer;interval:3800;onTriggered:app.notice=""}
}