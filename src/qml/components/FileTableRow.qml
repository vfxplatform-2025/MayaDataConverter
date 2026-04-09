import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../styles"

// File Table Row
Rectangle {
    id: fileRow

    property bool isSelected: false
    property bool isHovered: false
    property var fileData: null

    signal clicked()
    signal checkboxToggled(bool checked)

    width: parent.width
    height: 48
    color: isSelected ? Colors.bgTertiary : (isHovered ? Colors.bgSecondary : "transparent")

    // Bottom border
    Rectangle {
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        height: 1
        color: Colors.border
        opacity: 0.3
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        onEntered: fileRow.isHovered = true
        onExited: fileRow.isHovered = false
        onClicked: fileRow.clicked()
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        spacing: 12

        // SELECT (Checkbox)
        CheckBox {
            Layout.preferredWidth: 40
            checked: fileData ? fileData.selected : false
            onCheckedChanged: fileRow.checkboxToggled(checked)
        }

        // ASSET
        Text {
            Layout.preferredWidth: 120
            text: fileData ? fileData.name : ""
            font.pixelSize: 13
            font.bold: true
            color: Colors.textPrimary
            elide: Text.ElideMiddle
        }

        // SCENE PATH
        Text {
            Layout.fillWidth: true
            Layout.preferredWidth: 300
            text: fileData ? fileData.path : ""
            font.pixelSize: 12
            color: Colors.textSecondary
            elide: Text.ElideMiddle
        }

        // STATUS
        StatusBadge {
            Layout.preferredWidth: 90
            status: fileData ? fileData.status : "pending"
        }

        // LAST CONVERT
        Text {
            Layout.preferredWidth: 100
            text: fileData ? fileData.date : "-"
            font.pixelSize: 12
            color: Colors.textSecondary
            horizontalAlignment: Text.AlignHCenter
        }

        // SCENE MTIME
        Text {
            Layout.preferredWidth: 100
            text: fileData ? fileData.sceneMtime : "-"
            font.pixelSize: 12
            color: Colors.textSecondary
            horizontalAlignment: Text.AlignHCenter
        }

        // LATEST
        Text {
            Layout.preferredWidth: 60
            text: fileData ? (fileData.latest ? "✓" : "✗") : "-"
            font.pixelSize: 18
            color: fileData ? (fileData.latest ? Colors.emerald500 : Colors.red500) : Colors.textSecondary
            horizontalAlignment: Text.AlignHCenter
        }

        // JOB ID
        Text {
            Layout.preferredWidth: 100
            text: fileData ? fileData.jobId : "-"
            font.pixelSize: 12
            color: Colors.textSecondary
            horizontalAlignment: Text.AlignHCenter
        }
    }
}
