import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../styles"

// File List View: Status Tabs + Table
Rectangle {
    id: fileListView
    color: Colors.bgSecondary
    radius: 8
    border.color: Colors.border
    border.width: 1

    property var selectedFile: null
    property string currentMode: "converting"

    signal fileSelected(var fileData)

    // Mock 데이터 - Converting Mode
    property var convertingFiles: [
        {
            id: 1, selected: true, name: "A001_lgt.ma", path: "/show/TPM2/scenes/A001_lgt.ma",
            status: "processing", jobId: "123456", date: "2025-11-10", sceneMtime: "2025-11-09",
            latest: true, textures: 15, size: "245 MB"
        },
        {
            id: 2, selected: true, name: "A002_anim.ma", path: "/show/TPM2/scenes/A002_anim.ma",
            status: "completed", jobId: "123392", date: "2025-11-11", sceneMtime: "2025-11-10",
            latest: false, textures: 8, size: "89 MB"
        },
        {
            id: 3, selected: true, name: "A003_fx.ma", path: "/show/TPM2/scenes/A003_fx.ma",
            status: "failed", jobId: "123120", date: "2025-11-12", sceneMtime: "2025-11-11",
            latest: false, textures: 0, size: "156 MB"
        },
        {
            id: 4, selected: true, name: "A004_sim.ma", path: "/show/TPM2/scenes/A004_sim.ma",
            status: "pending", jobId: "-", date: "2025-11-13", sceneMtime: "2025-11-12",
            latest: true, textures: 0, size: "512 MB"
        },
        {
            id: 5, selected: true, name: "A005_mdl.ma", path: "/show/TPM2/scenes/A005_mdl.ma",
            status: "processing", jobId: "123789", date: "2025-11-14", sceneMtime: "2025-11-13",
            latest: false, textures: 0, size: "73 MB"
        },
        {
            id: 6, selected: true, name: "A006_lgt.ma", path: "/show/TPM2/scenes/A006_lgt.ma",
            status: "completed", jobId: "123340", date: "2025-11-10", sceneMtime: "2025-11-14",
            latest: false, textures: 23, size: "198 MB"
        }
    ]

    // Mock 데이터 - Data Pub Mode
    property var dataPubFiles: [
        { id: 1, selected: true, name: "asset_library_v05.zip", path: "/show/TPM2/work/assets/asset_library_v05.zip", status: "completed", date: "2025-11-13", sceneMtime: "2025-11-12", size: "2.3 GB", latest: true, jobId: "999001" },
        { id: 2, selected: true, name: "texture_pack_final.zip", path: "/show/TPM2/work/textures/texture_pack_final.zip", status: "processing", date: "2025-11-14", sceneMtime: "2025-11-14", size: "4.1 GB", latest: true, jobId: "999002" },
        { id: 3, selected: true, name: "render_output_seq", path: "/show/TPM2/work/renders/seq001", status: "pending", date: "2025-11-14", sceneMtime: "2025-11-13", size: "15.7 GB", latest: false, jobId: "-" },
        { id: 4, selected: true, name: "cache_alembic.abc", path: "/show/TPM2/work/cache/cache_alembic.abc", status: "completed", date: "2025-11-12", sceneMtime: "2025-11-12", size: "890 MB", latest: true, jobId: "999003" }
    ]

    property var files: currentMode === "converting" ? convertingFiles : dataPubFiles

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        // Status Tab Bar
        StatusTabBar {
            id: statusTabBar
            Layout.fillWidth: true
        }

        // History View (History 탭 선택 시)
        HistoryView {
            visible: statusTabBar.currentTab === "history"
            Layout.fillWidth: true
            Layout.fillHeight: true
        }

        // Table Header (History 탭이 아닐 때만 표시)
        Rectangle {
            visible: statusTabBar.currentTab !== "history"
            Layout.fillWidth: true
            height: 36
            color: Colors.bgTertiary
            radius: 6

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 12

                Text {
                    Layout.preferredWidth: 40
                    text: "SELECT"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                }

                Text {
                    Layout.preferredWidth: 120
                    text: "ASSET"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                }

                Text {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 300
                    text: "SCENE PATH"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                }

                Text {
                    Layout.preferredWidth: 90
                    text: "STATUS"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                }

                Text {
                    Layout.preferredWidth: 100
                    text: "LAST CONVERT"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                }

                Text {
                    Layout.preferredWidth: 100
                    text: "SCENE MTIME"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                }

                Text {
                    Layout.preferredWidth: 60
                    text: "LATEST"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                }

                Text {
                    Layout.preferredWidth: 100
                    text: "JOB ID"
                    font.pixelSize: 10
                    font.bold: true
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                }
            }
        }

        // File List (ScrollView) - History 탭이 아닐 때만 표시
        ScrollView {
            visible: statusTabBar.currentTab !== "history"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            Column {
                width: parent.width
                spacing: 1

                Repeater {
                    model: fileListView.files

                        FileTableRow {
                            width: parent.width
                            fileData: modelData
                            isSelected: fileListView.selectedFile && fileListView.selectedFile.id === modelData.id

                            onClicked: {
                                fileListView.selectedFile = modelData
                                fileListView.fileSelected(modelData)
                            }

                        onCheckboxToggled: function(checked) {
                            console.log("Checkbox:", modelData.name, checked)
                        }
                    }
                }
            }
        }
    }
}
