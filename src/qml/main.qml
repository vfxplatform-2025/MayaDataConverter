import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import "./components"
import "./views"
import "./styles"

ApplicationWindow {
    id: window
    visible: true
    width: 1400
    height: 900
    minimumWidth: 1200
    minimumHeight: 700
    title: "Maya Data Converter"

    // 전체 배경
    Rectangle {
        anchors.fill: parent
        color: Colors.bgPrimary

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            // Header (with integrated mode tabs)
            Header {
                id: header
                Layout.fillWidth: true
            }

            // Main Content + Sidebar
            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0

                // Main Content Area
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: Colors.bgPrimary

                    // Main Content
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 24
                        anchors.rightMargin: 24
                        anchors.topMargin: 16
                        anchors.bottomMargin: 24
                        spacing: 16

                        // Flow Cards (프로젝트, Maya 버전, 경로 설정)
                        FlowCardsView {
                            id: flowCardsView
                            Layout.fillWidth: true
                            currentMode: header.currentMode
                        }

                        // Action Buttons Row
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 48
                            spacing: 12

                            Item {
                                Layout.fillWidth: true
                            }

                            // 파일 스캔 버튼
                            Button {
                                Layout.preferredWidth: 160
                                Layout.preferredHeight: 40

                                background: Rectangle {
                                    color: parent.pressed ? Colors.blue600 : (parent.hovered ? Qt.rgba(59/255, 130/255, 246/255, 0.9) : Colors.blue500)
                                    radius: 8
                                    border.color: Qt.rgba(59/255, 130/255, 246/255, 0.5)
                                    border.width: 1
                                }

                                contentItem: RowLayout {
                                    spacing: 8

                                    Text {
                                        text: "🔍"
                                        font.pixelSize: 16
                                    }

                                    Text {
                                        text: "파일 스캔"
                                        font.pixelSize: 14
                                        font.bold: true
                                        color: "white"
                                    }
                                }

                                onClicked: {
                                    console.log("파일 스캔 버튼 클릭")
                                }
                            }

                            // Tractor 변환 버튼
                            Button {
                                Layout.preferredWidth: 160
                                Layout.preferredHeight: 40

                                background: Rectangle {
                                    color: parent.pressed ? Colors.emerald600 : (parent.hovered ? Qt.rgba(16/255, 185/255, 129/255, 0.9) : Colors.emerald500)
                                    radius: 8
                                    border.color: Qt.rgba(16/255, 185/255, 129/255, 0.5)
                                    border.width: 1
                                }

                                contentItem: RowLayout {
                                    spacing: 8

                                    Text {
                                        text: "🚀"
                                        font.pixelSize: 16
                                    }

                                    Text {
                                        text: "Tractor 변환"
                                        font.pixelSize: 14
                                        font.bold: true
                                        color: "white"
                                    }
                                }

                                onClicked: {
                                    console.log("Tractor 변환 버튼 클릭")
                                }
                            }
                        }

                        // File List View (파일 리스트 테이블)
                        FileListView {
                            id: fileListView
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            currentMode: header.currentMode

                            onFileSelected: function(fileData) {
                                console.log("파일 선택됨:", fileData.name)
                                // TODO: 사이드바에 파일 정보 표시
                            }
                        }
                    }
                }

                // Sidebar (Right)
                FileInfoSidebar {
                    id: fileInfoSidebar
                    Layout.preferredWidth: 350
                    Layout.fillHeight: true
                    selectedFile: fileListView.selectedFile
                }
            }
        }
    }
}
