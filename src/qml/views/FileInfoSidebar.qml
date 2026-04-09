import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../styles"

// File Info Sidebar: 선택된 파일의 상세 정보
Rectangle {
    id: fileInfoSidebar
    color: Colors.bgSecondary
    border.color: Colors.border
    border.width: 1

    property var selectedFile: null

    // Mock Path Mappings
    property var mockPathMappings: [
        { original: "C:/Windows/Temp/textures/wood_01.jpg", converted: "/show/TPM2/sourceimages/wood_01.jpg" },
        { original: "D:/Projects/Old/metal_rough.tif", converted: "/show/TPM2/sourceimages/metal_rough.tif" },
        { original: "C:/Users/artist/Desktop/temp_map.png", converted: "/show/TPM2/sourceimages/temp_map.png" }
    ]

    ScrollView {
        anchors.fill: parent
        anchors.margins: 16
        clip: true

        ColumnLayout {
            width: parent.width
            spacing: 16

            // Quick Info 섹션
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 140
                color: Colors.bgTertiary
                radius: 8

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: "ℹ️"
                            font.pixelSize: 16
                        }

                        Text {
                            text: "Quick Info"
                            font.pixelSize: 14
                            font.bold: true
                            color: Colors.textPrimary
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: "Total Files"
                            font.pixelSize: 11
                            color: Colors.textSecondary
                            Layout.preferredWidth: 100
                        }

                        Text {
                            text: "6"
                            font.pixelSize: 13
                            font.bold: true
                            color: Colors.textPrimary
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: "Completed"
                            font.pixelSize: 11
                            color: Colors.textSecondary
                            Layout.preferredWidth: 100
                        }

                        Text {
                            text: "2"
                            font.pixelSize: 13
                            font.bold: true
                            color: Colors.emerald500
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: "Processing"
                            font.pixelSize: 11
                            color: Colors.textSecondary
                            Layout.preferredWidth: 100
                        }

                        Text {
                            text: "2"
                            font.pixelSize: 13
                            font.bold: true
                            color: Colors.yellow500
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true

                        Text {
                            text: "Failed"
                            font.pixelSize: 11
                            color: Colors.textSecondary
                            Layout.preferredWidth: 100
                        }

                        Text {
                            text: "1"
                            font.pixelSize: 13
                            font.bold: true
                            color: Colors.red500
                        }
                    }
                }
            }

            // 구분선
            Rectangle {
                Layout.fillWidth: true
                height: 1
                color: Colors.border
            }

            // 파일 정보 타이틀
            RowLayout {
                Layout.fillWidth: true

                Text {
                    text: "ℹ️"
                    font.pixelSize: 16
                }

                Text {
                    text: "파일 정보"
                    font.pixelSize: 14
                    font.bold: true
                    color: Colors.textPrimary
                }
            }

            // 파일이 선택되지 않은 경우
            Rectangle {
                visible: !fileInfoSidebar.selectedFile
                Layout.fillWidth: true
                Layout.preferredHeight: 100
                color: Colors.bgTertiary
                radius: 6

                Text {
                    anchors.centerIn: parent
                    text: "파일을 선택하세요"
                    font.pixelSize: 13
                    color: Colors.textSecondary
                }
            }

            // 파일 정보 (선택된 경우)
            ColumnLayout {
                visible: fileInfoSidebar.selectedFile
                Layout.fillWidth: true
                spacing: 12

                // 파일명
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "파일명"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    Text {
                        text: fileInfoSidebar.selectedFile ? fileInfoSidebar.selectedFile.name : ""
                        font.pixelSize: 13
                        color: Colors.textPrimary
                        wrapMode: Text.WrapAnywhere
                    }
                }

                // 경로
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "경로"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    Text {
                        text: fileInfoSidebar.selectedFile ? fileInfoSidebar.selectedFile.path : ""
                        font.pixelSize: 11
                        color: Colors.textSecondary
                        wrapMode: Text.WrapAnywhere
                    }
                }

                // 파일 크기
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "파일 크기"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    Text {
                        text: fileInfoSidebar.selectedFile ? fileInfoSidebar.selectedFile.size : ""
                        font.pixelSize: 13
                        color: Colors.textPrimary
                    }
                }

                // 상태
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "상태"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    StatusBadge {
                        status: fileInfoSidebar.selectedFile ? fileInfoSidebar.selectedFile.status : "pending"
                    }
                }

                // 변환 일시
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "변환 일시"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    Text {
                        text: fileInfoSidebar.selectedFile ? fileInfoSidebar.selectedFile.date : ""
                        font.pixelSize: 13
                        color: Colors.textPrimary
                    }
                }

                // 텍스처 개수
                ColumnLayout {
                    visible: fileInfoSidebar.selectedFile && fileInfoSidebar.selectedFile.textures !== undefined
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: "텍스처 개수"
                        font.pixelSize: 11
                        font.bold: true
                        color: Colors.textSecondary
                    }

                    Text {
                        text: fileInfoSidebar.selectedFile && fileInfoSidebar.selectedFile.textures !== undefined ? fileInfoSidebar.selectedFile.textures.toString() : "0"
                        font.pixelSize: 13
                        color: Colors.textPrimary
                    }
                }

                // 구분선
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Colors.border
                }

                // Path Mappings
                ColumnLayout {
                    visible: fileInfoSidebar.selectedFile && fileInfoSidebar.selectedFile.textures > 0
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: "경로 변환 내역"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textPrimary
                    }

                    Column {
                        Layout.fillWidth: true
                        spacing: 12

                        Repeater {
                            model: fileInfoSidebar.mockPathMappings

                            ColumnLayout {
                                width: parent.width
                                spacing: 4

                                // Original
                                Text {
                                    text: "원본:"
                                    font.pixelSize: 10
                                    color: Colors.textSecondary
                                }

                                Text {
                                    text: modelData.original
                                    font.pixelSize: 11
                                    color: Colors.textPrimary
                                    wrapMode: Text.WrapAnywhere
                                }

                                // Arrow
                                Text {
                                    text: "→"
                                    font.pixelSize: 12
                                    color: Colors.blue500
                                }

                                // Converted
                                Text {
                                    text: "변환:"
                                    font.pixelSize: 10
                                    color: Colors.textSecondary
                                }

                                Text {
                                    text: modelData.converted
                                    font.pixelSize: 11
                                    color: Colors.emerald500
                                    wrapMode: Text.WrapAnywhere
                                }

                                // Divider
                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 1
                                    color: Colors.border
                                }
                            }
                        }
                    }
                }

                // 구분선
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Colors.border
                }

                // 노트
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: "노트"
                        font.pixelSize: 12
                        font.bold: true
                        color: Colors.textPrimary
                    }

                    TextArea {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 100
                        placeholderText: "메모를 입력하세요..."
                        font.pixelSize: 12
                        color: Colors.textPrimary

                        background: Rectangle {
                            color: Colors.bgTertiary
                            radius: 6
                            border.color: parent.activeFocus ? Colors.blue500 : Colors.border
                            border.width: 1
                        }
                    }

                    Button {
                        Layout.preferredWidth: 80
                        Layout.preferredHeight: 32

                        background: Rectangle {
                            color: parent.pressed ? Colors.blue600 : (parent.hovered ? Colors.blue500 : Colors.blue500)
                            radius: 6
                        }

                        contentItem: Text {
                            text: "저장"
                            font.pixelSize: 12
                            font.bold: true
                            color: "white"
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }

                        onClicked: {
                            console.log("노트 저장")
                        }
                    }
                }
            }
        }
    }
}
