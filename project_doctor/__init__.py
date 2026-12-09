"""Project Doctor : diagnostic, réparation et portabilité des projets QGIS.

Open it anywhere, share it safely, upgrade without surprises.
"""

__version__ = "1.0.3"


def classFactory(iface):  # noqa: N802 (nom imposé par QGIS)
    from .plugin import ProjectDoctorPlugin
    return ProjectDoctorPlugin(iface)
