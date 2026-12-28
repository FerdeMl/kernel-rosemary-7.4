// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as C
C.Button {
 id:control
 property bool filled:false
 property bool flatTone:false
 padding:12; topPadding:6;bottomPadding:6
 implicitHeight:44; implicitWidth:Math.max(44,contentItem.implicitWidth+leftPadding+rightPadding)
 font.pixelSize:14; font.weight:Font.DemiBold
 contentItem:Text{text:control.text; font:control.font;color:!control.enabled?"#778385":control.filled?"#152a21":"#dde8e3";horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight;textFormat:Text.PlainText}
 background:Rectangle{radius:10;color:control.filled?(control.down?"#80c99b":"#b4edbc"):control.down||control.hovered?"#263732":control.flatTone?"transparent":"#192722";border.color:control.activeFocus?"#bbf0c4":control.filled||control.flatTone?"transparent":"#36423e"}
}