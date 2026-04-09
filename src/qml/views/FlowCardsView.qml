import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../styles"

// Flow Cards View - Single Row Layout matching React design exactly
Item {
    id: flowCardsView
    height: 92  // Match React card height

    property string currentMode: "converting"
    property string selectedProject: "TPM2"
    property string selectedMayaVersion: "Maya 2024"
    property string sourceDirectory: currentMode === "converting" ? "/show/TPM2/scenes" : "/show/TPM2/work"
    property string destinationDirectory: "/show/TPM2 (shot, assets)"

    RowLayout {
        anchors.fill: parent
        spacing: 16

        // 1. Project Card (Left) - w-64 = 256px
        Rectangle {
            Layout.preferredWidth: 256
            Layout.preferredHeight: 60
            radius: 12
            color: Qt.rgba(59/255, 130/255, 246/255, 0.2)
            border.color: Qt.rgba(59/255, 130/255, 246/255, 0.3)
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 10

                Rectangle {
                    width: 36
                    height: 36
                    radius: 12
                    color: Qt.rgba(59/255, 130/255, 246/255, 0.3)

                    Text {
                        anchors.centerIn: parent
                        text: "📁"
                        font.pixelSize: 24
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0

                    Text {
                        text: "PROJECT"
                        font.pixelSize: 10
                        font.bold: true
                        color: Qt.rgba(147/255, 197/255, 253/255, 0.7)
                    }

                    Text {
                        text: flowCardsView.selectedProject
                        font.pixelSize: 24
                        font.bold: true
                        color: Colors.textPrimary
                    }
                }
            }
        }

        // 2. Flow Cards Container (Center) - w-auto
        Rectangle {
            Layout.preferredWidth: 720  // Fixed width to contain 3 cards (208*3) + arrows + spacing
            Layout.preferredHeight: 60
            radius: 12
            color: Qt.rgba(30/255, 41/255, 59/255, 0.5)
            border.color: Qt.rgba(51/255, 65/255, 85/255, 0.5)
            border.width: 1

            // Converting Mode
            RowLayout {
                visible: flowCardsView.currentMode === "converting"
                anchors.fill: parent
                anchors.margins: 8
                spacing: 8

                // Source Dir Card - w-52 = 208px
                Rectangle {
                    Layout.preferredWidth: 195
                    Layout.preferredHeight: 44
                    radius: 12
                    color: Qt.rgba(59/255, 130/255, 246/255, 0.2)
                    border.color: Qt.rgba(59/255, 130/255, 246/255, 0.3)
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: 10
                            color: Qt.rgba(59/255, 130/255, 246/255, 0.3)

                            Text {
                                anchors.centerIn: parent
                                text: "📂"
                                font.pixelSize: 20
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                text: "Source Dir"
                                font.pixelSize: 10
                                font.bold: true
                                color: Qt.rgba(147/255, 197/255, 253/255, 0.7)
                            }

                            Text {
                                text: "mb file"
                                font.pixelSize: 13
                                font.bold: true
                                color: Colors.textPrimary
                            }
                        }
                    }
                }

                // Arrow Animation 1
                Row {
                    spacing: 4

                    Repeater {
                        model: 3
                        Text {
                            text: "›"
                            font.pixelSize: 20
                            color: index === 0 ? Qt.rgba(168/255, 85/255, 247/255, 1.0) :
                                   index === 1 ? Qt.rgba(168/255, 85/255, 247/255, 0.6) :
                                                 Qt.rgba(168/255, 85/255, 247/255, 0.3)
                            opacity: 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2) * Math.PI)

                            Timer {
                                interval: 50
                                running: true
                                repeat: true
                                onTriggered: parent.opacity = 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2) * Math.PI)
                            }
                        }
                    }
                }

                // Tractor Card - w-52 = 208px
                Rectangle {
                    Layout.preferredWidth: 195
                    Layout.preferredHeight: 44
                    radius: 12
                    color: Qt.rgba(168/255, 85/255, 247/255, 0.2)
                    border.color: Qt.rgba(168/255, 85/255, 247/255, 0.3)
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: 10
                            color: Qt.rgba(168/255, 85/255, 247/255, 0.3)

                            Text {
                                anchors.centerIn: parent
                                text: "🎬"
                                font.pixelSize: 20
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                text: "Render Farm"
                                font.pixelSize: 10
                                font.bold: true
                                color: Qt.rgba(216/255, 180/255, 254/255, 0.7)
                            }

                            Text {
                                text: "Tractor"
                                font.pixelSize: 13
                                font.bold: true
                                color: Colors.textPrimary
                            }
                        }
                    }
                }

                // Arrow Animation 2
                Row {
                    spacing: 4

                    Repeater {
                        model: 3
                        Text {
                            text: "›"
                            font.pixelSize: 20
                            color: index === 0 ? Qt.rgba(52/255, 211/255, 153/255, 1.0) :
                                   index === 1 ? Qt.rgba(52/255, 211/255, 153/255, 0.6) :
                                                 Qt.rgba(52/255, 211/255, 153/255, 0.3)
                            opacity: 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2 + 0.5) * Math.PI)

                            Timer {
                                interval: 50
                                running: true
                                repeat: true
                                onTriggered: parent.opacity = 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2 + 0.5) * Math.PI)
                            }
                        }
                    }
                }

                // Converting Card - w-52 = 208px
                Rectangle {
                    Layout.preferredWidth: 195
                    Layout.preferredHeight: 44
                    radius: 12
                    color: Qt.rgba(16/255, 185/255, 129/255, 0.2)
                    border.color: Qt.rgba(16/255, 185/255, 129/255, 0.3)
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: 10
                            color: Qt.rgba(16/255, 185/255, 129/255, 0.3)

                            Text {
                                anchors.centerIn: parent
                                text: "🔄"
                                font.pixelSize: 20
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                text: "Converting"
                                font.pixelSize: 10
                                font.bold: true
                                color: Qt.rgba(167/255, 243/255, 208/255, 0.7)
                            }

                            Column {
                                spacing: 2

                                Text {
                                    text: "x path mb"
                                    font.pixelSize: 10
                                    color: Colors.textPrimary
                                }

                                Text {
                                    text: "source path mb"
                                    font.pixelSize: 10
                                    color: Colors.textPrimary
                                }
                            }
                        }
                    }
                }

                Item {
                    Layout.fillWidth: true
                }
            }

            // Data Pub Mode
            RowLayout {
                visible: flowCardsView.currentMode === "datapub"
                anchors.fill: parent
                anchors.margins: 16
                spacing: 12

                Item {
                    Layout.fillWidth: true
                }

                // Source Dir Card - w-52 = 208px
                Rectangle {
                    Layout.preferredWidth: 208
                    Layout.preferredHeight: 60
                    radius: 12
                    color: Qt.rgba(59/255, 130/255, 246/255, 0.2)
                    border.color: Qt.rgba(59/255, 130/255, 246/255, 0.3)
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: 10
                            color: Qt.rgba(59/255, 130/255, 246/255, 0.3)

                            Text {
                                anchors.centerIn: parent
                                text: "📂"
                                font.pixelSize: 20
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                text: "Source Dir"
                                font.pixelSize: 10
                                font.bold: true
                                color: Qt.rgba(147/255, 197/255, 253/255, 0.7)
                            }

                            Text {
                                text: "mb file"
                                font.pixelSize: 13
                                font.bold: true
                                color: Colors.textPrimary
                            }
                        }
                    }
                }

                // Arrow Animation (Data Pub)
                Row {
                    spacing: 4

                    Repeater {
                        model: 3
                        Text {
                            text: "›"
                            font.pixelSize: 20
                            color: index === 0 ? Qt.rgba(251/255, 191/255, 36/255, 1.0) :
                                   index === 1 ? Qt.rgba(251/255, 191/255, 36/255, 0.6) :
                                                 Qt.rgba(251/255, 191/255, 36/255, 0.3)
                            opacity: 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2) * Math.PI)

                            Timer {
                                interval: 50
                                running: true
                                repeat: true
                                onTriggered: parent.opacity = 0.5 + 0.5 * Math.sin((Date.now() / 500 + index * 0.2) * Math.PI)
                            }
                        }
                    }
                }

                // X Drive Card - w-52 = 208px
                Rectangle {
                    Layout.preferredWidth: 208
                    Layout.preferredHeight: 60
                    radius: 12
                    color: Qt.rgba(251/255, 191/255, 36/255, 0.2)
                    border.color: Qt.rgba(251/255, 191/255, 36/255, 0.3)
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        Rectangle {
                            width: 36
                            height: 36
                            radius: 10
                            color: Qt.rgba(251/255, 191/255, 36/255, 0.3)

                            Text {
                                anchors.centerIn: parent
                                text: "💾"
                                font.pixelSize: 20
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                text: "X Drive"
                                font.pixelSize: 10
                                font.bold: true
                                color: Qt.rgba(252/255, 211/255, 77/255, 0.7)
                            }

                            Text {
                                text: "Data Pub"
                                font.pixelSize: 13
                                font.bold: true
                                color: Colors.textPrimary
                            }
                        }
                    }
                }

                Item {
                    Layout.fillWidth: true
                }
            }
        }

        // 3. Maya Settings (Right) - flex-1
        Rectangle {
            Layout.preferredWidth: 320  // Fixed width for Maya settings
            Layout.preferredHeight: 60
            radius: 12
            color: Qt.rgba(30/255, 41/255, 59/255, 0.5)
            border.color: Qt.rgba(51/255, 65/255, 85/255, 0.5)
            border.width: 1

            // Converting Mode Settings
            ColumnLayout {
                visible: flowCardsView.currentMode === "converting"
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                anchors.topMargin: 8
                anchors.bottomMargin: 8
                spacing: 4

                // Maya 버전
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Text {
                        text: "Maya 버전"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textSecondary
                        Layout.preferredWidth: 144
                    }

                    Text {
                        text: flowCardsView.selectedMayaVersion
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textPrimary
                        Layout.fillWidth: true
                    }

                    Button {
                        Layout.preferredWidth: 24
                        Layout.preferredHeight: 24

                        background: Rectangle {
                            color: parent.pressed ? Qt.rgba(51/255, 65/255, 85/255, 1.0) : Qt.rgba(51/255, 65/255, 85/255, 0.7)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        contentItem: Text {
                            text: "⚙"
                            font.pixelSize: 12
                            color: Colors.textSecondary
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }

                // 소스 디렉토리
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Text {
                        text: "소스 디렉토리"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textSecondary
                        Layout.preferredWidth: 144
                    }

                    TextField {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 24
                        text: flowCardsView.sourceDirectory
                        font.pixelSize: 12
                        color: Colors.textPrimary

                        background: Rectangle {
                            color: Qt.rgba(15/255, 23/255, 42/255, 0.5)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        leftPadding: 12
                        rightPadding: 12
                    }

                    Button {
                        Layout.preferredWidth: 28
                        Layout.preferredHeight: 24

                        background: Rectangle {
                            color: parent.pressed ? Qt.rgba(51/255, 65/255, 85/255, 1.0) : Qt.rgba(51/255, 65/255, 85/255, 0.7)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        contentItem: Text {
                            text: "📂"
                            font.pixelSize: 12
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }

                // 목적지 디렉토리
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Text {
                        text: "목적지 디렉토리"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textSecondary
                        Layout.preferredWidth: 144
                    }

                    Text {
                        text: flowCardsView.destinationDirectory
                        font.pixelSize: 12
                        color: Colors.textSecondary
                        Layout.fillWidth: true
                    }
                }
            }

            // Data Pub Mode Settings
            ColumnLayout {
                visible: flowCardsView.currentMode === "datapub"
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                anchors.topMargin: 12
                anchors.bottomMargin: 12
                spacing: 12

                // 소스 디렉토리
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Text {
                        text: "소스 디렉토리"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textSecondary
                        Layout.preferredWidth: 144
                    }

                    TextField {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 32
                        text: flowCardsView.sourceDirectory
                        font.pixelSize: 12
                        color: Colors.textPrimary

                        background: Rectangle {
                            color: Qt.rgba(15/255, 23/255, 42/255, 0.5)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        leftPadding: 12
                        rightPadding: 12
                    }

                    Button {
                        Layout.preferredWidth: 32
                        Layout.preferredHeight: 32

                        background: Rectangle {
                            color: parent.pressed ? Qt.rgba(51/255, 65/255, 85/255, 1.0) : Qt.rgba(51/255, 65/255, 85/255, 0.7)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        contentItem: Text {
                            text: "📂"
                            font.pixelSize: 14
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }

                // 목적지 디렉토리
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16

                    Text {
                        text: "목적지 디렉토리"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textSecondary
                        Layout.preferredWidth: 144
                    }

                    TextField {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 32
                        text: "/show/TPM2/X"
                        font.pixelSize: 12
                        color: Colors.textPrimary

                        background: Rectangle {
                            color: Qt.rgba(15/255, 23/255, 42/255, 0.5)
                            radius: 6
                            border.color: Qt.rgba(71/255, 85/255, 105/255, 1.0)
                            border.width: 1
                        }

                        leftPadding: 12
                        rightPadding: 12
                    }
                }
            }
        }
    }
}
