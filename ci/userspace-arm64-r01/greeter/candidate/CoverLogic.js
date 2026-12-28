.pragma library

// Presentation-only. Does not change authenticated state or accept credentials.
function shouldReveal(x0, y0, x1, y1) {
    if (![x0, y0, x1, y1].every(Number.isFinite))
        return false
    const dx = Math.abs(x1 - x0)
    const dy = y0 - y1
    // Pointer/touch only reveals on upward swipe. Accessible action and keyboard remain in QML.
    return dy >= 56 && dx <= Math.min(120, dy)
}
function batteryPercent(status) {
    if (!status || status.batteryPresent !== true || typeof status.batteryPercent !== "number" ||
        !Number.isFinite(status.batteryPercent) || status.batteryPercent < 0 || status.batteryPercent > 100)
        return -1
    return Math.round(status.batteryPercent)
}
