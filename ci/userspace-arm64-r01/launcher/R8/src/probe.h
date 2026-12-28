// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <QVariantMap>
#include <QUrl>
// Reads only a bounded header/metadata subset. Never runs or unpacks a game.
QVariantMap probe(const QUrl &url);