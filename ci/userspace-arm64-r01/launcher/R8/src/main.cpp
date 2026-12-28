// SPDX-License-Identifier: GPL-2.0-or-later
#include "backend.h"
#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QTimer>
#include <QCommandLineParser>
int main(int argc,char**argv){
 QGuiApplication app(argc,argv);app.setOrganizationName("Rosemary");app.setApplicationName("RosemaryGameLibrary");
 QCommandLineParser args;args.setApplicationDescription("Rosemary Game Library");args.addHelpOption();
 args.addOption({{"d","demo"},"Open an isolated, in-memory example library."});
 args.addOption({"check-ui","Open the example library, verify a real first frame, then close."});
 args.process(app);const bool check=args.isSet("check-ui");
 Backend bridge(check||args.isSet("demo"));QQmlApplicationEngine engine;
 engine.rootContext()->setContextProperty("gameBridge",&bridge);
 engine.load(QUrl("qrc:/ui/Main.qml"));if(engine.rootObjects().isEmpty())return 2;
 if(check)QTimer::singleShot(300,&app,[&]{
  auto w=qobject_cast<QQuickWindow*>(engine.rootObjects().first());
  auto img=w?w->grabWindow():QImage();
  app.exit(w&&w->isVisible()&&w->property("writable").toBool()&&w->property("section").toString()=="library"&&!img.isNull()?0:3);
 });
 return app.exec();
}