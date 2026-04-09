import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../styles"

// Flow Cards View: 큰 카드 형태 + 화살표 연결
RowLayout {
    id: flowCardsView
    spacing: 0
    Layout.topMargin: -8
    Layout.bottomMargin: -8

    property string currentMode: "converting"
    property string selectedProject: "TPM2"
    property string selectedMayaVersion: "Maya 2024"
    property string sourceDirectory: currentMode === "converting" ? "/show/TPM2/scenes" : "/show/TPM2/work"
    property string destinationDirectory: currentMode === "converting" ? "/show/TPM2 (shot, assets)" : "/show/TPM2/X"

    // 1. 프로젝트 카드
    Rectangle {
        Layout.preferredWidth: 200
        Layout.preferredHeight: 100
        color: "#1e3a5f"
        radius: 12
        border.color: "#2563eb"
        border.width: 2

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 8

            Text {
                text: "PROJECT"
                font.pixelSize: 10
                font.bold: true
                color: Colors.textSecondary
                Layout.alignment: Qt.AlignHCenter
            }

            Text {
                text: flowCardsView.selectedProject
                font.pixelSize: 20
                font.bold: true
                color: Colors.textPrimary
                Layout.alignment: Qt.AlignHCenter
            }
        }

        // 폴더 아이콘
        Text {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.margins: 12
            text: "📁"
            font.pixelSize: 20
        }
    }

    // 화살표 1
    Text {
        text: "›"
        font.pixelSize: 32
        color: Colors.textMuted
        Layout.alignment: Qt.AlignVCenter
        Layout.leftMargin: 8
        Layout.rightMargin: 8
    }

    // 2. 소스 디렉토리 카드
    Rectangle {
        Layout.preferredWidth: 160
        Layout.preferredHeight: 100
        color: "#1e3a5f"
        radius: 12
        border.color: "#2563eb"
        border.width: 1

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4

            Text {
                text: "Source Dir"
                font.pixelSize: 10
                font.bold: true
                color: Colors.textSecondary
            }

            Text {
                text: "mb file"
                font.pixelSize: 14
                font.bold: true
                color: Colors.textPrimary
            }
        }

        Text {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.margins: 12
            text: "📂"
            font.pixelSize: 18
        }
    }

    // 화살표 2
    Text {
        text: "›"
        font.pixelSize: 32
        color: Colors.textMuted
        Layout.alignment: Qt.AlignVCenter
        Layout.leftMargin: 8
        Layout.rightMargin: 8
    }

    // 3. Render Farm 카드
    Rectangle {
        Layout.preferredWidth: 200
        Layout.preferredHeight: 100
        color: "#5b21b6"
        radius: 12
        border.color: "#7c3aed"
        border.width: 2

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4

            Text {
                text: "Render Farm"
                font.pixelSize: 10
                font.bold: true
                color: Qt.rgba(1, 1, 1, 0.7)
            }

            Text {
                text: "Tractor"
                font.pixelSize: 16
                font.bold: true
                color: Colors.textPrimary
            }
        }

        Text {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.margins: 12
            text: "🎬"
            font.pixelSize: 18
        }
    }

    // 화살표 3
    Text {
        text: "›"
        font.pixelSize: 32
        color: Colors.textMuted
        Layout.alignment: Qt.AlignVCenter
        Layout.leftMargin: 8
        Layout.rightMargin: 8
    }

    // 4. Converting 카드
    Rectangle {
        Layout.preferredWidth: 200
        Layout.preferredHeight: 100
        color: "#065f46"
        radius: 12
        border.color: "#10b981"
        border.width: 2

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4

            Text {
                text: "Converting"
                font.pixelSize: 10
                font.bold: true
                color: Qt.rgba(1, 1, 1, 0.7)
            }

            Text {
                text: "> path.mb"
                font.pixelSize: 13
                color: Colors.textPrimary
            }

            Text {
                text: "source_path.mb"
                font.pixelSize: 11
                color: Qt.rgba(1, 1, 1, 0.6)
            }
        }

        Text {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.margins: 12
            text: "🔄"
            font.pixelSize: 18
        }
    }

    Item {
        Layout.fillWidth: true
    }

    // 오른쪽: 액션 버튼 + Maya 버전 + 경로 설정
    ColumnLayout {
        Layout.preferredWidth: 400
        spacing: 16

        // 액션 버튼들
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Button {
                Layout.fillWidth: true
                Layout.preferredHeight: 44

                background: Rectangle {
                    color: parent.pressed ? Colors.emerald600 : (parent.hovered ? Colors.emerald500 : Colors.emerald500)
                    radius: 8
                }

                contentItem: RowLayout {
                    spacing: 8

                    Text {
                        text: "🔍"
                        font.pixelSize: 18
                    }

                    Text {
                        text: "파일 스캔"
                        font.pixelSize: 14
                        font.bold: true
                        color: "white"
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                    }
                }

                onClicked: {
                    console.log("파일 스캔 실행")
                }
            }

            Button {
                Layout.fillWidth: true
                Layout.preferredHeight: 44

                background: Rectangle {
                    color: parent.pressed ? Colors.blue600 : (parent.hovered ? Colors.blue500 : Colors.blue500)
                    radius: 8
                }

                contentItem: RowLayout {
                    spacing: 8

                    Text {
                        text: "🚀"
                        font.pixelSize: 18
                    }

                    Text {
                        text: "Tractor 변환"
                        font.pixelSize: 14
                        font.bold: true
                        color: "white"
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                    }
                }

                onClicked: {
                    console.log("Tractor 변환 실행")
                }
            }
        }

        // 구분선
        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Colors.border
        }

    // 설정 영역
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        // Maya 버전
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Text {
                text: "Maya 버전"
                font.pixelSize: 12
                color: Colors.textSecondary
                Layout.preferredWidth: 80
            }

            ComboBox {
                Layout.fillWidth: true
                Layout.preferredHeight: 36
                model: ["Maya 2024", "Maya 2023", "Maya 2018"]
                currentIndex: 0

                background: Rectangle {
                    color: Colors.bgTertiary
                    radius: 6
                    border.color: parent.activeFocus ? Colors.blue500 : "transparent"
                    border.width: 1
                }

                contentItem: Text {
                    text: parent.displayText
                    font.pixelSize: 13
                    color: Colors.textPrimary
                    verticalAlignment: Text.AlignVCenter
                    leftPadding: 12
                }
            }

            Button {
                Layout.preferredWidth: 32
                Layout.preferredHeight: 32

                background: Rectangle {
                    color: parent.pressed ? Colors.bgHover : (parent.hovered ? Colors.bgTertiary : "transparent")
                    radius: 6
                }

                contentItem: Text {
                    text: "⚙"
                    font.pixelSize: 16
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }

        // 소스 디렉토리
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Text {
                text: "소스 디렉토리"
                font.pixelSize: 12
                color: Colors.textSecondary
                Layout.preferredWidth: 80
            }

            TextField {
                Layout.fillWidth: true
                Layout.preferredHeight: 36
                text: flowCardsView.sourceDirectory
                font.pixelSize: 11
                color: Colors.textPrimary

                background: Rectangle {
                    color: Colors.bgTertiary
                    radius: 6
                }

                leftPadding: 12
            }

            Button {
                Layout.preferredWidth: 32
                Layout.preferredHeight: 32

                background: Rectangle {
                    color: parent.pressed ? Colors.bgHover : (parent.hovered ? Colors.bgTertiary : "transparent")
                    radius: 6
                }

                contentItem: Text {
                    text: "📂"
                    font.pixelSize: 16
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }

        // 목적지 디렉토리
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Text {
                text: "목적지 디렉토리"
                font.pixelSize: 12
                color: Colors.textSecondary
                Layout.preferredWidth: 80
            }

            TextField {
                Layout.fillWidth: true
                Layout.preferredHeight: 36
                text: flowCardsView.destinationDirectory
                font.pixelSize: 11
                color: Colors.textPrimary

                background: Rectangle {
                    color: Colors.bgTertiary
                    radius: 6
                }

                leftPadding: 12
            }
        }
        }
    }
}
