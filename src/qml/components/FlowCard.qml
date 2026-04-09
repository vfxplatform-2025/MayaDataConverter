import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../styles"

// FlowCard: 설정 카드 기본 컴포넌트
Rectangle {
    id: flowCard

    // 외부에서 설정 가능한 속성들
    property string title: ""
    property string iconText: ""
    property bool showActionButton: false
    property string actionButtonIcon: "⚙"

    // 내용 영역 (자식 요소가 들어갈 곳)
    default property alias content: contentArea.children

    // 액션 버튼 클릭 시그널
    signal actionButtonClicked()

    // 카드 스타일
    color: Colors.bgSecondary
    radius: 8
    border.color: Colors.border
    border.width: 1

    implicitHeight: columnLayout.implicitHeight + 24

    ColumnLayout {
        id: columnLayout
        anchors.fill: parent
        anchors.margins: 12
        spacing: 8

        // 헤더 (타이틀 + 아이콘 + 액션 버튼)
        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            // 아이콘 (선택적)
            Text {
                visible: flowCard.iconText !== ""
                text: flowCard.iconText
                font.pixelSize: 16
                color: Colors.textSecondary
            }

            // 타이틀
            Text {
                text: flowCard.title
                font.pixelSize: 13
                font.bold: true
                color: Colors.textPrimary
                Layout.fillWidth: true
            }

            // 액션 버튼 (선택적)
            Button {
                visible: flowCard.showActionButton
                Layout.preferredWidth: 24
                Layout.preferredHeight: 24

                background: Rectangle {
                    color: parent.pressed ? Colors.bgHover : (parent.hovered ? Colors.bgTertiary : "transparent")
                    radius: 4
                }

                contentItem: Text {
                    text: flowCard.actionButtonIcon
                    font.pixelSize: 14
                    color: Colors.textSecondary
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }

                onClicked: {
                    flowCard.actionButtonClicked()
                }
            }
        }

        // 내용 영역
        Item {
            id: contentArea
            Layout.fillWidth: true
            Layout.fillHeight: true
            implicitHeight: childrenRect.height
        }
    }
}
