from __future__ import annotations

import unittest

from sima.config import Settings
from sima.main import create_app


class SupplierApiPermissionBoundaryTests(unittest.TestCase):
    def test_supplier_routes_are_not_exposed_before_access_matrix_approval(self) -> None:
        app = create_app(
            Settings(environment="test", log_level="INFO", database_url=None),
            session_store=None,
        )
        supplier_paths = {
            route.path for route in app.routes
            if "supplier" in route.path.lower()
        }

        self.assertEqual(
            supplier_paths,
            set(),
            "CP-011 stores remain unavailable until a separate read/write permission matrix is approved",
        )
