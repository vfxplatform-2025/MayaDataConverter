pragma Singleton
import QtQuick

QtObject {
    // Background colors (Dark theme)
    readonly property color bgPrimary: "#0f172a"      // slate-900
    readonly property color bgSecondary: "#1e293b"    // slate-800
    readonly property color bgTertiary: "#334155"     // slate-700
    readonly property color bgHover: "#475569"        // slate-600

    // Text colors
    readonly property color textPrimary: "#ffffff"    // white
    readonly property color textSecondary: "#94a3b8"  // slate-400
    readonly property color textMuted: "#64748b"      // slate-500

    // Brand colors
    readonly property color blue500: "#3b82f6"        // blue-500
    readonly property color blue600: "#2563eb"        // blue-600
    readonly property color blue700: "#1d4ed8"        // blue-700

    // Status colors
    readonly property color statusPending: "#3b82f6"   // blue-500
    readonly property color statusProcessing: "#eab308" // yellow-500
    readonly property color statusCompleted: "#10b981"  // emerald-500
    readonly property color statusFailed: "#ef4444"     // red-500

    // Border colors
    readonly property color border: "#334155"          // slate-700
    readonly property color borderLight: "#475569"     // slate-600

    // Accent colors
    readonly property color emerald500: "#10b981"
    readonly property color emerald600: "#059669"
    readonly property color yellow500: "#eab308"
    readonly property color red500: "#ef4444"

    // Gradients (for backgrounds)
    readonly property string gradientBg: "linear-gradient(to bottom, #0f172a, #1e293b)"
}
