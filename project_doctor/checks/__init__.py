"""Modules de contrôles. ``load_all`` les importe pour qu'ils s'inscrivent dans le registre."""


def load_all():
    from . import cartography, crs, extensions, performance, project, quality, sources  # noqa: F401
