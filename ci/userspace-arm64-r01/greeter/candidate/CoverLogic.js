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

// Pure presentation geometry; dimensions are logical pixels. Status row reserves
// the worst-case battery text/body, terminal, two glyphs and all spacing.
function layoutMetrics(width, height, fontScale) {
    const w = Number.isFinite(width) ? Math.max(1, width) : 1
    const h = Number.isFinite(height) ? Math.max(1, height) : 1
    const s = Number.isFinite(fontScale) ? Math.max(0.85, Math.min(1.4, fontScale)) : 1
    const gutter = Math.min(w / 8, Math.max(12, Math.min(22, w * 0.05)))
    const contentWidth = Math.max(1, w - 2 * gutter)
    const top = Math.min(h * 0.10, Math.max(10, Math.min(22, h * 0.026)))
    const icon = Math.max(0.1, Math.min(24, 20 * s, contentWidth / 6, h * 0.09))
    const spacing = icon * 0.38
    const terminal = icon * 0.09
    const batteryBody = icon
    const batteryGap = icon * 0.28
    const batteryTextWidth = icon * 1.60
    const statusFont = Math.max(1, Math.floor(icon * 0.68))
    const statusMinFont = Math.max(1, Math.floor(statusFont * 0.72))
    const badge = Math.max(1, Math.floor(icon * 0.55))
    const statusBottom = top + icon
    const clockGap = Math.min(7, h * 0.012)
    const clockY = Math.max(statusBottom + Math.min(18, h * 0.035), Math.min(h * 0.20, h * 0.25))
    const clockRoom = Math.max(1, h - clockY - Math.min(gutter, h * 0.07) - clockGap)
    const timeFont = Math.max(1, Math.floor(Math.min(64, contentWidth * 0.146 * s, h * 0.092, clockRoom * 0.57)))
    const timeMinFont = Math.max(1, Math.floor(timeFont * 0.55))
    const timeHeight = Math.min(clockRoom * 0.66, Math.ceil(timeFont * 1.18))
    const dateRoom = Math.max(0.1, clockRoom - timeHeight)
    const dateFont = Math.max(1, Math.floor(Math.min(17, contentWidth * 0.044 * s, dateRoom / 2.45)))
    const dateMinFont = Math.max(1, Math.floor(dateFont * 0.58))
    const dateHeight = Math.min(dateRoom, Math.ceil(dateFont * 2.45))
    return { gutter, contentWidth, top, icon, spacing, terminal, batteryBody, batteryGap,
        batteryTextWidth, statusFont, statusMinFont, badge, clockY, clockGap, timeFont,
        timeMinFont, timeHeight, dateFont, dateMinFont, dateHeight }
}
