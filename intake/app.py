"""Application entry point."""

import sys

from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

from intake import __version__
from intake.gui.main_window import IntakeWindow


def main(argv=None) -> int:
    app = QApplication(list(sys.argv if argv is None else argv))
    app.setStyle("Fusion")
    app.setFont(QFont("Arial", 10))
    app.setApplicationName("Intake")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("Intake")

    window = IntakeWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
