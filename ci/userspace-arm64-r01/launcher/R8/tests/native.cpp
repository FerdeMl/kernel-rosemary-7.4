// SPDX-License-Identifier: GPL-2.0-or-later
#include "backend.h"
#include "probe.h"
#include <QtTest>
#include <QQmlEngine>
#include <QQmlExpression>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QQuickItem>
#include <QTemporaryDir>
#include <QImage>
#include <QFile>
#include <QDir>
#include <QSignalSpy>
#include <QStandardPaths>
namespace {
QQuickItem *item(QQuickItem*node,const QString&n){if(!node)return nullptr;if(node->objectName()==n)return node;for(auto child:node->childItems())if(auto q=item(child,n))return q;return nullptr;}
QVariant eval(QObject *o,const QString&s){QQmlExpression expr(qmlContext(o),o,s);auto r=expr.evaluate();if(expr.hasError())qWarning()<<expr.error();return r;}
const auto fx=[](const QString &f){return QUrl::fromLocalFile(QString::fromUtf8(FIXTURE_DIR)+"/"+f);};
}
class Tests:public QObject{
 Q_OBJECT
private slots:
 void format_data(){QTest::addColumn<QString>("name");QTest::addColumn<QString>("route");const char *v[][2]={{"native.dat","arm64"},{"x86","i386"},{"x64.exe","amd64"},{"win32.bin","win32"},{"win64.bin","win64"},{"winarm.apk","winarm64"},{"android.dat","android"},{"android-store.zip","android"},{"wrong.exe",""},{"short",""},{"not-android.apk",""}};for(auto &k:v)QTest::newRow(k[0])<<QString(k[0])<<QString(k[1]);}
 void format(){QFETCH(QString,name);QFETCH(QString,route);auto m=probe(fx(name));QCOMPARE(m.value("ok").toBool(),!route.isEmpty());if(!route.isEmpty()){QCOMPARE(m.value("route").toString(),route);QCOMPARE(m.value("level").toString(),"format-only");QCOMPARE(m.value("runnable").toBool(),false);} }
 void inputs(){QVERIFY(!probe(QUrl("https://example.invalid/item.apk")).value("ok").toBool());QVERIFY(!probe(QUrl::fromLocalFile(FIXTURE_DIR)).value("ok").toBool());}
 void state(){QTemporaryDir d;QVERIFY(d.isValid());qputenv("XDG_DATA_HOME",d.path().toUtf8());Backend a,b;QVERIFY(a.readState()["ok"].toBool());QVERIFY(b.readState()["ok"].toBool());QVERIFY(!a.writeState("{}")["ok"].toBool());QVERIFY(a.writeState("{\"version\":1,\"rows\":[]}")["ok"].toBool());QVERIFY(!b.writeState("{\"version\":1,\"rows\":[1]}")["ok"].toBool());QCOMPARE(b.readState()["text"].toString(),QString("{\"version\":1,\"rows\":[]}"));}
 void persistedUi(){
   QTemporaryDir d;QVERIFY(d.isValid());qputenv("XDG_CONFIG_HOME",d.path().toUtf8());qputenv("XDG_DATA_HOME",d.path().toUtf8());qputenv("LANGUAGE","zz:en_GB");
   QString uuid;
   for(int i=0;i<2;i++){Backend bridge(false);QQmlApplicationEngine eng;eng.rootContext()->setContextProperty("gameBridge",&bridge);eng.load(QUrl("qrc:/ui/Main.qml"));QVERIFY(!eng.rootObjects().isEmpty());
    auto w=eng.rootObjects().first();QCOMPARE(eval(w,"uiLocale").toString(),QString("en"));
    if(i==0){QCOMPARE(eval(w,"rows.length").toInt(),0);eval(w,"openImport()");w->setProperty("chosenFile",fx("x64.exe"));eval(w,"inspectChosen(chosenFile)");QVERIFY(eval(w,"confirmImport()").toBool());uuid=eval(w,"currentId").toString();QVERIFY(!uuid.isEmpty());QVERIFY(eval(w,"setRuntime(runtimeView.options[1].id)").toBool());}
    else {QCOMPARE(eval(w,"rows.length").toInt(),1);QCOMPARE(eval(w,"rows[0].id").toString(),uuid);eval(w,"showGame(rows[0].id)");QCOMPARE(eval(w,"route").toString(),QString("amd64"));QVERIFY(eval(w,"pref.runtime.indexOf('fex-')===0").toBool());QVERIFY(eval(w,"!runtimeView.canLaunch").toBool());}}
 }
 void gui(){
   QTemporaryDir d;QVERIFY(d.isValid());qputenv("XDG_CONFIG_HOME",d.path().toUtf8());qputenv("LANGUAGE","pt_BR:en_US");
   Backend bridge(true);QQmlApplicationEngine eng;QList<QQmlError> warnings;
   QObject::connect(&eng,&QQmlEngine::warnings,[&](const QList<QQmlError>& e){warnings+=e;});
   eng.rootContext()->setContextProperty("gameBridge",&bridge);eng.load(QUrl("qrc:/ui/Main.qml"));
   QVERIFY2(!eng.rootObjects().isEmpty(),"QML entry failed");auto win=qobject_cast<QQuickWindow*>(eng.rootObjects().first());QVERIFY(win);win->show();QTest::qWait(90);
   auto ev=[&](const QString&s){return eval(win,s);};auto root=win->contentItem();
   auto click=[&](const QString&n){auto q=item(root,n);if(!q||!q->isVisible()||!q->isEnabled())return false;auto point=q->mapToScene(q->boundingRect().center()).toPoint();if(!QRect(0,0,win->width(),win->height()).contains(point))return false;QTest::mouseClick(win,Qt::LeftButton,Qt::NoModifier,point);QTest::qWait(40);return true;};
   const auto evidence=qEnvironmentVariable("R8_EVIDENCE");auto snap=[&](const QString&n){if(evidence.isEmpty())return true;QTest::qWait(180);auto img=win->grabWindow();return !img.isNull()&&img.save(evidence+"/"+n+".png");};
   QCOMPARE(ev("rows.length").toInt(),5);QCOMPARE(ev("uiLocale").toString(),"pt");win->resize(1000,650);QTest::qWait(100);QVERIFY(snap("R8-biblioteca-desktop"));
   win->resize(390,720);QTest::qWait(150);QVERIFY(snap("R8-biblioteca-mobile"));QVERIFY(click("filter_android"));QCOMPARE(ev("category").toString(),"android");
   QVERIFY(click("game_android"));QCOMPARE(ev("section").toString(),"details");QVERIFY(!item(root,"openControls")->isVisible());QVERIFY(click("openHud"));QCOMPARE(ev("section").toString(),"hud");QVERIFY(!item(root,"metric_fps"));ev("goBack()");ev("goBack()");QTest::qWait(50);
   QVERIFY(click("filter_windows"));QVERIFY(click("game_win64"));QVERIFY(click("openRuntimes"));QVERIFY(click("choice_1"));QVERIFY(ev("pref.runtime").toString()!="auto");QVERIFY(ev("runtimeView.activeRuntime===null&&!runtimeView.canLaunch").toBool());QVERIFY(snap("R8-versoes"));ev("goBack()");ev("goBack()");
   win->resize(960,680);QTest::qWait(80);QVERIFY(click("filter_all"));QVERIFY(click("game_arm64"));QVERIFY(click("openControls"));QCOMPARE(ev("section").toString(),"profiles");QVERIFY(click("edit_pad"));QCOMPARE(ev("section").toString(),"editor");QVERIFY(snap("R8-editor-R7"));QVERIFY(ev("saveDraft()").toBool());QVERIFY(ev("selectedSlots.pad.indexOf('custom-')===0").toBool());ev("goBack()");QVERIFY(click("openHud"));QVERIFY(item(root,"hudScale"));ev("goBack()");ev("goBack()");
   auto field=item(root,"searchField");QVERIFY(field);field->forceActiveFocus();QTest::keyClick(win,Qt::Key_C,Qt::ShiftModifier);for(auto letter:QString("ircuito")) QTest::keyClick(win,Qt::Key(letter.toUpper().unicode()));QCOMPARE(ev("searchText").toString().toCaseFolded(),QString("circuito"));QCOMPARE(item(root,"gameGrid")->property("count").toInt(),1);ev("searchText=''");QTest::qWait(30);
   QVERIFY(click("addButton"));win->findChild<QObject*>("nativeFilePicker")->setProperty("currentFolder",QUrl::fromLocalFile(FIXTURE_DIR));QVERIFY(click("chooseFile"));QVERIFY(win->findChild<QObject*>("nativeFilePicker")->property("visible").toBool());auto picker=win->findChild<QObject*>("nativeFilePicker");QVERIFY(QMetaObject::invokeMethod(picker,"close"));QTest::qWait(50);
   // Use the actual selected-file handler with a synthetic path so no platform picker automation can touch user files.
   win->setProperty("chosenFile",fx("x64.exe"));ev("inspectChosen(chosenFile)");QCOMPARE(ev("observed.route").toString(),"amd64");QVERIFY(click("confirmImport"));QCOMPARE(ev("currentGame.route").toString(),"amd64");QCOMPARE(ev("rows.length").toInt(),6);ev("goBack()");ev("openImport()");win->setProperty("chosenFile",fx("x64.exe"));ev("inspectChosen(chosenFile)");QVERIFY(!ev("confirmImport()").toBool());QCOMPARE(ev("rows.length").toInt(),6);
   QVERIFY(!warnings.size());}
};
int main(int argc,char**argv){QGuiApplication app(argc,argv);app.setApplicationName("RosemaryFixture");Tests t;return QTest::qExec(&t,argc,argv);}
#include "native.moc"
