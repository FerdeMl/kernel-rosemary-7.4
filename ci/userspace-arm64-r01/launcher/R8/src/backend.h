// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <QObject>
#include <QVariant>
#include <QStringList>
#include <QUrl>
class Backend : public QObject {
 Q_OBJECT
 Q_PROPERTY(QStringList languages READ languages CONSTANT)
 Q_PROPERTY(bool demo READ demo CONSTANT)
public:
 explicit Backend(bool demoMode=false, QObject *parent=nullptr);
 QStringList languages() const; bool demo() const {return m_demo;}
 Q_INVOKABLE QVariantMap inspect(const QUrl &url) const;
 Q_INVOKABLE QVariantMap record(const QUrl &url) const;
 Q_INVOKABLE QVariantMap readState();
 Q_INVOKABLE QVariantMap writeState(const QString &state);
private:
 bool m_demo=false,m_loaded=false; QByteArray m_last; QString m_dir;
};