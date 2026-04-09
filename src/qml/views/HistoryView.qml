import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../styles"

// History View: 날짜별 작업 히스토리
Rectangle {
    id: historyView
    color: Colors.bgSecondary
    radius: 8
    border.color: Colors.border
    border.width: 1

    // Mock History Data (날짜별 그룹핑)
    property var historyData: [
        {
            date: "2025-11-13",
            jobs: [
                { id: 101, time: "09:15", asset: "A001", scenePath: "/proj/showA/scenes/A001_lgt.ma", status: "completed", jobId: "123100", user: "john" },
                { id: 102, time: "10:20", asset: "A003", scenePath: "/proj/showA/scenes/A003_fx.ma", status: "failed", jobId: "123101", user: "jane" }
            ]
        },
        {
            date: "2025-11-12",
            jobs: [
                { id: 103, time: "14:30", asset: "A002", scenePath: "/proj/showA/scenes/A002_anim.ma", status: "completed", jobId: "123050", user: "john" },
                { id: 104, time: "16:00", asset: "A005", scenePath: "/proj/showA/scenes/A005_mdl.ma", status: "completed", jobId: "123051", user: "mike" }
            ]
        },
        {
            date: "2025-11-11",
            jobs: [
                { id: 105, time: "11:20", asset: "A001", scenePath: "/proj/showA/scenes/A001_lgt.ma", status: "completed", jobId: "123000", user: "john" },
                { id: 106, time: "13:10", asset: "A006", scenePath: "/proj/showA/scenes/A006_lgt.ma", status: "failed", jobId: "123001", user: "jane" }
            ]
        }
    ]

    ScrollView {
        anchors.fill: parent
        anchors.margins: 16
        clip: true

        ColumnLayout {
            width: parent.width
            spacing: 16

            Repeater {
                model: historyView.historyData

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 12

                    // 날짜 헤더
                    Rectangle {
                        Layout.fillWidth: true
                        height: 36
                        color: Colors.bgTertiary
                        radius: 6

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12

                            Text {
                                text: modelData.date
                                font.pixelSize: 14
                                font.bold: true
                                color: Colors.textPrimary
                            }

                            Item {
                                Layout.fillWidth: true
                            }

                            Text {
                                text: modelData.jobs.length + " jobs"
                                font.pixelSize: 12
                                color: Colors.textSecondary
                            }
                        }
                    }

                    // 해당 날짜의 작업 목록
                    Column {
                        Layout.fillWidth: true
                        spacing: 8

                        Repeater {
                            model: modelData.jobs

                            Rectangle {
                                width: parent.width
                                height: 80
                                color: Colors.bgPrimary
                                radius: 6
                                border.color: Colors.border
                                border.width: 1

                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 12
                                    spacing: 6

                                    // 첫 줄: 시간, Asset, 상태
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 12

                                        Text {
                                            text: modelData.time
                                            font.pixelSize: 12
                                            color: Colors.textSecondary
                                            Layout.preferredWidth: 60
                                        }

                                        Text {
                                            text: modelData.asset
                                            font.pixelSize: 13
                                            font.bold: true
                                            color: Colors.textPrimary
                                            Layout.preferredWidth: 100
                                        }

                                        StatusBadge {
                                            status: modelData.status
                                        }

                                        Item {
                                            Layout.fillWidth: true
                                        }

                                        Text {
                                            text: modelData.user
                                            font.pixelSize: 11
                                            color: Colors.textSecondary
                                        }
                                    }

                                    // 둘째 줄: Scene Path
                                    Text {
                                        Layout.fillWidth: true
                                        text: modelData.scenePath
                                        font.pixelSize: 11
                                        color: Colors.textSecondary
                                        elide: Text.ElideMiddle
                                    }

                                    // 셋째 줄: Job ID
                                    Text {
                                        text: "Job ID: " + modelData.jobId
                                        font.pixelSize: 10
                                        color: Colors.textMuted
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
