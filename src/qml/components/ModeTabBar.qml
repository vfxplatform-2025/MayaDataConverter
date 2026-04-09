import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../styles"

Rectangle {
    id: modeTabBar
    height: 50
    color: Colors.bgSecondary

    // 현재 선택된 모드 (외부에서 접근 가능)
    property string currentMode: "converting"  // "converting" or "datapub"

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 24
        anchors.rightMargin: 24
        spacing: 8

        // 컨버팅 탭
        Button {
            Layout.preferredWidth: 120
            Layout.preferredHeight: 36

            background: Rectangle {
                color: modeTabBar.currentMode === "converting" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: modeTabBar.currentMode === "converting" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: Text {
                text: "컨버팅"
                font.pixelSize: 14
                font.bold: modeTabBar.currentMode === "converting"
                color: modeTabBar.currentMode === "converting" ? "white" : Colors.textSecondary
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }

            onClicked: {
                modeTabBar.currentMode = "converting"
                console.log("Mode changed to: converting")
            }
        }

        // 데이터 펍 탭
        Button {
            Layout.preferredWidth: 120
            Layout.preferredHeight: 36

            background: Rectangle {
                color: modeTabBar.currentMode === "datapub" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: modeTabBar.currentMode === "datapub" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: Text {
                text: "데이터 펍"
                font.pixelSize: 14
                font.bold: modeTabBar.currentMode === "datapub"
                color: modeTabBar.currentMode === "datapub" ? "white" : Colors.textSecondary
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }

            onClicked: {
                modeTabBar.currentMode = "datapub"
                console.log("Mode changed to: datapub")
            }
        }

        // 나머지 공간
        Item {
            Layout.fillWidth: true
        }
    }
}
