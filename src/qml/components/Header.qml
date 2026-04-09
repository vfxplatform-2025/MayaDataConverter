import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../styles"

Rectangle {
    id: header
    height: 118  // Increased to accommodate mode tabs
    color: Colors.bgSecondary
    border.color: Qt.rgba(51/255, 65/255, 85/255, 0.5)
    border.width: 1

    property string currentMode: "converting"

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Header 내용
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 16
            Layout.bottomMargin: 8
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            spacing: 16

            // 앱 아이콘 (그라디언트 + 상태 표시)
            Item {
                width: 56
                height: 56

                Rectangle {
                    anchors.fill: parent
                    radius: 16
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: Colors.blue500 }
                        GradientStop { position: 0.5; color: Colors.blue600 }
                        GradientStop { position: 1.0; color: "#4f46e5" }
                    }

                    Text {
                        anchors.centerIn: parent
                        text: "⚡"
                        font.pixelSize: 28
                        color: "white"
                    }
                }

                // 상태 표시 (Online)
                Rectangle {
                    anchors.bottom: parent.bottom
                    anchors.right: parent.right
                    anchors.margins: -2
                    width: 20
                    height: 20
                    radius: 10
                    color: Colors.emerald500
                    border.color: Colors.bgSecondary
                    border.width: 2

                    Rectangle {
                        anchors.centerIn: parent
                        width: 8
                        height: 8
                        radius: 4
                        color: "white"

                        SequentialAnimation on opacity {
                            running: true
                            loops: Animation.Infinite
                            NumberAnimation { from: 1.0; to: 0.3; duration: 1000 }
                            NumberAnimation { from: 0.3; to: 1.0; duration: 1000 }
                        }
                    }
                }
            }

            // 타이틀 + 서브타이틀
            ColumnLayout {
                spacing: 2

                RowLayout {
                    spacing: 8

                    Text {
                        text: "Maya Texture Converter"
                        font.pixelSize: 24
                        font.bold: true
                        color: Colors.textPrimary
                    }

                    Rectangle {
                        width: 36
                        height: 20
                        radius: 4
                        color: Colors.blue500

                        Text {
                            anchors.centerIn: parent
                            text: "Pro"
                            font.pixelSize: 10
                            font.bold: true
                            color: "white"
                        }
                    }
                }

                Text {
                    text: "Tractor Render Farm Integration · Windows → Linux Path Conversion"
                    font.pixelSize: 11
                    color: Colors.textSecondary
                }
            }

            Item {
                Layout.fillWidth: true
            }

            // 설정 버튼
            Button {
                width: 36
                height: 36

                background: Rectangle {
                    color: parent.pressed ? Colors.bgHover : (parent.hovered ? Colors.bgTertiary : "transparent")
                    radius: 6
                }

                contentItem: Text {
                    text: "⚙"
                    font.pixelSize: 20
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }

                onClicked: {
                    console.log("설정 버튼 클릭")
                }
            }

            // 사용자 정보
            Rectangle {
                width: 1
                height: 40
                color: Qt.rgba(51/255, 65/255, 85/255, 0.5)
            }

            RowLayout {
                spacing: 12

                // 사용자 이름과 역할
                Column {
                    spacing: 2

                    Text {
                        text: "chulho"
                        font.pixelSize: 14
                        font.bold: true
                        color: Colors.textPrimary
                        horizontalAlignment: Text.AlignRight
                    }

                    Text {
                        text: "Artist"
                        font.pixelSize: 12
                        color: Colors.textSecondary
                        horizontalAlignment: Text.AlignRight
                    }
                }

                // 사용자 아바타 (원형 그라디언트)
                Rectangle {
                    width: 40
                    height: 40
                    radius: 20
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: Colors.blue500 }
                        GradientStop { position: 1.0; color: "#4f46e5" }
                    }
                    border.color: Colors.bgTertiary
                    border.width: 2

                    Text {
                        anchors.centerIn: parent
                        text: "👤"
                        font.pixelSize: 20
                    }
                }
            }
        }

        // Mode Tabs
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.preferredHeight: 48
            spacing: 4

            Button {
                Layout.preferredHeight: 48

                background: Rectangle {
                    color: header.currentMode === "converting" ? Qt.rgba(30/255, 41/255, 59/255, 0.5) : "transparent"
                    Rectangle {
                        visible: header.currentMode === "converting"
                        anchors.bottom: parent.bottom
                        anchors.left: parent.left
                        anchors.right: parent.right
                        height: 2
                        color: Colors.emerald500
                    }
                }

                contentItem: RowLayout {
                    spacing: 8

                    Text {
                        text: "🔄"
                        font.pixelSize: 16
                    }

                    Text {
                        text: "컨버팅"
                        font.pixelSize: 13
                        font.bold: true
                        color: header.currentMode === "converting" ? Colors.emerald500 : Colors.textSecondary
                    }
                }

                onClicked: {
                    header.currentMode = "converting"
                }
            }

            Button {
                Layout.preferredHeight: 48

                background: Rectangle {
                    color: header.currentMode === "datapub" ? Qt.rgba(30/255, 41/255, 59/255, 0.5) : "transparent"
                    Rectangle {
                        visible: header.currentMode === "datapub"
                        anchors.bottom: parent.bottom
                        anchors.left: parent.left
                        anchors.right: parent.right
                        height: 2
                        color: Qt.rgba(168/255, 85/255, 247/255, 1.0)
                    }
                }

                contentItem: RowLayout {
                    spacing: 8

                    Text {
                        text: "💾"
                        font.pixelSize: 16
                    }

                    Text {
                        text: "데이터 펍"
                        font.pixelSize: 13
                        font.bold: true
                        color: header.currentMode === "datapub" ? Qt.rgba(168/255, 85/255, 247/255, 1.0) : Colors.textSecondary
                    }
                }

                onClicked: {
                    header.currentMode = "datapub"
                }
            }

            Item {
                Layout.fillWidth: true
            }
        }
    }
}
