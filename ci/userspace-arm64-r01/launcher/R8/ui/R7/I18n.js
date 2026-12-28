// SPDX-License-Identifier: GPL-2.0-or-later
// Locale adapter for review fixture. Production shell supplies its current locale
// and a QTranslator/KLocalizedString bridge. Dynamic user names are not translated.
var strings={color:["Symbol color","Cor do símbolo"],defaultColor:["Theme color","Cor do tema"],customLabel:["Custom description","Descrição personalizada"],actionCaptions:["Preset subtitles","Legendas do preset"],on:["On","Sim"],off:["Off","Não"],white:["White","Branco"],green:["Green","Verde"],red:["Red","Vermelho"],blue:["Blue","Azul"],yellow:["Yellow","Amarelo"],pink:["Pink","Rosa"],gray:["Gray","Cinza"],
appearance:["Appearance","Aparência"],bindings:["Bindings","Vínculos"],
width:["Width","Largura"],height:["Height","Altura"],corners:["Corner roundness","Arredondamento"],uniform:["Use uniform size","Usar tamanho uniforme"],

 theme:["Gamepad style","Estilo do gamepad"],xbox:["Xbox-style","Estilo Xbox"],ps:["PlayStation-style","Estilo PlayStation"],genericTheme:["Generic free layout","Genérico (layout livre)"],specific:["Gamepad buttons","Botões do gamepad"],genericButtons:["Other controls","Outros controles"],

 multi:["Multifunction button","Botão multifunções"],combo:["Combo","Combinação"],actionCount:["Actions held together","Ações simultâneas"],action:["Action","Ação"],bindingConflict:["Duplicate, opposing or incompatible binding.","Mapeamento duplicado, oposto ou incompatível."],manualOnly:["Held together only while pressed.","Só mantém juntas enquanto você pressiona."],addAction:["Add action","Adicionar ação"],removeAction:["Remove action","Remover ação"],unbound:["Unbound","Sem vínculo"],

 globalControls:["Profile defaults","Padrão global"],globalSettings:["Global controls","Controles globais"],transparency:["Transparency","Transparência"],inherited:["Global","Herdado"],customized:["Custom","Personalizado"],useGlobal:["Use global default","Usar padrão global"],sizeGlobal:["Global size","Tamanho global"],transparencyGlobal:["Global transparency","Transparência global"],resetGlobal:["Reset global defaults","Restaurar padrão global"],

 visualEdit:["Edit layout","Editar layout"], dragHint:["Drag controls • tap to edit","Arraste os controles • toque para editar"], addControl:["Add control","Adicionar controle"], roundButton:["Round button","Botão redondo"], rectButton:["Rectangular button","Botão retangular"], analog:["Analog stick","Analógico"], dpad:["Directional pad","Direcional"], size:["Size","Tamanho"], shape:["Shape","Forma"], chooseDirection:["Directional binding","Mapeamento direcional"], remove:["Remove","Remover"], cancel:["Cancel","Cancelar"],saveLayout:["Save copy","Salvar cópia"], moveHint:["Move freely within the usable screen","Mova livremente na área útil"], portrait:["Portrait","Retrato"],landscape:["Landscape","Paisagem"],layoutError:["Cannot apply this change.","Não foi possível aplicar esta alteração."],upDirection:["Up","Cima"],downDirection:["Down","Baixo"],buttonNew:["Button","Botão"],positioning:["Position / size","Posição / tamanho"],controlConfig:["Control","Controle"],showLayout:["Show preview","Visualizar layout"],done:["Done","Concluir"],

 hudSettings:["MangoHud settings","Configurações do MangoHud"],telemetry:["Telemetry settings","Configurações de telemetria"],hostNotice:["Host sensors only; game FPS unavailable.","Sensores do host; FPS do jogo indisponível."],requested:["Requested indicators • data unavailable in this preview","Indicadores solicitados • dados indisponíveis nesta prévia"],
 simple:["Simple","Simples"],complete:["Complete","Completo"],custom:["Custom","Personalizado"],fps:["FPS","FPS"],avg:["Average FPS","FPS médio"],low1:["1% low","1% low"],frametime:["Frame time","Tempo de quadro"],graph:["Frame graph","Gráfico de quadros"],cpu_stats:["CPU load","Uso da CPU"],cpu_mhz:["CPU clock","Clock da CPU"],cpu_temp:["CPU temperature","Temperatura CPU"],gpu_stats:["GPU load","Uso da GPU"],gpu_core_clock:["GPU clock","Clock da GPU"],gpu_temp:["GPU temperature","Temperatura GPU"],ram:["RAM","RAM"],swap:["Swap","Swap"],battery:["Battery %","Bateria %"],battery_watt:["Battery W","Bateria W"],batteryTemp:["Battery temp (host)","Temperatura bateria (host)"],position:["Position","Posição"],scale:["Size","Tamanho"],opacity:["Background transparency","Transparência do fundo"],topLeft:["Top left","Superior esquerdo"],topRight:["Top right","Superior direito"],bottomLeft:["Bottom left","Inferior esquerdo"],bottomRight:["Bottom right","Inferior direito"],

 settings:["Game settings","Ajustes da partida"], title:["Rosemary / Game centre","Rosemary / Centro de jogos"],
 controls:["ON-SCREEN CONTROLS","CONTROLES NA TELA"], gamepad:["Gamepad","Gamepad"],pc:["Keyboard & mouse","Teclado e mouse"],
 chooseProfiles:["Control profiles","Perfis de controles"],profileLibrary:["Control profile library","Biblioteca de perfis de controle"],
 profileHint:["Each game and architecture has two independent slots.","Cada jogo e arquitetura tem dois perfis independentes."],
 edit:["Edit","Editar"],back:["Back","Voltar"],close:["Close","Fechar"],reset:["Restore default","Restaurar padrão"],
 duplicate:["Save as copy","Salvar como cópia"],saveName:["Profile name","Nome do perfil"],working:["Editing a copy; other games stay unchanged.","Editando uma cópia; os outros jogos não mudam."],
 defaultStk:["SuperTuxKart 1.5","SuperTuxKart 1.5"], generic:["Universal • unassigned","Universal • sem mapeamento"],
 gamepadSuffix:["gamepad","gamepad"],pcSuffix:["keyboard/mouse","teclado/mouse"],editProfile:["Edit control profile","Editar perfil de controle"],
 binding:["Binding","Mapeamento"],sensitivity:["Mouse sensitivity","Sensibilidade do mouse"],layout:["Layout","Disposição"],standard:["Standard","Padrão"],mirrored:["Mirrored","Invertida"],
 performance:["PERFORMANCE","DESEMPENHO"],hudOn:["MangoHud: on","MangoHud: ligado"],hudOff:["MangoHud: off","MangoHud: desligado"],hudUnavailable:["MangoHud: not verified for Android","MangoHud: não validado no Android"],
 energy:["POWER PROFILE","PERFIL DE ENERGIA"],system:["System default","Padrão do sistema"],balanced:["Balanced","Equilibrado"],power:["Performance","Desempenho"],saver:["Power saver","Economia"],
 next:["Preferences for next launch.","Preferências para a próxima abertura."],toggleOff:["Hide on-screen controls","Ocultar controles na tela"],toggleOn:["Show on-screen controls","Mostrar controles na tela"],keyboard:["Open or close keyboard","Abrir ou fechar teclado"],
 preview:["LOCAL PREVIEW","PRÉVIA LOCAL"],noGame:["No game running","Sem jogo em execução"],race:["Racing controls","Controles de corrida"],genericControls:["Universal controls","Controles universais"],preset:["Preset","Preset"],noAction:["No action","Nenhuma ação"],neutral:["Controls neutral","Controles neutros"],down:["Local action","Ação local"],up:["Released","Solto"],click:["Local click","Clique local"],mouse:["Local mouse","Mouse local"],
 left:["Left","Esquerda"],right:["Right","Direita"],brake:["Brake","Frear"],accel:["Accelerate","Acelerar"],item:["Item","Item"],drift:["Drift","Derrapar"],nitro:["Nitro","Nitro"],
 none:["Unassigned","Sem tecla"],space:["Space","Espaço"],mouseLeft:["Mouse left","Mouse esquerdo"],mouseRight:["Mouse right","Mouse direito"],copy:["Copy","Cópia"],invalid:["Choose a non-empty name.","Escolha um nome não vazio."],unmapped:["No binding","Sem mapeamento"],
 button:["Button","Botão"],shift:["Shift","Maiúsculas"],erase:["Backspace","Apagar"],enter:["Enter","Enter"]
}
function t(k,locale){
 var p=strings[k];if(!p)return k
 var l=String(locale||"en").toLowerCase()
 if(l.indexOf("pt")===0)return p[1]
 if(l.indexOf("en")===0)return p[0]
 return typeof qsTranslate==="function"?qsTranslate("RosemaryControls",p[0]):p[0]
}
function label(p,locale){
 if(!p)return ""
 if(!p.builtin)return p.name
 return t(p.builtin==="stk"?"defaultStk":"generic",locale)+" · "+t(p.style==="pc"?"pcSuffix":"gamepadSuffix",locale)
}
function binding(k,locale){
 if(k==="NONE")return t("none",locale)
 var d={KEY_LEFT:"←",KEY_RIGHT:"→",KEY_UP:"↑",KEY_DOWN:"↓",KEY_SPACE:t("space",locale),MOUSE_LEFT:t("mouseLeft",locale),MOUSE_RIGHT:t("mouseRight",locale),PAD_LEFT:"←",PAD_RIGHT:"→",PAD_UP:"↑",PAD_DOWN:"↓"}
 return d[k]||k.replace(/^KEY_|^PAD_/,"")
}
function action(family,id,index,locale){return id==="new"?t("buttonNew",locale):family==="stk"?t(id,locale):t("button",locale)+" "+(index+1)}
