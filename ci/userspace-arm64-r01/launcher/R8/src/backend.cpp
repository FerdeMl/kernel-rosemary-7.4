// SPDX-License-Identifier: GPL-2.0-or-later
#include "backend.h"
#include "probe.h"
#include <QDir>
#include <QFileInfo>
#include <QLocale>
#include <QLockFile>
#include <QSaveFile>
#include <QSettings>
#include <QStandardPaths>
#include <QJsonDocument>
#include <QJsonObject>
#include <QUuid>
namespace {
constexpr qint64 cap=1024*1024;
QVariantMap fail(const char *code){return {{"ok",false},{"code",code}};}
bool loadFile(const QString &path,QByteArray &data){
 QFileInfo i(path);if(i.isSymLink())return false;if(!i.exists()){data.clear();return true;}
 if(!i.isFile()||i.size()>cap)return false;QFile f(path);if(!f.open(QIODevice::ReadOnly))return false;
 data=f.read(cap+1);return f.error()==QFileDevice::NoError&&data.size()<=cap&&!data.isEmpty();
}
bool valid(const QByteArray &data){QJsonParseError err;auto j=QJsonDocument::fromJson(data,&err);
 return data.size()<=cap&&err.error==QJsonParseError::NoError&&j.isObject()&&j.object().value("version").toInt()==1;}
}
Backend::Backend(bool demoMode,QObject*parent):QObject(parent),m_demo(demoMode),m_dir(QStandardPaths::writableLocation(QStandardPaths::AppDataLocation)){}
QStringList Backend::languages() const{
 auto conf=QStandardPaths::locate(QStandardPaths::GenericConfigLocation,"plasma-localerc");
 if(!conf.isEmpty()){QSettings settings(conf,QSettings::IniFormat);QStringList parts=settings.value("Translations/LANGUAGE").toString().split(':',Qt::SkipEmptyParts);if(!parts.isEmpty())return parts;}
 auto env=qEnvironmentVariable("LANGUAGE").split(':',Qt::SkipEmptyParts);return env.isEmpty()?QLocale().uiLanguages():env;
}
QVariantMap Backend::inspect(const QUrl &url) const {return probe(url);}
QVariantMap Backend::record(const QUrl &url) const{
 auto m=probe(url);if(!m.value("ok").toBool())return m;
 m["id"]=QUuid::createUuid().toString(QUuid::WithoutBraces);
 m["source"]=QUrl::fromLocalFile(QFileInfo(url.toLocalFile()).canonicalFilePath()).toString(QUrl::FullyEncoded);
 return m;
}
QVariantMap Backend::readState(){
 if(m_demo){m_loaded=true;return {{"ok",true},{"text",QString::fromUtf8(m_last)}};}
 QByteArray d;if(!loadFile(m_dir+"/library.json",d)||(!d.isEmpty()&&!valid(d)))return fail("read");
 m_last=d;m_loaded=true;return {{"ok",true},{"text",QString::fromUtf8(d)}};
}
QVariantMap Backend::writeState(const QString &text){
 QByteArray bytes=text.toUtf8();if(!m_loaded||!valid(bytes))return fail("invalid");
 if(m_demo){m_last=bytes;return {{"ok",true}};}
 if(m_dir.isEmpty()||!QDir().mkpath(m_dir))return fail("directory");
 QLockFile lock(m_dir+"/library.lock");if(!lock.tryLock(0))return fail("busy");
 const QString path=m_dir+"/library.json";QByteArray now;
 if(!loadFile(path,now)||now!=m_last)return fail("changed");
 QSaveFile out(path);out.setDirectWriteFallback(false);
 if(!out.open(QIODevice::WriteOnly)||!out.setPermissions(QFileDevice::ReadOwner|QFileDevice::WriteOwner)||out.write(bytes)!=bytes.size()||!out.commit())return fail("save");
 m_last=bytes;return {{"ok",true}};
}