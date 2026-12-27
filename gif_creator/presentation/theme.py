"""Hoja de estilos de la interfaz."""

STYLE_SHEET = """
#TitleLabel { font-size: 20px; font-weight: 700; color: #111827; }
#SubtitleLabel { color: #6b7280; }
#HintLabel { color: #6b7280; font-size: 12px; }
#StatusLabel { color: #374151; }
#PreviewLabel {
    background: #1f2430;
    border-radius: 8px;
    color: #9ca3af;
    font-size: 13px;
}
#PreviewInfoLabel { color: #374151; }
QGroupBox {
    font-weight: bold;
    border: 1px solid #d7dce5;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 10px;
    background: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #374151;
}
#CreateButton {
    background: #2563eb;
    color: #ffffff;
    font-weight: bold;
    padding: 9px 24px;
    border: none;
    border-radius: 6px;
}
#CreateButton:hover { background: #1d4ed8; }
#CreateButton:disabled { background: #9ca3af; }
QListWidget {
    background: #ffffff;
    border: 1px solid #d7dce5;
    border-radius: 8px;
    padding: 4px;
}
QListWidget::item { padding: 4px; border-radius: 4px; }
QListWidget::item:selected { background: #dbeafe; color: #111827; }
"""
