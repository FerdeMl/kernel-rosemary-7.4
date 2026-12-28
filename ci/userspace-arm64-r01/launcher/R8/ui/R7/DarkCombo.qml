// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
C.ComboBox {
 id:c;height:48
 background:Rectangle{radius:10;color:"#263449";border.color:c.visualFocus?"#fff0b5":"#526176"}
 contentItem:Text{text:c.displayText;elide:Text.ElideRight;color:"#edf5fa";font.pixelSize:13;leftPadding:12;rightPadding:28;verticalAlignment:Text.AlignVCenter}
 indicator:Text{x:c.width-width-14;y:(c.height-height)/2;text:"⌄";color:"#cbd9df";font.pixelSize:18}
}
