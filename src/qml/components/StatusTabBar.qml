import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../styles"

// Status Tab Bar: All, Processing, Completed, Failed, History
Rectangle {
    id: statusTabBar
    height: 48
    color: "transparent"

    property string currentTab: "all"
    property var stats: ({
        "total": 6,
        "processing": 2,
        "completed": 2,
        "failed": 1,
        "pending": 1
    })

    RowLayout {
        anchors.fill: parent
        spacing: 8

        // All Tab
        Button {
            Layout.preferredHeight: 36

            background: Rectangle {
                color: statusTabBar.currentTab === "all" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: statusTabBar.currentTab === "all" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: RowLayout {
                spacing: 6

                Text {
                    text: "📋"
                    font.pixelSize: 14
                }

                Text {
                    text: "전체"
                    font.pixelSize: 13
                    font.bold: statusTabBar.currentTab === "all"
                    color: statusTabBar.currentTab === "all" ? "white" : Colors.textSecondary
                }

                Rectangle {
                    width: 24
                    height: 20
                    radius: 10
                    color: statusTabBar.currentTab === "all" ? Qt.rgba(1, 1, 1, 0.2) : Colors.bgTertiary

                    Text {
                        anchors.centerIn: parent
                        text: stats.total
                        font.pixelSize: 11
                        font.bold: true
                        color: statusTabBar.currentTab === "all" ? "white" : Colors.textSecondary
                    }
                }
            }

            onClicked: {
                statusTabBar.currentTab = "all"
            }
        }

        // Processing Tab
        Button {
            Layout.preferredHeight: 36

            background: Rectangle {
                color: statusTabBar.currentTab === "processing" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: statusTabBar.currentTab === "processing" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: RowLayout {
                spacing: 6

                Text {
                    text: "⚡"
                    font.pixelSize: 14
                }

                Text {
                    text: "처리중"
                    font.pixelSize: 13
                    font.bold: statusTabBar.currentTab === "processing"
                    color: statusTabBar.currentTab === "processing" ? "white" : Colors.textSecondary
                }

                Rectangle {
                    width: 24
                    height: 20
                    radius: 10
                    color: statusTabBar.currentTab === "processing" ? Qt.rgba(1, 1, 1, 0.2) : Colors.bgTertiary

                    Text {
                        anchors.centerIn: parent
                        text: stats.processing
                        font.pixelSize: 11
                        font.bold: true
                        color: statusTabBar.currentTab === "processing" ? "white" : Colors.textSecondary
                    }
                }
            }

            onClicked: {
                statusTabBar.currentTab = "processing"
            }
        }

        // Completed Tab
        Button {
            Layout.preferredHeight: 36

            background: Rectangle {
                color: statusTabBar.currentTab === "completed" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: statusTabBar.currentTab === "completed" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: RowLayout {
                spacing: 6

                Text {
                    text: "✓"
                    font.pixelSize: 14
                }

                Text {
                    text: "완료"
                    font.pixelSize: 13
                    font.bold: statusTabBar.currentTab === "completed"
                    color: statusTabBar.currentTab === "completed" ? "white" : Colors.textSecondary
                }

                Rectangle {
                    width: 24
                    height: 20
                    radius: 10
                    color: statusTabBar.currentTab === "completed" ? Qt.rgba(1, 1, 1, 0.2) : Colors.bgTertiary

                    Text {
                        anchors.centerIn: parent
                        text: stats.completed
                        font.pixelSize: 11
                        font.bold: true
                        color: statusTabBar.currentTab === "completed" ? "white" : Colors.textSecondary
                    }
                }
            }

            onClicked: {
                statusTabBar.currentTab = "completed"
            }
        }

        // Failed Tab
        Button {
            Layout.preferredHeight: 36

            background: Rectangle {
                color: statusTabBar.currentTab === "failed" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: statusTabBar.currentTab === "failed" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: RowLayout {
                spacing: 6

                Text {
                    text: "⚠"
                    font.pixelSize: 14
                }

                Text {
                    text: "실패"
                    font.pixelSize: 13
                    font.bold: statusTabBar.currentTab === "failed"
                    color: statusTabBar.currentTab === "failed" ? "white" : Colors.textSecondary
                }

                Rectangle {
                    width: 24
                    height: 20
                    radius: 10
                    color: statusTabBar.currentTab === "failed" ? Qt.rgba(1, 1, 1, 0.2) : Colors.bgTertiary

                    Text {
                        anchors.centerIn: parent
                        text: stats.failed
                        font.pixelSize: 11
                        font.bold: true
                        color: statusTabBar.currentTab === "failed" ? "white" : Colors.textSecondary
                    }
                }
            }

            onClicked: {
                statusTabBar.currentTab = "failed"
            }
        }

        // History Tab
        Button {
            Layout.preferredHeight: 36

            background: Rectangle {
                color: statusTabBar.currentTab === "history" ? Colors.blue500 : "transparent"
                radius: 6
                border.color: statusTabBar.currentTab === "history" ? "transparent" : Colors.border
                border.width: 1
            }

            contentItem: Text {
                text: "History"
                font.pixelSize: 13
                font.bold: statusTabBar.currentTab === "history"
                color: statusTabBar.currentTab === "history" ? "white" : Colors.textSecondary
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }

            onClicked: {
                statusTabBar.currentTab = "history"
            }
        }

        Item {
            Layout.fillWidth: true
        }
    }
}
