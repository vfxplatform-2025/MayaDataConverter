import QtQuick
import QtQuick.Controls
import "../styles"

// Status Badge: pending, processing, completed, failed
Rectangle {
    id: statusBadge

    property string status: "pending"  // pending, processing, completed, failed

    width: 90
    height: 24
    radius: 12

    color: {
        switch(status) {
            case "pending": return Colors.statusPending
            case "processing": return Colors.statusProcessing
            case "completed": return Colors.statusCompleted
            case "failed": return Colors.statusFailed
            default: return Colors.statusPending
        }
    }

    Text {
        anchors.centerIn: parent
        text: {
            switch(statusBadge.status) {
                case "pending": return "PENDING"
                case "processing": return "RUNNING"
                case "completed": return "DONE"
                case "failed": return "FAILED"
                default: return "UNKNOWN"
            }
        }
        font.pixelSize: 10
        font.bold: true
        color: "white"
    }
}
