// SPDX-License-Identifier: GPL-2.0-or-later
.import "VersionCatalogData.js" as Pins

// QML facade; no process, input path, persistence, network or installer.
var version = "rosemary.runtime-view.v1"
var routes = ["arm64", "i386", "amd64", "win32", "win64", "android", "installed"]
function copy(value) { return JSON.parse(JSON.stringify(value)) }
function scope(route) {
    if (route === "i386" || route === "amd64") return "translated-linux"
    if (route === "win32" || route === "win64") return "experimental-windows"
    return routes.indexOf(route) >= 0 ? "native-system" : null
}
function defaultOption(route) {
    return {
        id: "auto", family: "system",
        version: scope(route) === "native-system" ? qsTr("Usar o sistema") : qsTr("Recomendada (após validação)"),
        status: "system-choice", selectable: true, embedded: null
    }
}
function catalogueOption(item) {
    return {
        id: item.id, family: item.family, version: item.version,
        status: item.state, selectable: item.family !== "wine", embedded: copy(item.embedded)
    }
}
function view(route, desiredRuntime) {
    var target = scope(route)
    if (!target) return null
    if (desiredRuntime === undefined) desiredRuntime = "auto"
    var options = [defaultOption(route)]
    Pins.data.revisions.forEach(function(item) {
        if (item.routes.indexOf(route) >= 0) options.push(catalogueOption(item))
    })
    var current = options.filter(function(item) { return item.id === desiredRuntime && item.selectable })
    if (current.length !== 1) return null
    return {
        schema: version, route: route, scope: target,
        options: options, desiredRuntime: desiredRuntime,
        activeRuntime: null, previousRuntime: null,
        canInstall: false, canLaunch: false
    }
}
function statusLabel(state) {
    if (state === "system-choice") return qsTr("Preferência do sistema")
    if (state === "catalog-only") return qsTr("Somente referência")
    if (state === "bytes-verified") return qsTr("Arquivos conferidos anteriormente")
    return qsTr("Não disponível")
}
function canSelect(route, id) { return typeof id === "string" && view(route, id) !== null }
function review(route, id) {
    if (id === "auto" || !canSelect(route, id)) return null
    var match = Pins.data.revisions.filter(function(item) { return item.id === id })
    if (match.length !== 1) return null
    var item = match[0]
    // A custody record is not evidence of installation or authorization.
    return {
        schema: "rosemary.runtime-review.v1", route: route, id: id,
        status: "HOLD", reason: "pending-independent-closure",
        knownCompressedBytes: item.artifacts.reduce(function(sum, art) { return sum + art.bytes }, 0),
        knownExpandedBytes: item.artifacts.length > 0 && item.artifacts.every(function(art) {
            return art.expandedBytes !== null
        }) ? item.artifacts.reduce(function(sum, art) { return sum + art.expandedBytes }, 0) : null,
        minimumSuggestedStagingBytes: item.minStagingBytes,
        embedded: copy(item.embedded), origin: item.origin, commit: item.sourceCommit,
        dependencies: copy(item.dependencies), artifacts: copy(item.artifacts),
        keepsPreviousRuntime: true, keepsGameData: true,
        canTransfer: false, canInstall: false, canLaunch: false
    }
}
